from pathlib import Path
from struct import pack
from fullmodel import Lab
P=Path(__file__).parent
for name,on in [('COL64_ON',True),('COL64_OFF',False)]:
 # standalone monitor S1000 routine; preserve R0 and use real EMT16 230.
 w=[0o105737,0o57, (0o1000 if on else 0o1400)|5,0o10046,0o12700,0o230,0o104016,0o12600,0o207]
 raw=pack('<'+'H'*len(w),*w);(P/(name+'.BIN')).write_bytes(pack('<HH',0o1000,len(raw))+raw)
 asm=f'''; BK loader file starts at 001000. Monitor S1000.\n.ASECT\n.=1000\nTSTB @#57\n{'BNE' if on else 'BEQ'} DONE\nMOV R0,-(SP)\nMOV #230,R0\nEMT 16\nMOV (SP)+,R0\nDONE: RTS PC\n.END\n'''
 (P/(name+'.ASM')).write_text(asm)
 (P/(name+'.LST')).write_text(''.join(f'{0o1000+2*i:06o} {v:06o}\n' for i,v in enumerate(w)))
 for initial in (0,255):
  c=Lab((P/'RC5_COL64_INTEGRATED_TEST.rom').read_bytes());c.boot();c.wr(0o57,initial,True);c.m[0o1000:0o1000+len(raw)]=raw
  c.r[0]=0o12345;c.push(0o3000);c.r[7]=0o1000;c.go(0o3000)
  assert c.rd(0o57,True)==(255 if on else 0) and c.r[0]==0o12345
print('PASS native monitor S1000 switch helpers: idempotent ON and OFF')
