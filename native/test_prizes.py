"""Validate editable prize catalogs and actual bonus-win/loss payout paths."""
from pathlib import Path
import argparse
import concurrent.futures
import csv
import io
import shutil
import subprocess
from run_smoke import SETUP, write_rgb_png


def data(rows,header=('PRIZE','VALUE')):
    s=io.StringIO(newline='');w=csv.writer(s);w.writerow(header);w.writerows(rows);return s.getvalue().encode()


def run(exe,game,out):
    out.mkdir(parents=True,exist_ok=True)
    import tempfile
    root=Path(tempfile.mkdtemp(prefix='prizes-',dir=out))
    rows=list(csv.DictReader((Path(__file__).parent.parent/'prizes.csv').open(encoding='utf-8')))
    assert len(rows)==len({r['PRIZE'].upper() for r in rows})==1000
    assert min(int(r['VALUE']) for r in rows)==5000 and max(int(r['VALUE']) for r in rows)==15000
    sequence=0
    def probe(content,expected=0,seed=1987):
        nonlocal sequence
        sequence+=1
        source=root/f'input-{sequence}.csv';report=root/f'report-{sequence}.txt';image=root/f'image-{sequence}.bin'
        source.write_bytes(content)
        result=subprocess.run([str(exe),'--prize-probe',str(source),'--prize-seed',str(seed),
                               '--state',str(report),'--capture',str(image)],timeout=20)
        state=dict(line.split('=',1) for line in report.read_text().splitlines())
        assert result.returncode==expected,(result.returncode,state)
        if expected:return state,None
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
             data([('BAD',-1)]+fixture),data([('BAD','5000.25')]+fixture),data([('BAD','1000000')]+fixture),
             data([(f'OVERFLOW {n}',5000) for n in range(10001)])]
    for content in invalid:probe(content,expected=1)
    probe(data([(f'CAPACITY {n}',1 if n%2 else 999999) for n in range(10000)]))
    print('PASS: 1000 distinct seed prizes, $5000-$15000; quoted/BOM CSV, four unique samples, 32 seeds, limits, duplicates and malformed inputs.',flush=True)

    def play(won,slot):
        folder=root/(('win-' if won else 'loss-')+str(slot));folder.mkdir()
        for name in ['girl.dat','wheels.dat','values.dat','champs.dat','clist.dat']:shutil.copy2(game/name,folder/name)
        (folder/'PUZZLES.CSV').write_bytes(b'PUZZLE,CATEGORY,TYPE\nREGULAR TEST,THING,\nB,THING,BR\n')
        catalog=data(fixture);(folder/'prizes.csv').write_bytes(catalog)
        extra=[0x3920]+[0x5000]*slot+[0x1c0d,0x2e43,0x2044,0x324d,0x1c0d,0x1e41,0x1c0d]
        script=folder/'keys.txt';script.write_text(''.join(f'{500+n*500} {key}\n' for n,key in enumerate(SETUP+extra)))
        state=folder/'state.txt';memory=folder/'memory.bin'
        subprocess.run([str(exe),'--headless','--no-history','--game',str(folder),'--prize-seed','1987',
                        '--scenario','prize-win' if won else 'prize-loss','--timeout','90000','--script',str(script),
                        '--name-order-seed','0','--state',str(state),'--memory',str(memory)],check=True,timeout=100)
        result=dict(line.split('=',1) for line in state.read_text().splitlines())
        assert result['fault']=='0' and int(result['prize_selected'])==slot and int(result['prize_won'])==won,result
        assert (result['prize_name'],int(result['prize_value'])) in fixture
        assert int(result['prize_total'])==65530+(int(result['prize_value']) if won else 0),result
        assert (folder/'prizes.csv').read_bytes()==catalog
        write_rgb_png(folder/'PRIZE-SELECTION.png',Path(str(state)+'.prizes-menu.bin').read_bytes(),640,400)
        write_rgb_png(folder/'PRIZE-RESULT.png',Path(str(state)+'.rgb.bin').read_bytes(),640,400)
        print(f'PASS: actual bonus {"win" if won else "loss"}, option {slot+1}: {result["prize_name"]} (${result["prize_value"]}); total ${result["prize_total"]}.',flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(lambda pair:play(*pair),[(True,0),(True,3),(False,3)]))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--exe',type=Path,required=True);p.add_argument('--game',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();run(a.exe.resolve(),a.game.resolve(),a.output.resolve())
