"""Build isolated Capture tests from the original game and verified V3-2."""
import argparse
import hashlib
import struct
from fractions import Fraction
from pathlib import Path

from check_percent import read_package, require
from no_return_percent import (GAME, ROOT, SIEGE, WAVES, d, edit_values, load_game,
                               package, q, scaled)
from stage2 import assault_only

ROOTS = ((0x1a50,0x3cb8,0xd860), (0x1c80,0x3bf8,0xc690), (0x1c28,0x3bb0,0xd728))


def timer(raw, pct):
    edits = [(0x1132+192*i, sec, 'H') for i,sec in enumerate((150,140,130,120,120))]
    return edit_values(raw, edits+[(0x5448,180,'I')], pct)


def verify_timer(raw, new, pct):
    require(q(raw,0x1570)==q(raw,0x3fe8) and q(raw,0x4008)==0x5448, 'timer default')
    require(q(raw,0x1580)==q(raw,0x41f8) and q(raw,0x4218)==0x54f8, 'currency field')
    restored = bytearray(new)
    values = []
    for level,sec in enumerate([150,140,130,120,120],1):
        pos = 0x10e8+(level-1)*192
        require(d(new,pos+32)==(level<<16)+0x10c, 'level condition')
        require(d(new,pos+64)==0x3014a and d(new,pos+128)==0x5014a, 'assignment')
        require(d(new,pos+136)==((level+2)<<16)+0x20c, 'currency amount')
        val = (sec*(100+pct)+50)//100
        require(d(new,pos+72)==(val<<16)+0x20c, 'timer value')
        struct.pack_into('<H',restored,pos+74,sec)
        values.append(val)
    require(d(new,0x5448)==(180*(100+pct)+50)//100, 'default value')
    struct.pack_into('<I',restored,0x5448,180)
    require(restored==raw, 'non-timer edit')
    print('Capture timers',values,'default',d(new,0x5448),'rewards unchanged')


def slots(data):
    for faction,roots in enumerate(ROOTS):
        for copy,root in enumerate(roots):
            require(d(data,root+8)==6, 'level count')
            for level in range(6):
                row = q(data,root)+24*level
                variants = q(data,row+8)
                require(d(data,row)==level+1 and d(data,variants+8)==3, 'variant count')
                for variant in range(3):
                    yield (faction,copy,level,variant), q(data,variants)+8*variant


def capped(data, pct):
    # Keep every original array intact. Select an existing encounter of the
    # same faction, map copy and variant; do not exceed its highest level.
    links = dict(slots(data))
    require(len(links)==len(set(links.values()))==162, 'Capture map')
    result = bytearray(data)
    end = d(data,8)
    for (f,c,level,v),slot in links.items():
        require(data[end+4+slot//64] & (1<<(slot//8%8)), 'not a pointer')
        target = scaled(d(data,q(data,slot)+8),pct)
        options = [q(data,links[f,c,k,v]) for k in range(level,6)]
        best = max((p for p in options if d(data,p+8)<=target),key=lambda p:d(data,p+8))
        struct.pack_into('<Q',result,slot,best)
    return bytes(result)


def verify_capped(raw, new, pct):
    restored = bytearray(new)
    totals = [set() for _ in range(6)]
    for roots in ROOTS:
        for root in roots:
            def slot(k,v):
                return q(raw,q(raw,q(raw,root)+k*24+8))+v*8
            for v in range(3):
                choices = [q(raw,slot(k,v)) for k in range(6)]
                ceiling = max(d(raw,p+8) for p in choices)
                for k,p in enumerate(choices):
                    count = d(raw,p+8)
                    chosen = q(new,slot(k,v))
                    require(chosen in choices, 'different faction or variant')
                    n = d(new,chosen+8)
                    require(n==min(ceiling,(count*(100+pct)+50)//100), 'wrong capped size')
                    totals[k].add(n)
                    struct.pack_into('<Q',restored,slot(k,v),p)
    require(restored==raw, 'changes outside Capture links')
    print('Capture capped roster sizes',list(map(sorted,totals)), 'Assault settings preserved')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--stage',type=int,choices=[3,4],required=True)
    parser.add_argument('--percent',type=int,default=50,help='Global increase before timer scaling')
    parser.add_argument('--timer-factor',type=Fraction,default=None,
                        help='Capture timer increase multiplier (stage 3 only, default 0.5)')
    parser.add_argument('--verify',type=Path)
    args = parser.parse_args()
    pct = args.percent
    if args.stage == 3:
        factor = args.timer_factor if args.timer_factor is not None else Fraction(1,2)
        require(factor > 0, 'timer factor')
        pct *= factor
        print('Timer increase:', args.percent, '% x', factor, '=', pct, '%')
    elif args.timer_factor is not None:
        parser.error('--timer-factor only applies to stage 3')
    require(0<pct and scaled(180,pct)<=65535, 'percentage')
    original = load_game(GAME)
    if args.stage==3:
        name, raw, build, check = SIEGE,original[SIEGE],timer,verify_timer
        label = 'Capture_timer'
    else:
        name, raw, build, check = WAVES,assault_only(original[WAVES],5),capped,verify_capped
        saved = ROOT/'backups/V3-2-verified/NR_Assault_5waves_v3-2.psarc'
        require(read_package(saved,[WAVES])[WAVES]==raw, 'Assault backup differs')
        label = 'Assault5_Capture_capped'
    def verify(path):
        new = read_package(path,[name])[name]
        check(raw,new,pct)
        print(path, hashlib.sha256(path.read_bytes()).hexdigest())
    if args.verify:
        verify(args.verify)
        return
    version = f'v3-{args.stage}'
    pct_label = str(pct).replace('/', 'over')
    folder = ROOT/'output'/f'plus_{pct_label}pct'/version
    folder.mkdir(parents=True,exist_ok=True)
    path = folder/f'NR_{label}_plus{pct_label}pct_{version}.psarc'
    blob = package({name:build(raw,pct)})
    if path.exists():
        require(path.read_bytes()==blob,'existing archive differs')
    else:
        temp = path.with_suffix('.partial')
        with temp.open('xb') as stream:
            stream.write(blob)
        verify(temp)
        temp.rename(path)
    verify(path)


if __name__=='__main__':
    main()
