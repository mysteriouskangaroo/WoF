"""Exercise production CSV validation, per-file history and gameplay without dialogs."""
from pathlib import Path
import argparse
import concurrent.futures
import json
import shutil
import subprocess
from test_history import entries, rows_text
from run_smoke import SETUP


def run(exe, game, out):
    out.mkdir(parents=True, exist_ok=True)
    # Use a fresh sandbox on repeated test runs without deleting previous evidence.
    import tempfile
    root = Path(tempfile.mkdtemp(prefix='collections-', dir=out))
    assets = root/'game'; assets.mkdir()
    history = root/'history'; history.mkdir()
    for name in ['girl.dat','wheels.dat','values.dat','champs.dat','clist.dat']:
        shutil.copy2(game/name, assets/name)
    default = assets/'PUZZLES.CSV'
    plain = rows_text([('FIRST SHARED ANSWER','THING'),('SECOND SHARED ANSWER','THING')])
    default.write_bytes(plain)
    other = root/'another folder'/'caf\u00e9 puzzles.csv'; other.parent.mkdir(); other.write_bytes(plain)
    sequence = 0
    def probe(path=None, claim=False, bonus=False, expected=0, output=None):
        nonlocal sequence
        sequence += 1
        result = output or root/f'probe-{sequence}.txt'
        cmd = [str(exe),'--collection-probe','--game',str(assets),'--history-dir',str(history),'--state',str(result)]
        if path is not None: cmd += ['--puzzles',str(path)]
        if claim: cmd += ['--claim-collection','--stop-on-exhaustion']
        if bonus: cmd += ['--round-kind','bonus']
        code = subprocess.run(cmd, cwd=root, timeout=25).returncode
        data = dict(line.split('=',1) for line in result.read_text(encoding='utf-8').splitlines())
        assert code == expected, (cmd, code, data)
        return data
    assert probe()['regular']=='2'
    assert not list(history.iterdir()), 'Validation consumed history'
    first = probe(claim=True)
    assert Path(first['history']) == history/'PUZZLES.HST'
    # Old default history is retained; switching files does not reset it.
    default_seen = entries(Path(first['history']))
    alternate = probe(other, claim=True, bonus=True)
    assert alternate['bonus']=='0' and alternate['regular']=='2'
    alt_history = Path(alternate['history'])
    assert alt_history != Path(first['history']) and alt_history.exists()
    assert len(entries(alt_history))==1 and entries(Path(first['history']))==default_seen
    assert Path(probe(str(other).upper())['history'])==alt_history
    assert Path(probe(Path('..')/'another folder'/other.name)['history'])==alt_history
    second = probe(claim=True); assert second['answer'] != first['answer']
    probe(claim=True, expected=2)
    probe(other, claim=True, bonus=True)
    probe(other, claim=True, bonus=True, expected=2)
    # Editing/reordering at the same path preserves the collection's history.
    other.write_bytes(rows_text([('SECOND SHARED ANSWER','RENAMED'),('FIRST SHARED ANSWER','PLACE'),('NEWLY ADDED ANSWER','PHRASE')]))
    appended=probe(other,claim=True); assert ' '.join(appended['answer'].split())=='NEWLY ADDED ANSWER'
    assert Path(appended['history'])==alt_history
    copied=root/'copied'/'caf\u00e9 puzzles.csv'; copied.parent.mkdir(); copied.write_bytes(plain)
    assert probe(copied,claim=True)['history'] != alternate['history']
    before={p.name:p.read_bytes() for p in history.iterdir()}
    invalids=[('missing.csv',None),('wrong.csv',b'WRONG,HEADER\nTEST,THING\n'),
              ('empty.csv',b'PUZZLE,CATEGORY\n'),('broken.csv',b'PUZZLE,CATEGORY\n"UNFINISHED,THING\n'),
              ('only-br.csv',rows_text([('BONUS ANSWER','THING','BR')],('PUZZLE','CATEGORY','TYPE'))),
              ('wrong.txt',plain)]
    for name, content in invalids:
        path=root/name
        if content is not None:path.write_bytes(content)
        result=probe(path,expected=1); assert result['valid']=='0' and result['error']
    assert before=={p.name:p.read_bytes() for p in history.iterdir()}, 'Invalid CSV altered history'
    mixed=root/'mixed.csv'; mixed.write_bytes(rows_text([('REGULAR ANSWER','THING',''),('BONUS ANSWER','PHRASE','BR')],('PUZZLE','CATEGORY','TYPE')))
    assert ' '.join(probe(mixed,claim=True,bonus=True)['answer'].split())=='BONUS ANSWER'
    assert ' '.join(probe(mixed,claim=True)['answer'].split())=='REGULAR ANSWER'
    concurrent_csv=root/'concurrent.csv'; concurrent_csv.write_bytes(rows_text([(f'CONCURRENT ANSWER {n}','THING') for n in range(16)]))
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        results=list(pool.map(lambda n:probe(concurrent_csv,claim=True,output=root/f'concurrent-{n}.txt'),range(16)))
    assert len({r['answer'] for r in results})==16
    assert default.read_bytes()==plain
    print('PASS: collection validation, optional BR, bonus preference/fallback, Unicode paths, canonical aliases, persistent default/alternate histories, edits, copies and concurrent claims.',flush=True)

    # Real game: CSV is selected before player setup and actually supplies the board.
    script=root/'input.txt'; script.write_text(''.join(f'{500+n*500} {key}\n' for n,key in enumerate(SETUP+[0x3920])))
    play_csv=root/'play.csv'; play_csv.write_bytes(rows_text([('ALTERNATE COLLECTION','MY CATEGORY','1985')],('PUZZLE','CATEGORY','DATE')))
    state=root/'live.txt'
    subprocess.run([str(exe),'--headless','--game',str(assets),'--history-dir',str(history),'--puzzles',str(play_csv),'--scenario','starter','--timeout','90000','--script',str(script),'--state',str(state)],cwd=root,check=True,timeout=100)
    live=dict(line.split('=',1) for line in state.read_text(encoding='utf-8').splitlines())
    assert live['fault']=='0' and ' '.join(live['board'].split())=='ALTERNATE COLLECTION' and live['decade']=="80's",live
    assert len(entries(Path(live['history'])))==1
    print('PASS: actual gameplay loads the alternate CSV, date and separate history from another working directory.',flush=True)
    menu_checks(exe, assets, root)
    preference_checks(exe, assets, other, root)
    (out/'COLLECTION_REPORT.json').write_text(json.dumps({'passed':True,'evidence':str(root),'file_dialogs_opened':False},indent=2)+'\n')


def menu_checks(exe, assets, root):
    # Exercise real keyboard routing and rendering in an invisible game window.
    # F2 is checked via the production decision path only: no file picker opens.
    import ctypes as C
    from ctypes import wintypes as W
    import time
    from run_smoke import write_rgb_png
    folder=root/'menu';folder.mkdir()
    namespace=folder/'history';namespace.mkdir()
    def decision(key, action, valid=True):
        state=folder/f'decision-{key}.txt';rgb=folder/f'decision-{key}.bin'
        subprocess.run([str(exe),'--collection-menu-probe','--game',str(assets),'--history-dir',str(namespace),
                        '--menu-key',str(key),'--state',str(state),'--capture',str(rgb)],check=True,timeout=15)
        data=dict(line.split('=',1) for line in state.read_text().splitlines())
        assert int(data['action'])==action and int(data['valid'])==valid,data
        assert not list(namespace.iterdir()),'Menu decision marked puzzles seen'
        return rgb.read_bytes()
    for key,action in [(0,0),(0x3b00,1),(13,1),(0x3c00,2),(ord('C'),2),(27,-1),(ord('X'),0)]:
        pixels=decision(key,action)
        assert len(pixels)==640*400*4
    # Missing/invalid defaults stay in the DOS menu rather than auto-opening a dialog.
    original=(assets/'PUZZLES.CSV').read_bytes()
    try:
        (assets/'PUZZLES.CSV').write_bytes(b'WRONG,HEADER\n')
        decision(0x3b00,0,False);decision(0x3c00,2,False)
    finally:(assets/'PUZZLES.CSV').write_bytes(original)
    user=C.WinDLL('user32',use_last_error=True)
    callback=C.WINFUNCTYPE(W.BOOL,W.HWND,W.LPARAM)
    user.EnumWindows.argtypes=[callback,W.LPARAM]
    user.GetWindowThreadProcessId.argtypes=[W.HWND,C.POINTER(W.DWORD)]
    user.PostMessageW.argtypes=[W.HWND,W.UINT,W.WPARAM,W.LPARAM]
    user.GetClassNameW.argtypes=[W.HWND,W.LPWSTR,C.c_int]
    script=folder/'input.txt';script.write_text(''.join(f'{500+n*500} {key}\n' for n,key in enumerate(SETUP+[0x3920])))
    for exit_menu in [True,False]:
        state=folder/('exit.txt' if exit_menu else 'keep.txt')
        log=assets/'wof-native.log'
        if log.exists():log.unlink()
        cmd=[str(exe),'--hidden-window','--test-collection-menu','--game',str(assets),'--history-dir',str(namespace),
             '--scenario','starter','--timeout','90000','--script',str(script),'--state',str(state)]
        proc=subprocess.Popen(cmd,cwd=root)
        try:
            end=time.monotonic()+15
            while time.monotonic()<end:
                if log.exists() and 'Puzzle collection menu ready' in log.read_text():break
                assert proc.poll() is None,'Exited before DOS menu'
                time.sleep(.05)
            else:raise AssertionError('DOS menu did not become ready')
            windows=[]
            @callback
            def visit(hwnd,_):
                pid=W.DWORD();user.GetWindowThreadProcessId(hwnd,C.byref(pid))
                if pid.value==proc.pid:
                    kind=C.create_unicode_buffer(64);user.GetClassNameW(hwnd,kind,len(kind))
                    if kind.value in ("WoFNativeWindow","#32770"):windows.append(hwnd)
                return True
            user.EnumWindows(visit,0)
            assert len(windows)==1,('Unexpected popup',windows)
            assert not list(namespace.iterdir()),'Opening DOS menu claimed a puzzle'
            pixels=Path(str(state)+'.collection-menu.bin').read_bytes()
            write_rgb_png(folder/'COLLECTION-MENU.png',pixels,640,400)
            assert any(pixels[:198*640*4]),'Original title board disappeared'
            user.PostMessageW(windows[0],0x102 if exit_menu else 0x100,27 if exit_menu else 0x70,0)
            assert proc.wait(timeout=100)==0
            data=dict(line.split('=',1) for line in state.read_text(encoding='utf-8').splitlines())
            assert data['fault']=='0',data
            if exit_menu:assert not list(namespace.iterdir()),'Exiting marked puzzles seen'
            else:
                assert data['round']=='0' and len(entries(namespace/'PUZZLES.HST'))==1
                assert Path(data['csv'])==assets/'PUZZLES.CSV'
        finally:
            if proc.poll() is None:proc.terminate();proc.wait()
    print('PASS: DOS-font menu keep/change/exit gating, invalid defaults, original title rendering, actual hidden-window F1/Escape input and gameplay; no picker popups.',flush=True)


def preference_checks(exe, assets, other, root):
    folder=root/'preferences';folder.mkdir()
    settings=assets/'wof-settings.ini'
    def remember(path, expected=0):
        report=folder/'save.txt'
        result=subprocess.run([str(exe),'--collection-probe','--no-history','--remember-collection',
                               '--game',str(assets),'--puzzles',str(path),'--state',str(report)],timeout=20)
        data=dict(line.split('=',1) for line in report.read_text(encoding='utf-8').splitlines())
        assert result.returncode==expected,(result.returncode,data)
        return data
    def reopen(key=0):
        report=folder/'reopen.txt'
        subprocess.run([str(exe),'--collection-menu-probe','--no-history','--game',str(assets),
                        '--menu-key',str(key),'--state',str(report)],check=True,timeout=20)
        return dict(line.split('=',1) for line in report.read_text(encoding='utf-8').splitlines())
    remember(other)
    original=settings.read_bytes();assert original.decode('utf-16').startswith('[Puzzles]\r\nFile=')
    for key in [0,27,0x3c00]:
        data=reopen(key);assert Path(data['file'])==other and data['valid']=='1',data
        assert settings.read_bytes()==original,'Viewing/cancelling/change request overwrote preference'
    remember(assets/'missing.csv',expected=1);assert settings.read_bytes()==original
    # A missing saved file stays visible in the DOS prompt; never silently switch collections.
    content=other.read_bytes();other.unlink()
    try:
        data=reopen(0x3b00);assert data['valid']=='0' and data['action']=='0' and Path(data['file'])==other
        assert settings.read_bytes()==original
    finally:other.write_bytes(content)
    assert reopen()['valid']=='1'
    # Failed atomic replacement preserves the existing state and leaves no partial temp files.
    settings.unlink();settings.mkdir()
    try:
        remember(assets/'PUZZLES.CSV',expected=1)
        assert settings.is_dir() and not list(assets.glob('wof-settings.ini.*.tmp'))
    finally:settings.rmdir();settings.write_bytes(original)
    # A reader denying delete sharing must not turn a brief lock into a failed save.
    import ctypes
    import time
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.CreateFileW.argtypes=[ctypes.c_wchar_p,ctypes.c_uint32,ctypes.c_uint32,ctypes.c_void_p,
                                ctypes.c_uint32,ctypes.c_uint32,ctypes.c_void_p]
    kernel.CreateFileW.restype=ctypes.c_void_p
    kernel.CloseHandle.argtypes=[ctypes.c_void_p]
    locked=kernel.CreateFileW(str(settings),0x80000000,1,None,3,0,None)
    assert locked not in [None,ctypes.c_void_p(-1).value],ctypes.get_last_error()
    try:
        report=folder/'brief-lock.txt'
        proc=subprocess.Popen([str(exe),'--collection-probe','--no-history','--remember-collection',
                               '--game',str(assets),'--puzzles',str(assets/'PUZZLES.CSV'),'--state',str(report)])
        deadline=time.monotonic()+5
        while not list(assets.glob('wof-settings.ini.*.tmp')) and proc.poll() is None and time.monotonic()<deadline:
            time.sleep(.01)
        assert proc.poll() is None,'Save did not wait for the temporary lock'
        time.sleep(.15)
    finally:kernel.CloseHandle(locked)
    assert proc.wait(timeout=10)==0
    assert Path(reopen()['file'])==assets/'PUZZLES.CSV'
    assert not list(assets.glob('wof-settings.ini.*.tmp'))
    # Concurrent saves produce one complete, valid last-selected path.
    import concurrent.futures
    def save(index):
        path=other if index%2 else assets/'PUZZLES.CSV'
        report=folder/f'concurrent-{index}.txt'
        subprocess.run([str(exe),'--collection-probe','--no-history','--remember-collection',
                        '--game',str(assets),'--puzzles',str(path),'--state',str(report)],check=True,timeout=20)
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:list(pool.map(save,range(16)))
    assert Path(reopen()['file']) in [other,assets/'PUZZLES.CSV']
    assert not list(assets.glob('wof-settings.ini.*.tmp'))
    # Corrupt preferences use the initial default; selecting that default explicitly persists it.
    settings.write_bytes(b'not a valid settings file')
    assert Path(reopen()['file'])==assets/'PUZZLES.CSV'
    remember(other);remember(assets/'PUZZLES.CSV')
    assert Path(reopen()['file'])==assets/'PUZZLES.CSV'
    print('PASS: saved CSV survives separate processes, Unicode paths, cancellation, missing files, failed writes, temporary locks and concurrent saves; default selection persists.',flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--exe',type=Path,required=True);p.add_argument('--game',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();run(a.exe.resolve(),a.game.resolve(),a.output.resolve())
