from pathlib import Path
import struct,hashlib
P=Path(__file__).parent
PRE=(P.parent/'RC5_PRE_GLYPH_RESEARCH_CHECKPOINT/RC5_FONT017_PRE_GLYPH_FIX_TEST_ONLY.rom').read_bytes()
SAFE=(P.parent/'RC5_PRE_GLYPH_RESEARCH_CHECKPOINT/RC5_FONT017_PARADISE_SAFE_BASE.rom').read_bytes()
ORIG=(P/'RC4_NATIVE_VECTOR_X2Y3.rom').read_bytes()
assert hashlib.sha256(PRE).hexdigest()=='8e98f3b07ae660db11eb44488f9cec299be91158ec22144c4477ea221b4fbd06'
def fold(s):
 while s>>16:s=(s&65535)+(s>>16)
 return s
def put(b,a,*w):struct.pack_into('<'+'H'*len(w),b,a-0o100000,*w)
def get(b,a):return struct.unpack_from('<H',b,a-0o100000)[0]
def checksum(b):
 put(b,0o117776,0);put(b,0o117776,65535-fold(sum(struct.unpack('<4096H',b))))
 assert fold(sum(struct.unpack('<4096H',b)))==65535
def fix(b):
 b=bytearray(b);assert get(ORIG,0o116672)==0o227
 put(b,0o116672,0o227);checksum(b);return b
def save(name,b):
 (P/(name+'.rom')).write_bytes(b);(P/(name+'.BIN')).write_bytes(b)
 w=struct.unpack('<4096H',b)
 (P/(name+'.ASM')).write_text('.ASECT\n.=100000\n'+''.join(f'.WORD {v:06o}\n' for v in w)+'.END\n')
 (P/(name+'.LST')).write_text(''.join(f'{0o100000+2*i:06o} {v:06o}\n' for i,v in enumerate(w)))
class Asm:
 def __init__(self,b,a):self.b=b;self.a=a;self.labels={};self.fix=[];self.start=a
 def e(self,*w):put(self.b,self.a,*w);self.a+=2*len(w)
 def label(self,n):self.labels[n]=self.a
 def br(self,op,t):self.fix.append((self.a,op,t,'br'));self.e(0)
 def sob(self,r,t):self.fix.append((self.a,0o77000|r<<6,t,'sob'));self.e(0)
 def pcrel(self,op,t):self.e(op,(t-self.a-4)&65535)
 def done(self):
  for a,op,t,k in self.fix:
   t=self.labels[t] if isinstance(t,str) else t;d=(t-a-2)//2
   if k=='br':assert -128<=d<=127;w=op|(d&255)
   else:assert -63<=d<0;w=op|-d
   put(self.b,a,w)
  return self.a
def build():
 b=fix(PRE)
 # The public disabled EMT entry at 103062/64 remains in place.
 # R4 is scratch for SIMBOL (also clobbered by the 32-column path).
 # Set 10 rows up front instead of 9 plus INC in mono.
 put(b,0o102772,0o12)
 a=Asm(b,0o103000);a.br(0o1000,0o103072)
 # retain original inversion computation exactly
 a.e(*[get(PRE,x) for x in range(0o103002,0o103022,2)])
 a.br(0o400,'row')
 a.label('next');a.pcrel(0o4767,0o111434)
 a.label('row');a.e(0o111104);a.e(0o105737,0o57);a.br(0o1400,'raw')
 a.e(0o106304,0o151104,0o142704,0o125)
 a.label('raw');a.e(0o5201,0o74004,0o110413);a.sob(2,'next')
 a.br(0o400,0o103066)
 print('mono end',oct(a.done()),a.labels)
 assert a.a==0o103062
 assert get(b,0o103062)==0o6700 and get(b,0o103064)==0o207
 a=Asm(b,0o103066);a.pcrel(0o167,0o106756);assert a.a==0o103072
 # 32-column path: avoid the extra stack flag; decide total number of rows once.
 a=Asm(b,0o103072);a.pcrel(0o105767,0o44);a.br(0o1400,'start');a.e(0o5302)
 a.label('start');a.pcrel(0o16705,0o214)
 a.label('loop');a.e(0o5000,0o152100);a.br(0o1400,'mask')
 a.e(*[get(PRE,x) for x in range(0o103102,0o103134,2)])
 a.label('mask');a.pcrel(0o105767,0o45);a.br(0o1400,'colors');a.e(0o5100)
 a.label('colors');a.pcrel(0o16704,0o212);a.e(0o74504,0o40004,0o74504,0o10413)
 a.pcrel(0o4767,0o111434);a.sob(2,'loop')
 a.pcrel(0o105767,0o44);a.br(0o1400,'end');a.pcrel(0o16713,0o214)
 a.label('end');a.e(0o12700,1,0o207)
 print('color end',oct(a.done()),a.labels)
 assert a.a<=0o103222
 # 103226 BNE used to return via 103220; now use same RTS at end of compact path.
 ret=a.a-2
 put(b,0o103226,0o1000|(((ret-0o103230)//2)&255))
 # 230 was the unused display-control code. Its previous table entry
 # went directly to RTS at 104720. 104714..104717 held the retired MTPS #4
 # tail (RC4 redirected the only legacy path to 101122).
 assert get(b,0o104714)==0o106427 and get(b,0o104716)==4
 assert b[0o4437]==0o134 and get(b,0o104720)==0o207
 b[0o4437]=(0o104714-0o104430)//2
 put(b,0o104714,0o105137,0o57) # COMB @#57; existing RTS at 104720
 # Equal ZAP/STIR flags (text or non-drawing GRAF): halve only joystick
 # direction wait. Mouse enters at 105640; buttons enter at 105612.
 # Explicit design choice: GRAF free-cross motion speeds up too.
 d=(0o104710-0o105254)//2;assert -128<=d<=127
 put(b,0o105252,0o1400|(d&255))
 checksum(b);return b
if __name__=='__main__':
 save('RC5_PRE_REPAIRED',fix(PRE));save('RC5_SAFE_REPAIRED',fix(SAFE))
 b=build();save('RC5_COL64_INTEGRATED_TEST',b)
 # Reproducible R04 alternative: copy exactly the 208*10 byte font from RC4.
 r=bytearray(b);lo=0o112036-0o100000;hi=0o116076-0o100000
 r[lo:hi]=ORIG[lo:hi];checksum(r);save('RC5_COL64_R04_TEST',r)
