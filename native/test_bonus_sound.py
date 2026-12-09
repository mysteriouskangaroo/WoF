"""Check actual free-letter turns, original speaker notes and queued PCM without visible UI."""
from pathlib import Path
import argparse
import concurrent.futures
import shutil
import struct
import subprocess
import wave
from run_smoke import SETUP
import check_puzzles


def run(exe,game,output):
    import tempfile
    output.mkdir(parents=True,exist_ok=True)
    root=Path(tempfile.mkdtemp(prefix='free-sound-',dir=output))
    # Repeated R/E exercise one sound per tile, including both sweep directions.
    puzzle='RSTLNE R E CDM A B'
    board=check_puzzles.board_for(puzzle).encode()
    expected={(i//13,i%13,c) for i,c in enumerate(board) if chr(c) in 'RSTLNE'}
    keys=SETUP+[0x3920,0x1c0d,0x2e43,0x2044,0x324d,0x1c0d,0x1e41,0x1c0d]
    def job(label,right=False,muted=False):
        folder=root/label;folder.mkdir()
        for name in ['girl.dat','wheels.dat','values.dat','champs.dat','clist.dat']:shutil.copy2(game/name,folder/name)
        (folder/'PUZZLES.CSV').write_text(f'PUZZLE,CATEGORY,TYPE\nREGULAR TEST,THING,\n{puzzle},PHRASE,BR\n')
        script=folder/'keys.txt';script.write_text(''.join(f'{500+n*500} {key}\n' for n,key in enumerate(keys)))
        state=folder/'state.txt';memory=folder/'memory.bin'
        command=[str(exe),'--hidden-window','--no-history','--scenario','bonus','--game',str(folder),
                 '--name-order-seed','0','--timeout','90000','--script',str(script),'--state',str(state),'--memory',str(memory)]
        if right:command+=['--test-bonus-right']
        if muted:command+=['--test-bonus-muted']
        subprocess.run(command,check=True,timeout=100)
        report=dict(line.split('=',1) for line in state.read_text().splitlines())
        assert report['fault']=='0' and report['audio']=='1',report
        events=list(struct.iter_unpack('<4H',Path(str(state)+'.free-turn-events.bin').read_bytes()))
        assert len(events)==len(expected) and {(r,c,ch) for r,c,ch,_ in events}==expected,events
        assert all(m==muted for *_,m in events),events
        assert int(report['free_turn_sounds'])==(0 if muted else len(expected)),report
        # The actual first sweep must match the requested side, rather than
        # merely testing two labels that execute the same reveal path.
        columns=[column for _,column,_,_ in events]
        assert columns==sorted(columns,reverse=right),columns
        pcm=Path(str(state)+'.free-turn-audio.bin').read_bytes()
        if muted:
            assert report['free_turn_audio_buffers']=='0' and not pcm,report
        else:
            assert int(report['free_turn_audio_buffers'])>0 and pcm,report
            samples=struct.unpack('<'+'h'*(len(pcm)//2),pcm)
            assert set(samples)=={-3000,3000},set(samples)
            # Each capture block is from a real successful waveOutWrite.
            frequencies=[]
            for offset in range(0,len(samples)-1023,1024):
                block=samples[offset:offset+1024]
                changes=sum((a<0)!=(b<0) for a,b in zip(block,block[1:]))
                frequencies.append(changes*22050/(2*1023))
            assert any(abs(hz-1193182/1000)<70 for hz in frequencies),frequencies
            assert any(abs(hz-1193182/700)<70 for hz in frequencies),frequencies
            with wave.open(str(folder/'FREE-LETTER-TURNS.wav'),'wb') as wav:
                wav.setparams((1,2,22050,0,'NONE','not compressed'));wav.writeframes(pcm)
        snapshot=memory.read_bytes();ds=0x2ef30
        assert struct.unpack_from('<H',snapshot,ds+0x9cd4)[0]==1
        assert report['bonus_phase']=='4' and snapshot[ds+0x7b72:ds+0x7b75]==b'CDM'
        print(f'PASS: {label}: {len(expected)} actual free-letter flips; {report["free_turn_sounds"]} original effects; {report["free_turn_audio_buffers"]} queued audio buffers; remaining count and choices preserved.',flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(lambda args:job(*args),[('left',False,False),('right',True,False),('muted',False,True)]))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe',type=Path,required=True);parser.add_argument('--game',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();run(args.exe.resolve(),args.game.resolve(),args.output.resolve())
