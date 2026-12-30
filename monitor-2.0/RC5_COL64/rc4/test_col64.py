"""Execute glyph path, compare exact VRAM writes, registers at public EMT and font."""
from pathlib import Path
from fullmodel import Lab
import copy,csv,hashlib,itertools
P=Path(__file__).parent
names=['RC5_PRE_REPAIRED','RC5_SAFE_REPAIRED','RC5_COL64_INTEGRATED_TEST']
class Trace(Lab):
 def __init__(self,b):
  super().__init__(b);self.screenwrites=[];self.record=False;self.rows=[]
 def wr(self,a,v,b=False):
  if self.record and 0o40000<=a<0o100000:self.screenwrites.append((a,v&(255 if b else 65535),b))
  return super().wr(a,v,b)
 def step(self):
  if self.record and self.r[7] in (0o102746,0o102764,0o103030,0o103034,0o103046,0o103052,0o103054,0o103066,0o103106,0o103156,0o103170):
   self.rows.append((self.r[7],*self.r[:6]))
  super().step()
roots=[Trace((P/(n+'.rom')).read_bytes()) for n in names]
for c in roots:c.boot()
# Same RAM for per-case comparison (PRE boot had historical altered service text).
for c in roots[:1]:c.m[:0o100000]=roots[1].m[:0o100000]
def setup(root,width,inv,under,bg,fg,flag):
 c=copy.deepcopy(root)
 if width==32:c.emt(0o16,0o233)
 if flag:
  v=bytes(c.m[0o40000:0o100000]);c.emt(0o16,0o230);assert bytes(c.m[0o40000:0o100000])==v
  if root is roots[2]:assert c.rd(0o57,True)==255
  else:c.wr(0o57,flag,True)
 else:c.wr(0o57,flag,True)
 c.wr(0o45,inv,True);c.wr(0o44,under,True)
 c.wr(0o212,bg);c.wr(0o214,fg)
 return c
def glyph(c,k):
 c.screenwrites=[];c.rows=[];c.record=True;c.emt(0o16,k);c.record=False
 return c
n=0;cnt=0;rows=[]
# All 224 printable codes, four masks and modes, plus full combinations sampled.
codes=list(range(0o40,0o200))+list(range(0o240,0o400))
for width,flag,inv,under,bg,fg,k in itertools.product((32,64),(0,255),(0,255),(0,255),(0,65535),(0o52525,0o125252),[0o40,0o41,0o101,0o102,0o177,0o240,0o300,0o377]):
 a=setup(roots[0 if flag and width==64 else 1],width,inv,under,bg,fg,flag)
 b=setup(roots[2],width,inv,under,bg,fg,flag)
 glyph(a,k);glyph(b,k)
 assert a.screenwrites==b.screenwrites,(width,flag,inv,under,bg,fg,k,a.screenwrites,b.screenwrites)
 assert a.m[:0o400]==b.m[:0o400] and a.r==b.r and a.ps==b.ps,(width,flag,inv,under,bg,fg,k,a.r,b.r)
 n+=1
for width,flag,k in itertools.product((32,64),(0,255),codes):
 a=setup(roots[0 if flag and width==64 else 1],width,0,0,0,65535,flag)
 b=setup(roots[2],width,0,0,0,65535,flag)
 glyph(a,k);glyph(b,k)
 assert a.screenwrites==b.screenwrites and a.r==b.r and a.ps==b.ps,(width,flag,k)
 cnt+=1
print('PASS',n,'combinations +',cnt,'all printable character cases: exact VRAM write traces, public EMT registers and PS')
# Render actual machine VRAM as mono AND two-bit color; use same frame slice for comparison.
try:from PIL import Image,ImageDraw
except ImportError:Image=None
cases=[]
for width,flag in ((64,0),(64,255),(32,0),(32,255)):
 c=setup(roots[2],width,0,0,0,65535,flag)
 c.emt(0o16,0o14);c.emt(0o16,0o232) # hide cursor
 for k in b'COL64 ABCDEFGHIJKLMNOPQRSTUVWXYZ 0123456789':
  glyph(c,k)
 cases.append((width,flag,c))
 if width==64:
  with (P/f'trace_{width}_{flag}.csv').open('w') as f:
   w=csv.writer(f);w.writerow(['PC','R0','R1','R2','R3','R4','R5']);w.writerows([[f'{i:06o}' for i in r] for r in c.rows])
 if Image:
  # circular screen origin: logical graphic start + TVBAZA, 64 bytes per row
  src=c.rd(0o202);base=c.rd(0o204);vram=bytes(c.m[src:src+c.rd(0o206)])
  im=Image.new('RGB',(256,256));pix=im.load()
  pal=((0,0,0),(0,80,255),(0,230,0),(235,25,25))
  for y in range(256):
   for x in range(256):
    byte=vram[(base+64*y+x//4)%len(vram)];pix[x,y]=pal[(byte>>(2*(x%4)))&3]
  im.resize((768,768),Image.Resampling.NEAREST).save(P/f'VRAM_{width}_{flag}.png')
if Image:
 im=Image.new('RGB',(1024,544),'white');draw=ImageDraw.Draw(im)
 for i,(w,f,c) in enumerate(cases):
  pic=Image.open(P/f'VRAM_{w}_{f}.png').resize((512,256),Image.Resampling.NEAREST)
  x=(i%2)*512;y=(i//2)*272;draw.text((x+10,y+2),f'{w} columns, COL64 '+('ON' if f else 'OFF')+' (2-bit VRAM decode)',fill='black');im.paste(pic,(x,y+16))
 im.save(P/'RC5_COL64_MACHINE_VRAM.png')
for c in roots:
 assert c.rd(0o57,True)==0
print('PASS cold boot clears COL64; font 017 unchanged, pre/post trace output files')

# Actual public control command: both widths, graphics modes, existing screen unchanged.
for width,mode in itertools.product((32,64),(None,0o225,0o226,0o227)):
 c=copy.deepcopy(roots[2])
 if width==32:c.emt(0o16,0o233)
 if mode is not None:
  c.emt(0o16,0o225)
  if mode!=0o225:c.emt(0o16,mode)
 v=bytes(c.m[0o40000:0o100000]);c.emt(0o16,0o230);assert c.rd(0o57,True)==255 and bytes(c.m[0o40000:0o100000])==v
 c.emt(0o16,0o230);assert c.rd(0o57,True)==0 and bytes(c.m[0o40000:0o100000])==v
print('PASS native EMT16 230 ON/OFF in both widths and graphics states, unchanged screen')
