"""Reproduce the fictional 1980s prize seed; never run during normal builds."""
from pathlib import Path
import argparse
import csv
import random


def catalog():
    # Every prize is individually written. Do not multiply brands, years or
    # flavors by generic bundle labels to reach the requested catalog size.
    source = Path(__file__).with_name('prize_names.txt')
    sections = source.read_text(encoding='ascii').strip().split('\n\n')
    names = []
    for section in sections:
        lines = section.splitlines()
        assert lines[0].startswith('# ')
        entries = [line.strip().upper() for line in lines[1:] if line.strip()]
        assert len(entries) == 50, (lines[0], len(entries))
        names.extend(entries)
    assert len(names) == len(set(names)) == 1000
    assert all(0 < len(name) <= 48 and all(32 <= ord(c) <= 126 for c in name) for name in names)
    assert not any('CLASSROOM' in name for name in names)
    rng = random.Random(1987)
    rows = [(name, rng.randrange(1000, 3001) * 5) for name in names]
    rows[0] = (rows[0][0], 5000)
    rows[-1] = (rows[-1][0], 15000)
    return rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise SystemExit('Refusing to overwrite an existing prize catalog; choose another output path.')
    with args.output.open('w', encoding='utf-8', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['PRIZE', 'VALUE'])
        writer.writerows(catalog())
    print('Wrote 1,000 distinct fictional 1980s-style prizes, $5,000-$15,000.')
