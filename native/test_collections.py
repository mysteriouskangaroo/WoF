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
    (out/'COLLECTION_REPORT.json').write_text(json.dumps({'passed':True,'evidence':str(root),'file_dialogs_opened':False},indent=2)+'\n')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--exe',type=Path,required=True);p.add_argument('--game',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();run(a.exe.resolve(),a.game.resolve(),a.output.resolve())
