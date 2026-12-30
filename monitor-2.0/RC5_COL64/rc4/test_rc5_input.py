from pathlib import Path
from fullmodel import Lab
import copy,csv,itertools
P=Path(__file__).parent
class Native(Lab):
 def event(self,p,pc):
  self.port=p;self.r[7]=pc
  if pc==0o700:self.wr(pc,0o104006)
  before=self.count.copy();n=self.n
  self.go(0o101020);self.step();self.go(0o101020,pc+2)
  t=self.count[0o105302]-before[0o105302]+self.count[0o105646]-before[0o105646]
  k=self.r[0] if self.r[7]==pc+2 else None
  if pc==0o100474 and k is not None:self.go(pc+4)
  return k,t,self.n-n
roots=[Native((P/(n+'.rom')).read_bytes()) for n in ('RC5_SAFE_REPAIRED','RC5_COL64_INTEGRATED_TEST')]
for c in roots:c.boot()
rows=[]
for width,mode,device,p,pc in itertools.product((32,64),(None,0o225,0o226,0o227),(0o101,0o203),(1,2,3,4,6,8,9,12),(0o700,0o100474)):
 out=[]
 for root in roots:
  c=copy.deepcopy(root)
  if width==32:c.emt(0o16,0o233)
  if mode is not None:
   c.emt(0o16,0o225)
   if mode!=0o225:c.emt(0o16,mode)
  c.r[1:3]=[20,20];c.emt(0o24);c.wr(0o256,device,True);c.wr(0o104,0,True)
  # text mode: use the text cursor after initializing graphics coordinates
  if mode is None and c.rd(0o50,True):c.emt(0o16,0o225)
  t=c.event(p,pc);out.append((t,c.r[:],c.ps,bytes(c.m[:0o400]),bytes(c.m[0o40000:0o100000]),c.io,c.writes,c.reads))
 a,b=out
 assert a[0][0]==b[0][0] and a[1:]==b[1:],(width,mode,device,p,pc,a[0],b[0])
 half=device==0o101 and mode not in (0o226,0o227)
 assert b[0][1]==(a[0][1]//2 if half else a[0][1]),(width,mode,device,p,pc,a[0],b[0])
 rows.append([width,oct(mode or 0),oct(device),p,oct(pc),a[0][1],b[0][1],a[0][2],b[0][2],a[0][2]/b[0][2]])
with (P/'RC5_INPUT_MACHINE.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['width','mode','device','port','caller','safe_delay','candidate_delay','safe_instructions','candidate_instructions','speed_ratio']);w.writerows(rows)
print('PASS',len(rows),'input comparisons: mouse and ZAP/STIR delay unchanged; text/GRAF joystick wait halved. State equality.')
for mode in ('0o0','0o225','0o226','0o227'):
 q=[r for r in rows if r[1]==mode and r[2]=='0o101' and r[4]=='0o100474']
 print('native',mode,'speed min/max',min(x[-1] for x in q),max(x[-1] for x in q),'delay pairs',sorted(set((r[5],r[6]) for r in q)))
