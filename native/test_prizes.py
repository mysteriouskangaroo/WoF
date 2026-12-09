"""Validate editable prize catalogs and actual bonus-win/loss payout paths."""
from pathlib import Path
import argparse
import concurrent.futures
import csv
import io
import hashlib
import struct
import shutil
import subprocess
import time
import ctypes
from ctypes import wintypes as W
from run_smoke import SETUP, write_rgb_png


def data(rows,header=('PRIZE','VALUE')):
    s=io.StringIO(newline='');w=csv.writer(s);w.writerow(header);w.writerows(rows);return s.getvalue().encode()


def run(exe,game,out):
    out.mkdir(parents=True,exist_ok=True)
    import tempfile
    root=Path(tempfile.mkdtemp(prefix='prizes-',dir=out))
    rows=list(csv.DictReader((Path(__file__).parent.parent/'prizes.csv').open(encoding='utf-8')))
    assert len(rows)==len({r['PRIZE'].upper() for r in rows})==1000
    import sys
    sys.path.insert(0,str(Path(__file__).parent.parent/'tools'))
    from seed_prizes import catalog
    assert [(r['PRIZE'],int(r['VALUE'])) for r in rows]==catalog()
    assert not any('CLASSROOM' in r['PRIZE'] for r in rows)
    assert min(int(r['VALUE']) for r in rows)==5000 and max(int(r['VALUE']) for r in rows)==15000
    sequence=0
    def probe(content,expected=0,seed=1987,count=None):
        nonlocal sequence
        sequence+=1
        source=root/f'input-{sequence}.csv';report=root/f'report-{sequence}.txt';image=root/f'image-{sequence}.bin'
        source.write_bytes(content)
        result=subprocess.run([str(exe),'--prize-probe',str(source),'--prize-seed',str(seed),
                               '--state',str(report),'--capture',str(image)],timeout=20)
        state=dict(line.split('=',1) for line in report.read_text().splitlines())
        assert result.returncode==expected,(result.returncode,state)
        if expected:return state,None
        if count is not None:assert int(state['count'])==count,state
        prizes=[state[f'prize{i}'].rsplit('|',1) for i in range(4)]
        assert len({p[0] for p in prizes})==4
        assert source.read_bytes()==content
        return prizes,image.read_bytes()
    seed=(Path(__file__).parent.parent/'prizes.csv').read_bytes()
    selected,pixels=probe(seed);write_rgb_png(root/'PRIZE-CARDS.png',pixels,640,400)
    fixture=[('VHS HOME THEATER',5000),('CONVERTIBLE CRUISER',15000),('1000 LBS OF CANDY',9999),
             ('A VERY LONG NAME FOR A SILLY GIANT PRIZE PACKAGE',12345),('NEON ARCADE ROOM',12000),('ISLAND VACATION',11000)]
    content=data(fixture)
    for index in range(32):
        chosen,_=probe(content,seed=index)
        assert all((name,int(value)) in fixture for name,value in chosen)
    chosen,_=probe(data(fixture,('NAME','VALUE')))
    probe(b'\xef\xbb\xbf'+data([(f'PRIZE, {n}',5000+n) for n in range(4)]))
    invalid=[b'WRONG,HEADER\nX,5\n',data([]),data(fixture[:3]),b'PRIZE,VALUE\n"OPEN,5\n',
             data([('DUPLICATE',5000)]*4),data([('x'*49,5000)]+fixture),data([('BAD',0)]+fixture),
             data([('BAD',-1)]+fixture),data([('BAD','5000.25')]+fixture),data([('BAD','1000000')]+fixture)]
    for content in invalid:probe(content,expected=1)
    # Streaming draw: no row/byte cap and no array proportional to file size.
    capacity=[(f'CAPACITY {n}',1 if n%2 else 999999) for n in range(250001)]
    expected=sorted(capacity,key=lambda row:hashlib.sha1(struct.pack('<I',1987)+row[0].encode()).digest())[:4]
    chosen,_=probe(data(capacity),count=250001)
    assert {(n,int(v)) for n,v in chosen}==set(expected),chosen
    # A deliberately low-priority tail row must be eligible beyond the old cap.
    cutoff=hashlib.sha1(struct.pack('<I',1987)+expected[-1][0].encode()).digest()
    for n in range(2000000):
        tail=f'TAIL PRIZE {n}'
        if hashlib.sha1(struct.pack('<I',1987)+tail.encode()).digest()<cutoff:break
    else:raise AssertionError('Could not construct a tail fixture')
    chosen,_=probe(data(capacity+[(tail,12345)]),count=250002)
    assert (tail,'12345') in [tuple(p) for p in chosen]
    probe(data(capacity+[('INVALID TAIL',0)]),expected=1)
    baseline,_=probe(data(fixture))
    reordered,_=probe(data(fixture[::-1]))
    repeated,_=probe(data(fixture+[fixture[0]]*100000+[(fixture[0][0].lower(),8000)]))
    assert baseline==reordered==repeated,(baseline,reordered,repeated)
    for name,value in repeated:
        if name==fixture[0][0]:assert int(value)==fixture[0][1]
    probe(data([('ONE',5000),('TWO',6000),('THREE',7000)]*10000),expected=1)
    print('PASS: 1000 distinct seed prizes, $5000-$15000; quoted/BOM CSV, four unique samples, 32 seeds, 250,002-row streaming draw, late-row eligibility, duplicate/order invariance and malformed inputs.',flush=True)

    def play(won,slot):
        folder=root/(('win-' if won else 'loss-')+str(slot));folder.mkdir()
        for name in ['girl.dat','wheels.dat','values.dat','champs.dat','clist.dat']:shutil.copy2(game/name,folder/name)
        (folder/'PUZZLES.CSV').write_bytes(b'PUZZLE,CATEGORY,TYPE\nREGULAR TEST,THING,\nB,THING,BR\n')
        catalog=data(fixture);(folder/'prizes.csv').write_bytes(catalog)
        extra=[0x3920]+[0x5000]*slot+[0x1c0d,0x2e43,0x2044,0x324d,0x1c0d,0x1e41,0x1c0d]
        script=folder/'keys.txt';script.write_text(''.join(f'{500+n*500} {key}\n' for n,key in enumerate(SETUP+extra)))
        state=folder/'state.txt';memory=folder/'memory.bin'
        hidden=won
        script_text=script.read_text()
        if not hidden:script_text+='30000 7181\n31000 14624\n32000 7777\n'
        script.write_text(script_text)
        command=[str(exe),'--hidden-window' if hidden else '--headless','--no-history','--game',str(folder),'--prize-seed','0',
                        '--scenario','prize-win' if won else 'prize-loss','--timeout','90000','--script',str(script),
                        '--name-order-seed','0','--state',str(state),'--memory',str(memory)]
        if hidden:
            proc=subprocess.Popen(command)
            try:
                ready=Path(str(state)+'.prize-result.bin')
                deadline=time.monotonic()+60
                while not ready.exists() and time.monotonic()<deadline:
                    assert proc.poll() is None,'Exited before the prize result'
                    time.sleep(.02)
                assert ready.exists(),'No prize result capture'
                time.sleep(.2)
                assert proc.poll() is None and not Path(str(state)+'.post-prize-menu.bin').exists(), 'Did not wait for acknowledgement'
                user=ctypes.WinDLL('user32',use_last_error=True)
                callback=ctypes.WINFUNCTYPE(W.BOOL,W.HWND,W.LPARAM)
                user.EnumWindows.argtypes=[callback,W.LPARAM]
                user.GetWindowThreadProcessId.argtypes=[W.HWND,ctypes.POINTER(W.DWORD)]
                user.GetClassNameW.argtypes=[W.HWND,W.LPWSTR,ctypes.c_int]
                user.PostMessageW.argtypes=[W.HWND,W.UINT,W.WPARAM,W.LPARAM]
                windows=[]
                @callback
                def visit(hwnd,_):
                    pid=W.DWORD();user.GetWindowThreadProcessId(hwnd,ctypes.byref(pid))
                    if pid.value==proc.pid:
                        kind=ctypes.create_unicode_buffer(64);user.GetClassNameW(hwnd,kind,64)
                        if kind.value in ('WoFNativeWindow','#32770'):windows.append(hwnd)
                    return True
                user.EnumWindows(visit,0)
                assert len(windows)==1,('Unexpected popup',windows)
                # Exercise actual WM_CHAR and function-key input, without showing windows.
                user.PostMessageW(windows[0],0x102 if slot==0 else 0x100,32 if slot==0 else 0x70,0)
                for suffix,key in [('post-prize-menu.bin',32),('champions-menu.bin',65)]:
                    ready=Path(str(state)+'.'+suffix)
                    deadline=time.monotonic()+60
                    while not ready.exists() and time.monotonic()<deadline:
                        assert proc.poll() is None,'Exited before '+suffix
                        time.sleep(.02)
                    assert ready.exists(),'No '+suffix
                    time.sleep(.1)
                    user.PostMessageW(windows[0],0x102,key,0)
                assert proc.wait(timeout=100)==0
            finally:
                if proc.poll() is None:proc.terminate();proc.wait()
        else:subprocess.run(command,check=True,timeout=100)
        result=dict(line.split('=',1) for line in state.read_text().splitlines())
        assert result['prize_result_active']=='0' and result['prize_acknowledged']=='1',result
        assert result['fault']=='0' and int(result['prize_selected'])==slot and int(result['prize_won'])==won,result
        assert (result['prize_name'],int(result['prize_value'])) in fixture
        assert int(result['prize_total'])==65530+(int(result['prize_value']) if won else 0),result
        assert (folder/'prizes.csv').read_bytes()==catalog
        write_rgb_png(folder/'PRIZE-SELECTION.png',Path(str(state)+'.prizes-menu.bin').read_bytes(),640,400)
        write_rgb_png(folder/'PRIZE-RESULT.png',Path(str(state)+'.prize-result.bin').read_bytes(),640,400)
        for prefix in ['post-prize','champions']:
            rgb=Path(str(state)+'.'+prefix+'-menu.bin').read_bytes()
            cga=Path(str(state)+'.'+prefix+'-cga.bin').read_bytes()
            colors=[struct.pack('<I',v)*2 for v in [0,0x55ff55,0xff5555,0xffff55]]
            for y in range(101,200):
                row=b''.join(colors[(cga[(y&1)*8192+(y//2)*80+x//4]>>(6-(x&3)*2))&3] for x in range(320))
                assert rgb[y*2*640*4:(y*2+1)*640*4]==row,'Prize overlay covers '+prefix+' menu'
                assert rgb[(y*2+1)*640*4:(y*2+2)*640*4]==row
            write_rgb_png(folder/(prefix.upper()+'-MENU.png'),rgb,640,400)
        print(f'PASS: actual bonus {"win" if won else "loss"}, option {slot+1}: {result["prize_name"]} (${result["prize_value"]}); total ${result["prize_total"]}; acknowledgement and both champion menus work.',flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(lambda pair:play(*pair),[(True,0),(True,3),(False,3)]))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--exe',type=Path,required=True);p.add_argument('--game',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();run(a.exe.resolve(),a.game.resolve(),a.output.resolve())
