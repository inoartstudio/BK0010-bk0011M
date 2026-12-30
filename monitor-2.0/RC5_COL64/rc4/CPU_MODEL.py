#!/usr/bin/env python3
"""Functional PDP-11 subset, no timings/interrupts/physical BK peripherals. Stop before external ROM."""
from pathlib import Path
from collections import Counter
import hashlib, sys, struct
class CPU:
 def __init__(self,rom):
  self.m=bytearray(65536); self.m[0x8000:0xa000]=rom; self.r=[0]*8; self.r[7]=0x8000; self.ps=0; self.count=Counter(); self.io={}; self.n=0; self.trace=[]
 def rd(self,a,b=False):
  a &=65535
  if not b and a&1: raise RuntimeError(f'odd word read {a:06o}')
  if a>=0o177600: return self.io.get(a&~1,0) >> (8*(a&1)) & (255 if b else 65535)
  if a>=0xa000: raise RuntimeError(f'external read {a:06o}')
  return self.m[a] if b else self.m[a]|self.m[a+1]<<8
 def wr(self,a,v,b=False):
  a&=65535; v&=255 if b else 65535
  if not b and a&1: raise RuntimeError(f'odd word write {a:06o}')
  if a>=0o177600:
   if b:
    k=a&~1; sh=8*(a&1); self.io[k]=(self.io.get(k,0)&~(255<<sh))|(v<<sh)
   else:self.io[a]=v
   return
  if a>=0x8000: raise RuntimeError(f'ROM write {a:06o}')
  self.m[a]=v&255
  if not b:self.m[a+1]=v>>8
 def fetch(self):
  v=self.rd(self.r[7]); self.r[7]=(self.r[7]+2)&65535; return v
 def push(self,v):self.r[6]=(self.r[6]-2)&65535;self.wr(self.r[6],v)
 def pop(self):v=self.rd(self.r[6]);self.r[6]=(self.r[6]+2)&65535;return v
 def operand(self,s,b=False):
  mode,n=divmod(s,8); r=self.r; step=1 if b and n<6 else 2
  if mode==0:return (0,n)
  if mode==1:a=r[n]
  elif mode in (2,3):
   a=r[n];r[n]=(r[n]+(2 if mode==3 else step))&65535
   if mode==3:a=self.rd(a)
  elif mode in (4,5):
   r[n]=(r[n]-(2 if mode==5 else step))&65535;a=r[n]
   if mode==5:a=self.rd(a)
  elif mode in (6,7):
   d=self.fetch();a=(r[n]+d)&65535
   if mode==7:a=self.rd(a)
  return (1,a)
 def get(self,o,b=False):return (self.rd(o[1],b) if o[0] else self.r[o[1]])&(255 if b else 65535)
 def put(self,o,v,b=False,mov=False):
  v&=255 if b else 65535
  if o[0]:self.wr(o[1],v,b)
  elif b:self.r[o[1]]=(v|0xff00 if v&128 else v) if mov else (self.r[o[1]]&0xff00)|v
  else:self.r[o[1]]=v
 def flags(self,v,b=False,c=None,ov=0):
  mask=255 if b else 65535;v&=mask;self.ps=(self.ps&~15)|(8 if v&(mask+1>>1) else 0)|(4 if v==0 else 0)|(2 if ov else 0)|((self.ps&1) if c is None else int(bool(c)))
 def step(self):
  r=self.r; pc=r[7]; self.count[pc]+=1;self.n+=1;op=self.fetch();self.trace.append(pc)
  t=op&0xf000; single=op&0xffc0; bh=op&0xff00; c=self.ps&1; z=bool(self.ps&4); n=bool(self.ps&8); v=bool(self.ps&2)
  branches={0x0100:True,0x0200:not z,0x0300:z,0x0400:n==v,0x0500:n!=v,0x0600:not z and n==v,0x0700:z or n!=v,0x8000:not n,0x8100:n,0x8200:not c and not z,0x8300:c or z,0x8400:not v,0x8500:v,0x8600:not c,0x8700:bool(c)}
  if bh in branches:
   if branches[bh]:r[7]=(r[7]+2*((op&255)-256 if op&128 else op&255))&65535
  elif op&0xfe00==0x7e00:
   k=(op>>6)&7;r[k]=(r[k]-1)&65535
   if r[k]:r[7]=(r[7]-2*(op&63))&65535
  elif op&0xfe00==0x0800:
   k=(op>>6)&7;dest=self.operand(op&63);assert dest[0];self.push(r[k]);r[k]=r[7];r[7]=dest[1]
  elif op&0xfff8==0x0080:
   k=op&7;r[7]=r[k];r[k]=self.pop()
  elif single==0x0040:
   dest=self.operand(op&63);assert dest[0];r[7]=dest[1]
  elif bh in (0x8800,0x8900):
   vec=0o30 if bh==0x8800 else 0o34; self.push(self.ps);self.push(r[7]);r[7]=self.rd(vec);self.ps=self.rd(vec+2)
  elif op in (2,6):r[7]=self.pop();self.ps=self.pop()
  elif op&0xffe0==0xa0:
   if op&16:self.ps|=op&15
   else:self.ps&=~(op&15)
  elif single==0x8d00:self.ps=self.get(self.operand(op&63,True),True)
  elif op&0xfe00==0x7800:
   k=(op>>6)&7;d=self.operand(op&63);x=r[k]^self.get(d);self.put(d,x);self.flags(x)
  elif t in (0x1000,0x2000,0x3000,0x4000,0x5000,0x6000,0x9000,0xa000,0xb000,0xc000,0xd000,0xe000):
   b=0x9000<=t<=0xd000;mask=255 if b else 65535; sign=(mask+1)//2;k=t-0x8000 if b else t
   s=self.get(self.operand((op>>6)&63,b),b);d=self.operand(op&63,b);dv=self.get(d,b) if k!=0x1000 else 0
   if k==0x1000:x=s
   elif k==0x2000:x=s-dv
   elif k==0x3000:x=s&dv
   elif k==0x4000:x=dv&~s
   elif k==0x5000:x=dv|s
   elif k==0x6000:x=dv+s
   else:x=dv-s
   if k==0x2000:self.flags(x,b,s<dv,((s^dv)&(s^x)&sign)!=0)
   elif k==0xe000:self.flags(x,b,dv<s,((dv^s)&(dv^x)&sign)!=0)
   elif k==0x6000:self.flags(x,b,x>mask,((~(dv^s))&(dv^x)&sign)!=0)
   else:self.flags(x,b)
   if k not in (0x2000,0x3000):self.put(d,x,b,k==0x1000)
  elif single==0x0dc0: # SXT: sign-extend N into destination, preserve C
   d=self.operand(op&63);x=65535 if n else 0;self.put(d,x);self.flags(x)
  elif single==0xc0:
   d=self.operand(op&63);x=self.get(d);x=(x>>8)|((x&255)<<8);self.put(d,x);self.flags(x,True,0)
  elif (single&0x7fc0) in range(0xa00,0xd00,0x40):
   b=bool(single&0x8000);k=single&0x7fc0;mask=255 if b else 65535;sign=(mask+1)//2;d=self.operand(op&63,b);x=self.get(d,b) if k!=0xa00 else 0;co=None;ov=0
   if k==0xa00:y=0;co=0
   elif k==0xa40:y=~x;co=1
   elif k==0xa80:y=x+1;ov=x==sign-1
   elif k==0xac0:y=x-1;ov=x==sign
   elif k==0xb00:y=-x;co=x!=0;ov=x==sign
   elif k==0xb40:y=x+c;co=x==mask and c;ov=x==sign-1 and c
   elif k==0xb80:y=x-c;co=x==0 and c;ov=x==sign and c
   elif k==0xbc0:y=x;co=0
   elif k==0xc00:y=(x>>1)|(c*sign);co=x&1;ov=bool(y&sign)!=bool(co)
   elif k==0xc40:y=(x<<1)|c;co=bool(x&sign);ov=bool(y&sign)!=bool(co)
   elif k==0xc80:y=(x>>1)|(x&sign);co=x&1;ov=bool(y&sign)!=bool(co)
   elif k==0xcc0:y=x<<1;co=bool(x&sign);ov=bool(y&sign)!=bool(co)
   self.flags(y,b,co,ov)
   if k!=0xbc0:self.put(d,y,b)
  else:raise RuntimeError(f'unsupported opcode {op:06o} at {pc:06o}')
 def run(self,stop,limit=300000):
  while self.r[7] not in stop and self.n<limit:self.step()
  if self.n>=limit:raise RuntimeError('instruction limit')
 def state(self):return self.r[:],self.ps,bytes(self.m[:0x8000]),self.io.copy()
def boot(rom,external_stub=False):
 cpu=CPU(rom)
 if external_stub:
  # Do not emulate the external application: substitute its immediate return at the boundary.
  cpu.run({0o120000}); cpu.r[7]=cpu.pop();cpu.run({0o100310})
 else:cpu.run({0o120000})
 return cpu
if __name__=='__main__':
 a,b=[Path(p).read_bytes() for p in sys.argv[1:3]]
 for stub in (False,True):
  x,y=boot(a,stub),boot(b,stub)
  print('external stub',stub,'steps',x.n,y.n,'PC',oct(x.r[7]),oct(y.r[7]),'same state',x.state()==y.state(),'same trace',x.trace==y.trace,'patch hits',sum(y.count[k] for k in range(0o103070,0o103144,2)))
  print('registers',*[f'{i:06o}' for i in x.r],'PS',f'{x.ps:06o}','VRAM SHA',hashlib.sha256(x.m[0x4000:0x8000]).hexdigest())
