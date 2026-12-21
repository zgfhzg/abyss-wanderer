"""Bake indexed meshes for Forge. Y up, +Z forward. Python 3 + numpy."""
import numpy as np
from math import sin,cos,pi
import random,struct,pathlib
out=pathlib.Path(__file__).resolve().parents[1]/'Art'
V=np.array
tau=2*pi
steel='8594a7'; edge='dae2ec'; dark='384050'; iron='5e7087'; gold='bb925d'
skin='e4aa89'; hair='382520'; snow='bcc3d1'; ink='191421'; cloth='282632'
blue='182742'; hide='57392f'; belt='825439'; bone='cebe9c'; purple='ae55ff'
magic={purple,'ffc15a','68daff','ff4422'}
metal={steel,edge,dark,iron,gold}
def group(name,pivot=(0,0,0)):
 global verts,faces
 verts=[];faces=[]
 parts.append((name,pivot,verts,faces))
def vertex(p,c):
 verts.append((*p,*bytes.fromhex(c),255 if c in magic else 128 if c in metal else 0))
def join(a,b,n,loop=True):
 for i in range(n if loop else n-1):
  j=(i+1)%n
  faces.extend([(a+i,b+i,a+j),(a+j,b+i,b+j)])
def loft(c,rows,n=12): # y, x, z, radius x,z
 start=len(verts)
 for k,(y,x,z,w,d) in enumerate(rows):
  offset=len(verts)
  for j in range(n):
   a=tau*j/n
   vertex((x+w*cos(a),y,z+d*sin(a)),c)
  if k:join(offset-n,offset,n)
 for i in range(1,n-1):
  faces.extend([(start,start+i,start+i+1),(offset,offset+i+1,offset+i)])
def oval(c,x,y,z,w,h,d,n=10):
 loft(c,[(y+h*sin(a),x,z,w*cos(a),d*cos(a)) for a in (-1.42,-.83,-.28,.28,.83,1.42)],n)
def rod(c,a,b,r,t=None,n=8):
 a,b=V(a),V(b);u=b-a;u=u/np.linalg.norm(u)
 v=np.cross(u,[0,0,1] if abs(u[2])<.9 else [1,0,0]);v/=np.linalg.norm(v)
 w=np.cross(v,u)
 start=len(verts)
 for p,size in [(a,r),(b,r if t is None else t)]:
  for i in range(n):
   vertex(p+size*(v*cos(tau*i/n)+w*sin(tau*i/n)),c)
 join(start,start+n,n)
 for i in range(1,n-1):
  faces.extend([(start,start+i,start+i+1),(start+n,start+n+i+1,start+n+i)])
def stroke(c,pts,r,n=6):
 for a,b in zip(pts,pts[1:]):rod(c,a,b,r,n=n)
def band(c,y,w,d,h=.02,x=0,z=0):
 loft(c,[(y,x,z,w,d),(y+h,x,z,w*.98,d*.98)],16)
def cape(c):
 for j in range(10):
  k=len(verts)
  for i in range(21):
   u=i/10-1;t=j/9
   x=u*(.23+t*.23)-.54*t*t
   y=1.54-t*(1.12-.12*u*u)+(.039*sin(i*4)+.08*u)*t**6
   z=-.13-.21*t-.32*t*t+.046*sin(i*1.58)+.08*u*u
   vertex((x,y,z),gold if j==8 else c)
  if j:join(k-21,k,21,False)
def head(id):
 female=id in [1,8];gob=id==3;skel=id==4
 face='77935a' if gob else bone if skel else skin
 color=snow if female or id==7 else hair
 if id in (5,6):
  loft(dark,[(1.51,0,0,.19,.175),(1.79,0,0,.158,.17),(1.95,0,0,.055,.093),(2,0,-.04,.01,.01)])
  oval(ink,0,1.715,.135,.117,.168,.06)
  for s in [-1,1]:
   stroke(gold,[(s*.13,1.56,.145),(s*.11,1.79,.157),(0,1.924,.122)],.014)
   oval(purple,s*.042,1.74,.194,.028,.01,.01)
   rod(gold,(s*.128,1.78,0),(s*.256,2.06,-.08),.052,.003)
  if id==6:
   for i in range(32):
    a,b=tau*i/32,tau*(i+1)/32
    rod(gold,(.48*cos(a),1.75+.48*sin(a),-.34),(.48*cos(b),1.75+.48*sin(b),-.34),.012)
  return
 loft(face,[(1.571,0,.068,.046,.053),(1.615,0,.039,.087,.096),(1.707,0,.012,.122,.128),(1.82,0,0,.123,.126),(1.863,0,0,.083,.094)],16)
 for s in [-1,1]:
  oval(ink,s*.05,1.697,.131,.036 if skel else .023,.033 if skel else .009,.008)
  rod(color,(s*.021,1.714,.141),(s*.087,1.735,.11),.009,.005)
  if gob:rod(face,(s*.09,1.699,0),(s*.31,1.83,-.05),.068,.003)
  else:oval(face,s*.122,1.68,0,.019,.037,.02)
 rod(face,(0,1.66,.158),(0,1.712,.13),.015,.009)
 rod('834944',(-.028,1.634,.137),(.028,1.634,.137),.004)
 if skel or gob:return
 oval(color,0,1.797,-.026,.144,.111,.153,16)
 oval(color,0,1.712,-.078,.134,.124,.094)
 for j in range(21):
  a=tau*j/21
  x,z=cos(a),sin(a)
  top=random.uniform(1.85,1.907)
  loft(color if j%3 else ('b9bfdc' if female else '51352b'),[
    (1.66+.072*z+random.uniform(-.03,.03),.15*x-.048,.153*z-.012,.003,.003),
    (1.794,.123*x,.128*z-.003,.044,.043),
    (top,.104*x+.063,.106*z-.061,.006,.009)],7)
 if female:
  oval(snow,-.116,1.862,-.2,.107,.089,.108)
  loft(snow,[(1.34,-.555,-.33,.006,.006),(1.6,-.465,-.36,.056,.058),(1.847,-.282,-.33,.092,.095),(1.917,-.117,-.224,.075,.1),(1.944,-.056,-.167,.052,.069)])
  oval(gold,0,1.855,-.146,.066,.064,.045)
 if id in [7,9]:
  loft(color,[(1.44,0,.115,.01,.01),(1.59,0,.09,.1,.088),(1.65,0,.055,.111,.077)])
  rod('803832',(.06,1.65,.124),(.084,1.719,.112),.008)
def body(id):
 female=id in (1,8);boss=id in (5,6);skel=id==4
 plate=bone if skel else hide if id in (3,7) else dark if id==8 else steel
 mantle={6:'472566',8:'352246',9:'6e1b32'}.get(id,blue)
 if id not in (3,4,7):cape(mantle)
 rod(skin if not skel else bone,(0,1.43,0),(0,1.676,0),.082)
 if skel:
  rod(bone,(0,.84,0),(0,1.53,0),.036)
  for j in range(6):band(bone,1.15+.056*j,.16+.012*j,.124)
 else:
  loft(cloth,[(.79,0,0,.251,.17),(1.12,0,0,.165,.124),(1.432,0,0,.24,.158),(1.53,0,0,.139,.111)])
  for i in range(3):
   y=1.023+.082*i;w=.16+i*.012
   loft(iron,[(y,0,0,w+.025,.153),(y+.113,0,0,w,.13)])
   band(gold,y,w+.028,.157,.009)
  w=.214 if female else .249
  loft(plate,[(1.195,0,0,.169,.144),(1.28,0,.013,w,.164),(1.4,0,0,w+.01,.182),(1.49,0,0,w,.135),(1.54,0,0,.14,.112)],20)
  for s in [-1,1]:
   stroke(gold,[(0,1.201,.15),(s*.135,1.33,.162),(s*.18,1.46,.114)],.009)
   stroke(edge,[(0,1.201,.15),(s*.015,1.392,.179),(0,1.48,.15)],.012)
   rod(hide,(s*.203,1.478,.115),(s*.055,1.338,.184),.031)
   oval(gold,s*.133,1.407,.157,.016,.016,.016)
  for i in range(3):
   y=1.495+i*.036
   oval(mantle,0,y,0,.22-.024*i,.054,.166,16)
  for j in range(3):
   pts=[(.18*u,1.466+.031*j+.06*abs(u),.168-.05*u*u) for u in [-1,-.5,0,.5,1]]
   stroke(mantle,pts,.019)
  oval(gold,-.174,1.494,.106,.045,.045,.02)
  oval(purple,-.174,1.494,.129,.022,.022,.01)
  if id in (0,1):
   stroke(gold,[(-.174,1.56,.14),(-.136,1.494,.14),(-.174,1.432,.14),(-.212,1.494,.14),(-.174,1.56,.14)],.007)
   stroke(hide,[(-.19,1.464,.14),(-.09,1.395,.177),(.07,1.245,.171),(.178,1.063,.127)],.028)
 loft(mantle,[(.584,-.045,.17,.078,.025),(.967,0,.155,.117,.027)])
 for s in [-1,1]:
  stroke(gold,[(s*.102,.907,.183),(s*.036-.039,.641,.193),(-.045,.609,.196)],.005)
  stroke(gold,[(0,.869,.186),(.042*s,.793,.19),(-.029,.691,.193)],.005)
 band(hide,.949,.226,.182,.094)
 band(belt,1.008,.229,.184,.015)
 oval(gold,0,.995,.185,.055,.043,.016)
 oval(hide,0,.995,.198,.032,.022,.01)
 for s in (-1,1):
  x=s*(.166 if female else .185)
  oval(belt,x,.933,.115,.069,.088,.043)
  oval(gold,x,.958,.161,.01,.011,.008)
  k=s*.195;ankle=s*(.19 if female else .245);z=.084*s
  rod(bone if skel else cloth,(x*.59,.901,0),(k,.52,z),.052 if skel else .123,.042 if skel else .083)
  if not skel:
   for i in range(2):
    y=.726+i*.092
    loft(plate,[(y,x,0,.116,.147),(y+.123,x*.86,0,.097,.131)])
    band(gold,y,.116,.148,.011,x)
   rod(belt,(k,.629,z*.67),(k,.668,z*.63),.102)
  loft(plate,[(.134,ankle,z-.08,.068,.08),(.37,k,z-.029,.086,.096),(.5,k,z,.079,.085)])
  oval(iron,k,.5,z,.098,.107,.103)
  loft(plate,[(.398,k,z+.09,.014,.021),(.514,k,z+.076,.097,.074),(.595,k,z+.068,.035,.038)],8)
  rod(gold,(ankle,.151,z+.006),(k,.441,z+.084),.009)
  for j in (0,1):
   y=.212+j*.136
   u=(y-.134)/.236
   cx=ankle+(k-ankle)*u;cz=z-.08+.051*u
   band(belt,y,.075+.014*u,.088+.016*u,.022,cx,cz)
   oval(gold,cx+s*.04,y+.012,cz+.078+.014*u,.013,.016,.013)
  oval(hide,ankle,.076,z-.014,.086,.082,.151)
  band(cloth,.006,.095,.16,.035,ankle,z-.01)
  oval(iron,ankle,.071,z+.069,.093,.063,.109)
  band(gold,.156,.079,.092,.014,ankle,z-.073)
 head(id)
def arms(id,s):
 x=(.254 if id in (1,8) else .29)*s
 skel=id==4
 plate=bone if skel else belt if id==3 else steel
 rod(bone if skel else cloth,(x,1.426,0),(s*.352,1.112,.03),.044 if skel else .09,.059)
 if not skel:
  for j in range(2):
   w=(.172 if id==6 else .113 if id in (1,8) else .135)-.024*j
   y=1.396-.118*j
   loft(plate,[(y,x,0,w,.166),(y+.09,x*.95,0,w*.91,.145),(y+.163,x*.91,0,.047,.061)])
   band(gold,y,w+.002,.168,.016,x)
  oval(gold,x,1.451,.154,.023,.023,.012)
  for u in [-.072,.072]:
   oval(gold,x+u,1.426,.139,.009,.009,.009)
  if id!=7:rod(belt,(s*.343,1.157,.025),(s*.34,1.19,.022),.078)
  if id==7 and s==1:
   oval(gold,.35,1.117,.02,.094,.083,.09)
   rod(dark,(.351,1.105,.036),(.421,.904,.184),.088,.059)
 hand=(s*.423,.899,.189)
 marked=(s==1 and id in (0,1)) or (s==-1 and id==8)
 rod(iron if marked else dark if id==7 else plate,(s*.352,1.132,.03),hand,.074,.046)
 rod(gold,(s*.406,.937,.16),(s*.396,.964,.141),.061)
 oval(dark if marked else hide,*hand,.059,.081,.064)
 if marked:
  # Glowing diamond-shaped seal on the sword arm, projected onto its bracer.
  def rune(u,t):
   return (s*(.423-.071*t+u),.899+.233*t,.189-.159*t+.061-abs(u)*.37)
  stroke(purple,[rune(u,t) for u,t in [(0,.09),(0,.29),(-.037,.51),(0,.76),(.037,.51),(0,.29)]],.006)
  stroke(purple,[rune(0,.76),rune(0,.95)],.006)
  oval(purple,*rune(0,.51),.011,.017,.009)
 if id==8 and s==-1:
  for i in range(4):
   y=1.11-i*.042
   rod(bone,(-.36-i*.014,y,.05+i*.03),(-.37-i*.014,y-.021,.066+i*.03),.073)
   rod(purple,(-.401,y,.056+i*.033),(-.514,y+.124,.114+i*.032),.04,.002,5)
 if s==-1:return
 if id==7:
  rod(hide,(.43,.638,.178),(.43,1.34,.245),.036)
  rod(iron,(.43,1.29,.037),(.43,1.29,.45),.136,n=6)
  rod(gold,(.43,1.29,.17),(.43,1.29,.268),.144,n=6)
 elif id==8:
  rod(gold,hand,(.425,.68,.188),.01)
  oval(purple,.425,.589,.188,.091,.128,.091)
  for y in [.465,.702]:band(gold,y,.101,.099,.026,.425,.188)
 elif skel:
  pts=[(.42,.9+.65*sin(i*.157),.1+.26*cos(i*.157)) for i in range(-10,11)]
  stroke(belt,pts,.025);rod(bone,pts[0],pts[-1],.004)
 else:
  if id in (0,1):group('Weapon',hand)
  p=V(hand);axis=V([.27,-.64,.72]);side=V([.95,.29,-.099])
  rod(hide,p-axis*.192,p+axis*.164,.029)
  oval(gold,*(p-axis*.188),.04,.04,.04)
  h=p+axis*.137
  for sign in (-1,1):
   tip=h+side*sign*.182-axis*.049
   rod(gold,h,tip,.034,.009)
   rod(gold,tip,h+side*sign*.134+axis*.024,.01,.004)
  rod(gold,h-axis*.021,h+axis*.092,.051,.012)
  oval(purple,*h,.041,.043,.042)
  for j,(l,w) in enumerate([(.033,.057),(.143,.045),(.883,.033),(1.055,.001)]):
   k=len(verts)
   for i,d in enumerate([side,np.cross(axis,side)*.32,-side,-np.cross(axis,side)*.32]):
    vertex(h+axis*l+d*w,edge if i%2==0 else iron)
   if j:join(k-4,k,4)
def save(name,scale):
 with open(out/(name+'.meshbin'),'wb') as f:
  f.write(struct.pack('<I',len(parts)))
  for label,pivot,v,t in parts:
   assert len(v)<65535
   f.write(struct.pack('<16s3fII',label.encode(),*(V(pivot)*scale),len(v),len(t)))
   for x,y,z,*col in v:f.write(struct.pack('<3f4B',*(V([x,y,z])*scale),*col))
   for tri in t:f.write(struct.pack('<3H',*tri))
 print(name,sum(len(t) for _,_,_,t in parts))
random.seed(142)
for id,name in enumerate('Ash Frost Slime Goblin Archer Warden Keeper Valkan Elia Kyle'.split()):
 parts=[];group('Body')
 if id==2:
  oval('367677',0,.38,0,.552,.417,.54,16)
  for s in [-1,1]:oval('68daff',s*.154,.441,.49,.062,.044,.028)
 else:
  body(id)
  for s in [1,-1]:
   group('Blade' if s==1 else 'Brand',((.254 if id in (1,8) else .29)*s,1.43,0))
   arms(id,s)
 save(name,{3:.77,5:1.35,6:1.72}.get(id,1))

# Staggered cut stone, stepped plinths and two arcades on the far sides.
parts=[];group('Vault')
stone=['414456','44495a','505365','4a5060','383c4a']
def slab(x,y,z,w,h,d,c):
 # flat cap, pitched bevels
 def ring(shrink):
  a,b=w/2-shrink,d/2-shrink
  q=min(.055,a*.28,b*.28)
  return [(a,b-q),(a-q,b),(-a+q,b),(-a,b-q),(-a,-b+q),(-a+q,-b),(a-q,-b),(a,-b+q)]
 for level,inset in [(y-h,0),(y-.038,0),(y,.027),(y,.053)]:
  k=len(verts)
  for dx,dz in ring(inset):vertex((x+dx,level,z+dz),c)
  if level>y-h:join(k-8,k,8)
 for i in range(1,7):faces.append((k,k+i+1,k+i))
for row in range(18):
 for col in range(19):
  x=(col-9)*.98+(.245 if row%2 else -.245)
  slab(x,random.uniform(-.016,0),(row-8.5)*.79,.976,.36,.787,random.choice(stone))
def wall(length,z):
 for i in range(-length,length+1,4):
  for j in range(6):
   slab(i,.5*j+.48,z,.61,.503,.76,random.choice(stone))
  for y in [.16,.37,2.21,2.44,3.12]:slab(i,y,z,.85,.21,.97,iron)
  zz=z-.73
  slab(i,.4,zz,.56,.45,.56,dark)
  slab(i,.48,zz,.64,.11,.64,iron)
  band(gold,.79,.312,.312,.045,i,zz)
  loft(dark,[(.49,i,zz,.135,.135),(.8,i,zz,.316,.316)])
  for j in range(5):
   a=tau*j/5
   rod('68daff' if i%8 else 'ffc15a',(i+.11*sin(a),.81,zz+.11*cos(a)),(i+.16*sin(a),random.uniform(1.1,1.55),zz+.16*cos(a)),.108,.003,5)
  if i==length:break
  for b in range(11):
   x=i+.42+b*.316
   rod(dark,(x,0,z),(x,2.18+1.39*sin(b*pi/10),z),.033)
  for h in [.45,1.92]:rod(iron,(i,h,z),(i+4,h,z),.052)
  for b in range(16):
   a=pi*(b+.045)/16;end=pi*(b+.955)/16
   rod(random.choice(stone),(i+2+2*cos(a),2.14+1.59*sin(a),z),(i+2+2*cos(end),2.14+1.59*sin(end),z),.28,n=8)
wall(8,7)
k=len(verts)
wall(6,9)
for j in range(k,len(verts)):
 x,y,z,*cs=verts[j];verts[j]=(z,y,-x,*cs)
for i in range(15):
 x,z=(-8.72,random.uniform(-6,6)) if i%2 else (random.uniform(-8,8),-6.67)
 for j in range(5):
  dx,dz=random.uniform(-.24,.24),random.uniform(-.23,.23)
  rod(purple if j==1 else '604694',(x+dx,-.12,z+dz),(x+dx*2,random.uniform(.19,.89),z+dz*2),.115,.004,5)
for r,c in [(2.8,gold),(2.91,iron),(3.1,iron)]:
 for i in range(64):
  a,b=tau*i/64,tau*(i+1)/64
  rod(c,(r*cos(a),.001,r*sin(a)),(r*cos(b),.001,r*sin(b)),.013,n=4)
save('Vault',1)
