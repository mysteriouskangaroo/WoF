"""Embed a locally supplied patched DOS executable into the native host build."""
from pathlib import Path
import argparse
import struct
import re
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('executable',type=Path)
p.add_argument('output',type=Path)
a=p.parse_args()
data=a.executable.read_bytes()
if data[:2]!=b'MZ' or len(data)<28:
    p.error('expected the patched MZ executable')
header=struct.unpack_from('<H',data,8)[0]*16
if header>len(data) or len(data)<0x30000:
    p.error('expected the CSV/bonus/strength build, not the original EXEPACK file')
if data[header+0xf7:header+0xfd]!=bytes.fromhex('a10848a3e67c'):
    p.error('unsupported round-start instruction site at 00F7h')

# Scoreboard borders, names, CPU markers, round/total cash and free-spin counters.
# All sites must still be ADD AX,base; PUSH AX so host remapping is bounded.
row_sites = {0x0a84:0x93,0x0a9f:0x9a,0x0aee:0x93,0x0b5b:0x9a,
 0x179b:0x92,0x17c2:0x93,0x17dd:0x9a,0x181f:0x9a,0x184c:0x92,
 0x1873:0x93,0x1899:0x92,0x18c0:0x93,0x192c:0x9a,0x19a5:0x9a,
 0x19e2:0x93,0x1a14:0x9a,0x1bce:0x93,0x1be9:0x9a,0x1c29:0x9a,
 0x3476:0x93,0x3491:0x9a,0x34c1:0x93}
for site,base in row_sites.items():
    if data[header+site-3:header+site+1] != bytes([5,base,0,0x50]):
        p.error(f'unsupported scoreboard coordinate at {site:04X}h')

if data[header+0x137:header+0x142] != bytes.fromhex('ff06e67c833ee67c027e06'):
    p.error('unsupported next-player instruction site at 0137h')

# New-round wheel drawing always uses sprite zero for both the wheel and
# prize strip. The native host resets their counters at this function entry.
if data[header+0x3539:header+0x357c] != bytes.fromhex(
        '558bec33c0e82d62'
        'b8480050b8120050b87c00502bc050b80400bab70f5250e8731583c40c'
        'b84b0050b8050050b87a0050b8120050b80400ba7d0d5250e8551583c40c'):
    p.error('unsupported round-start wheel drawing at 3539h')
if data[header+0x0ba9:header+0x0bac] != bytes.fromhex('e88d29'):
    p.error('unsupported round-start wheel caller at 0BA9h')

# The native category hook repeats this exact near call before ADD SP,10.
if data[header+0x1368:header+0x1382] != bytes.fromhex(
        'b86e0050b8dc0050b8020050b8987c50b8010050e8433b83c40a'):
    p.error('unsupported category drawing call at 137Ch')

# Each turn-action path independently clears the countdown strip, including
# spin entry and the consonant/vowel/solve paths. Protect their full arguments
# and near calls, since the host restores row two at their return boundaries.
for site,width in [(0x022b,200),(0x030a,180),(0x0385,180),(0x0468,180),
                   (0x05b0,200),(0x093b,180),(0x097f,180)]:
    expected=(bytes.fromhex('2bc050b8090050b8')+struct.pack('<H',width)+
              bytes.fromhex('50b8790050b8730050e8')+
              struct.pack('<H',(0x4e82-site-3)&0xffff)+bytes.fromhex('83c40a'))
    if data[header+site-19:header+site+6]!=expected:
        p.error(f'unsupported turn countdown clear at {site:04X}h')

# Restore category row two after the original scoreboard/countdown clear.
if data[header+0x172e:header+0x1747] != bytes.fromhex(
        '2bc050b8400050b8e00050b8700050b85e0050e8fe3683c40a'):
    p.error('unsupported scoreboard clear return at 1744h')

if data[header+0x2d53:header+0x2d59] != bytes.fromhex('e8ec2083c40a'):
    p.error('unsupported countdown clear return at 2D56h')
if data[header+0x2372:header+0x2378] != bytes.fromhex('e84d2b83c40a'):
    p.error('unsupported congratulations prize call at 2372h')

a.output.parent.mkdir(parents=True,exist_ok=True)
listing=a.executable.with_suffix('.extension.lst').read_text()
symbols={}
for name in ['puzzle_count','records','meter_active','strength_level','locked_strength','selected_phase']:
    match=re.search(r'^\s*\d+\s+([0-9A-F]{8})\s+.+?\s+'+name+r':',listing,re.M)
    if not match:p.error('missing NASM symbol '+name)
    symbols[name]=int(match[1],16)
prefix=''.join(f'#define GAME_{name.upper()} 0x{value:x}u\n' for name,value in symbols.items())
a.output.write_text(prefix+'// Generated from a local game image. Do not commit.\nstatic const unsigned char game_image[]={\n'+''.join(','.join(str(x) for x in data[n:n+32])+',\n' for n in range(0,len(data),32))+'};\n',encoding='ascii')
print(f'Embedded {len(data):,} bytes from {a.executable}')
