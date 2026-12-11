"""Check wheel display/state continuity through three actual round setups."""
from pathlib import Path
import argparse
import concurrent.futures
import shutil
import struct
import subprocess
from run_smoke import SETUP

DS = 0x2ef30


def word(memory, address):
    return struct.unpack_from('<H', memory, address)[0]


def verify_sprite(cga, memory, segment, index, stride, x, y, width, height):
    source = segment * 16 + 4 + index * stride
    for row in range(height):
        at = ((y + row) & 1) * 8192 + ((y + row) // 2) * 80 + x
        expected = memory[source + row * width:source + (row + 1) * width]
        assert cga[at:at + width] == expected, ('wheel sprite', index, row)


def live(exe, game, folder, seed, human_row):
    out = folder / f'human-row-{human_row + 1}'
    out.mkdir(parents=True, exist_ok=True)
    for name in ['girl.dat', 'wheels.dat', 'values.dat', 'champs.dat', 'clist.dat']:
        shutil.copy2(game / name, out / name)
    csv = b'PUZZLE,CATEGORY\nWHEEL ROUND TEST,BEFORE & AFTER\n'
    (out / 'PUZZLES.CSV').write_bytes(csv)
    keys = list(SETUP)
    for round_number in range(3):
        keys.append(0x3920)  # Continue the original round-start screen.
        if round_number == human_row:
            keys.append(0x3b00)  # Lock the real human strength selector.
    script = out / 'input.txt'
    script.write_text(''.join(f'{500 + n * 500} {key}\n' for n, key in enumerate(keys)))
    state_path = out / 'state.txt'
    for path in out.glob('state.txt.*'):
        path.unlink()
    subprocess.run([str(exe), '--headless', '--no-history', '--game', str(out),
                    '--scenario', 'round-wheel', '--name-order-seed', str(seed),
                    '--timeout', '90000', '--script', str(script), '--state', str(state_path)],
                   check=True, timeout=100)
    state = dict(line.split('=', 1) for line in state_path.read_text().splitlines())
    assert state['fault'] == '0' and state['round'] == '2', state
    rows = list(map(int, state['name_rows'].split(',')))
    assert rows[0] == human_row
    for round_number in range(3):
        prefix = str(state_path) + f'.round-{round_number}-'
        start = Path(prefix + 'start-memory.bin').read_bytes()
        end = Path(prefix + 'end-memory.bin').read_bytes()
        assert rows[word(start, DS + 0x7ce6)] == round_number
        # New rounds draw frame zero and value zero. Their counters must agree
        # before either a human selector or a computer spin begins.
        frame, slot = word(start, DS + 0x68e), word(start, DS + 0x690)
        assert (frame, slot) == (0, 0), ('wheel counters vs new round display', seed, round_number + 1, frame, slot)
        wheel_segment = word(start, 0x10000 + 0x3554)
        value_segment = word(start, 0x10000 + 0x3572)
        cga = start[0xb8000:0xbc000]
        verify_sprite(cga, start, wheel_segment, 0, 0x514, 0, 124, 18, 72)
        verify_sprite(cga, start, value_segment, 0, 0x17c, 18, 122, 5, 75)
        # The first rendered wheel frame and first prize-strip update must be
        # adjacent to the visible starting position, including 0 -> 47/23 wrap.
        assert struct.unpack('<H', Path(prefix + 'first-frame.bin').read_bytes()) == (47,)
        assert struct.unpack('<H', Path(prefix + 'first-slot.bin').read_bytes()) == (23,)
        verify_sprite(Path(prefix + 'first-frame-cga.bin').read_bytes(), start,
                      wheel_segment, 47, 0x514, 0, 124, 18, 72)
        verify_sprite(Path(prefix + 'first-slot-cga.bin').read_bytes(), start,
                      value_segment, 23, 0x17c, 18, 122, 5, 75)
        frame, slot = word(end, DS + 0x68e), word(end, DS + 0x690)
        assert 0 <= frame < 48 and slot == frame // 2
        cga = end[0xb8000:0xbc000]
        verify_sprite(cga, end, wheel_segment, frame, 0x514, 0, 124, 18, 72)
        verify_sprite(cga, end, value_segment, slot, 0x17c, 18, 122, 5, 75)
        award = struct.unpack('<H', Path(prefix + 'award.bin').read_bytes())[0]
        assert award == word(end, DS + 0x4ce + round_number * 48 + slot * 2)
    assert (out / 'PUZZLES.CSV').read_bytes() == csv
    print(f'PASS: human in row {human_row + 1}: all three real round setups, first-frame continuity, prize-strip alignment and final awards.', flush=True)


def run(exe, game, folder):
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(lambda fixture: live(exe, game, folder, *fixture), [(0, 0), (1, 2), (5, 1)]))
    print('PASS: nine first spins across rounds 1/2/3, with a human and both computer players starting in each displayed row.', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, required=True)
    parser.add_argument('--game', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    run(args.exe.resolve(), args.game.resolve(), args.output.resolve())
