from CPU_MODEL import CPU
from pathlib import Path
import copy,itertools,csv
P=Path(__file__).parent
class Lab(CPU):
 def __init__(self,b):
  super().__init__(b);self.port=0;self.reads=0;self.writes=[]
 def rd(self,a,b=False):
  if a==0o177714:self.reads+=1;return self.port& (255 if b else 65535)
  if a==0o177716:return 0o100
  return super().rd(a,b)
 def wr(self,a,v,b=False):
  if a==0o177714:self.writes.append(v);return
  return super().wr(a,v,b)
 def step(self):
  pc=self.r[7];op=self.rd(pc)
  if op&0o177077==0o077001 and (op>>6)&7<6:
   k=(op>>6)&7;n=self.r[k] or 65536;self.r[k]=0;self.r[7]=(pc+2)&65535;self.n+=n;self.count[pc]+=n;return
  super().step()
 def go(self,*st,limit=300000):self.run(set(st),self.n+limit)
 def emt(self,e,r0=None):
  self.wr(0o700,0o104000+e);self.r[7]=0o700
  if r0 is not None:self.r[0]=r0
  self.go(0o702);self.trace.clear()
 def event(self,p):
  self.port=p;self.wr(0o700,0o104006);self.r[7]=0o700
  a=self.count[0o105326]+self.count[0o105300]
  self.go(0o101020);self.step();self.go(0o101020,0o702);self.trace.clear()
  return (self.r[0] if self.r[7]==0o702 else None), self.count[0o105326]+self.count[0o105300]-a
 def boot(self):
  self.go(0o120000);self.r[7]=self.pop();self.go(0o100310);self.trace.clear()
