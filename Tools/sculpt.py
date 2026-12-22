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
 player=id in (0,1)
 x=(.254 if id in (1,8) else .29)*s
 skel=id==4
 plate=bone if skel else belt if id==3 else steel
 if not player:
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
 if player:
  for j in range(4):
   y=.858+.021*j
   rod(dark,(s*.463,y,.191),(s*.41,y,.245),.014,.012,6)
  rod(hide,(s*.393,.938,.211),(s*.383,.898,.239),.019,.015)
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
  if player:group('Weapon',hand)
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
# The two player rigs share pivots, grip and proportions. Sculpted locks follow
# a tapered spline instead of radial spikes. Keep the cloth in the body draw.
def lock(c,a,b,d,r):
 a,b,d=map(V,(a,b,d))
 start=len(verts)
 for i in range(7):
  t=i/6
  p=a*(1-t)**2+2*t*(1-t)*b+t*t*d
  axis=(1-t)*(b-a)+t*(d-b)
  axis/=np.linalg.norm(axis)
  u=np.cross(axis,[1,0,0]);u/=np.linalg.norm(u)
  v=np.cross(u,axis)
  for j in range(6):
   angle=j*tau/6
   vertex(p+r*(.06+.94*sin(.31+2.83*t)**.72)*(cos(angle)*u+.83*sin(angle)*v),c)
  if i:join(start+6*(i-1),start+6*i,6)

def portrait(f):
 face='dea68d' if f else 'bf856b'
 brow='675050' if f else '362021'
 colors=['8c92a5','acaebe','d3d3db','bdbecd'] if f else ['261b19','39221b','603b2a','492f24']
 w=.104 if f else .112
 loft(face,[(1.582,0,.084,.032,.038),(1.606,0,.054,.062 if f else .078,.082),
    (1.645,0,.03,w*.88,.108),(1.682,0,.022,w,.122),(1.71,0,.016,w,.121),
    (1.746,0,.01,w*1.02,.131),(1.802,0,0,w*.98,.125),(1.855,0,0,.071,.08)],24)
 for s in (-1,1):
  oval(face,s*w,1.68,.009,.018,.035,.016)
  if f:rod(gold,(s*w,1.655,.02),(s*w,1.624,.022),.006,.001)
  # Canthi, iris, lid and brow follow the front plane of each cheek.
  rod('ecd7c4',(s*.021,1.703,.136),(s*.064,1.708,.117),.006,.004)
  oval('28303b',s*.042,1.706,.132,.007,.007,.004,8)
  stroke(ink,[(s*.019,1.705,.136),(s*.044,1.713,.132),(s*.071,1.711,.113)],.0027)
  stroke(brow,[(s*.018,1.723,.14),(s*.052,1.734,.127),(s*.083,1.731,.099)],.005 if f else .007)
  rod('92524b' if f else '80473c',(0,1.63,.14),(s*.029,1.631,.132),.0038,.001)
 loft(face,[(1.658,0,.141,.013,.007),(1.667,0,.149,.016,.014),(1.72,0,.13,.009,.009)],10)
 oval(colors[0],0,1.789,-.022,w+.019,.095,.154,18)
 oval(colors[0],0,1.719,-.072,w+.01,.12,.088,16)
 for j in range(24):
  a=tau*j/24;x=cos(a);z=sin(a)
  end=(.119*x-.031*max(0,z),1.677+(.134 if f else .103)*z+.013*sin(j*4),.139*z-.012)
  lock(colors[j%4],(.047*x,1.854,.047*z-.043),
       (.162*x-.022,1.856+.024*sin(j),(.154 if f else .172)*z-.01),end,.029 if f else .036)
 for s in (-1,1):
  for i in range(5):
   u=i/4
   lock(colors[(i+1)%4],(-.034,1.82+.05*u,.086-.065*u),
        (s*.155,1.834+.098*u,.19-.055*u),
        (s*(.111+.01*u),1.557+.1*u if f else 1.741+.032*u,.073-.09*u),.018 if f else .029)
 if f:
  rod(gold,(0,1.824,-.125),(-.025,1.849,-.18),.049,.044)
  for j in range(13):
   a=tau*j/13
   lock(colors[j%4],(-.02,1.841,-.155),(-.235+.14*cos(a),2.048+.07*sin(a),-.35+.12*sin(a)),
        (-.32+.105*cos(a)+.053*sin(3*a),1.196+.152*sin(a),-.382+.068*sin(a)),.044)
 else:
  for j in range(6):
   lock(colors[j%4],(.057,1.828,.095),(-.12+.019*j,1.899,.209),(-.096+j*.018,1.727+j*.016,.135),.021)

def hero(f):
 w=.203 if f else .237
 waist=.142 if f else .169
 # Pleated cloak, asymmetric hem, double selvedge and shadowed lining.
 for j in range(16):
  k=len(verts);t=j/15
  for i in range(33):
   u=i/16-1
   x=u*(.244+.19*t)-.196*t*t
   y=1.518-t*(1.252-.183*u*u)+(.033*sin(i*4)+.087*u)*t**7
   z=-.111-.228*t-.19*t*t+(.027+.036*t)*sin(15*u+1.7*t)+.07*u*u
   vertex((x,y,z),gold if i in (0,32) or j==15 else '101a31' if i%7 in (4,5) else '1e3154')
   verts[-1]=(*verts[-1][:6],32)
  if j:join(k-33,k,33,False)
 rod(skin,(0,1.46,0),(0,1.682,0),.073,.066)
 loft(cloth,[(.812,0,0,.198,.132),(1.08,0,0,waist,.114),(1.46,0,0,w,.135),(1.522,0,0,.126,.081)])
 # Cuirass with a raised keel and graduated lames.
 for i in range(3):
  y=1.012+i*.079;r=waist+.023-.012*sin(i*1.7)
  loft(iron,[(y,0,0,r,.143),(y+.03,0,0,r,.14),(y+.108,0,0,r-.016,.118)],18)
  band(gold,y,r+.002,.144,.006)
 loft(steel,[(1.201,0,0,waist,.134),(1.27,0,.01,w-.028,.149),
       (1.362,0,.012,w,.175),(1.415,0,0,w+.004,.17),(1.495,0,0,w-.033,.115),(1.526,0,0,.137,.1)],24)
 for s in [-1,1]:
  for j,c in enumerate([gold,dark,edge]):
   a=.014*j
   stroke(c,[(0,1.199+a,.138),(.098*s,1.268+a,.148),(.17*s,1.375+a,.134),(w*s,1.456,.084)],.004)
  stroke(edge,[(0,1.202,.14),(s*.011,1.36,.189),(0,1.468,.143)],.006)
  for i in range(3):
   y=.71+i*.086;x=s*(.178-.012*i)
   loft(iron,[(y,x,0,.091,.148),(y+.092,x*.94,0,.086,.137),(y+.129,x*.89,0,.068,.109)])
   band(gold,y,.092,.15,.007,x)
 loft(blue,[(.534,-.052,.17,.047,.019),(.692,-.017,.167,.089,.023),(.999,0,.132,.115,.027)])
 for s in [-1,1]:
  stroke(gold,[(s*.098,.945,.168),(s*.052-.028,.659,.195),(-.05,.571,.188)],.004)
  stroke(gold,[(0,.861,.186),(.044*s,.779,.192),(-.023,.677,.193)],.004)
 band('35221f',.944,.211,.17,.09)
 band(belt,1.018,.213,.173,.012)
 for y in [.955,1.017]:rod(gold,(-.055,y,.175),(.055,y,.175),.007)
 for s in [-1,1]:rod(gold,(s*.055,.955,.175),(s*.055,1.017,.175),.007)
 for j in range(3):
  pts=[(-.177,1.473,.121),(-.083,1.381,.185),(.052,1.233,.159),(.156,1.026,.126)]
  stroke([hide,gold,belt][j],[(x+[0,-.018,.017][j],y,z+[0,.014,.014][j]) for x,y,z in pts],[.025,.003,.005][j])
 for i in range(3):
  y=1.471+i*.037
  oval(blue,0,y,0,.201-.024*i,.052,.161,16)
  stroke('243859',[(.202*u,y+.058*abs(u),.169-.078*u*u) for u in [-1,-.5,0,.5,1]],.021)
 oval(gold,-.172,1.481,.145,.039,.041,.017)
 oval(purple,-.172,1.481,.162,.017,.019,.009)
 for s in [-1,1]:stroke(gold,[(-.172,1.546,.156),(-.172+s*.041,1.479,.16),(-.172,1.414,.171)],.005)
 portrait(f)
 for s in (1,-1):
  x=s*(.241 if f else .271)
  group('Blade' if s==1 else 'Brand',(x,1.43,0))
  rod(cloth,(x,1.43,0),(s*.352,1.112,.03),.083,.062)
  for j in range(3):
   y=1.394-j*.064;cx=x+.024*j*s;r=(.13 if not f else .114)-.012*j;d=.171-.017*j
   loft(steel if not j else iron,[(y,cx,0,r,d),(y+.034,cx,0,r*.98,d*.97),
      (y+.09,cx*.96,0,r*.74,d*.78),(y+.129,cx*.93,0,r*.34,d*.44),(y+.134,cx*.92,0,.015,.02)],16)
   band(gold,y,r+.002,d+.002,.009,cx)
   band(dark,y+.011,r,d,.006,cx)
  for u in [-.063,0,.063]:oval(gold,x+u,1.426,.164-u*u*6,.009,.01,.007,7)
  stroke(gold,[(x,1.503,.105),(x+.031,1.455,.149),(x,1.418,.169),(x-.031,1.455,.149),(x,1.503,.105)],.004)
  rod(belt,(s*.338,1.151,.024),(s*.333,1.186,.022),.077)
  arms(f,s)
 for s,side in [(1,'R'),(-1,'L')]:
  h=s*.109;k=s*(.145 if f else .17);a=k+s*.035;z=.06*s
  group('Thigh'+side,(h,.892,0))
  rod(cloth,(h,.908,0),(k,.519,z),.106,.077)
  rod(hide,(k,.611,z*.75),(k,.654,z*.66),.092)
  group('Shin'+side,(k,.51,z))
  loft(dark,[(.09,a,z-.06,.069,.085),(.209,a,z-.05,.061,.07),(.363,k,z-.036,.082,.088),(.51,k,z,.073,.072)])
  oval(iron,k,.502,z,.084,.09,.093)
  loft(steel,[(.397,k,z+.087,.009,.012),(.506,k,z+.067,.081,.065),(.598,k,z+.059,.036,.038)],8)
  rod(gold,(a,.153,z+.036),(k,.444,z+.111),.005)
  for y in (.194,.356):
   u=(y-.194)/.162
   band(hide,y,.069+.017*u,.081+.013*u,.021,a+(k-a)*u,z-.055+.019*u)
  loft(hide,[(.013,a,z-.002,.081,.15),(.074,a,z,.08,.151),(.121,a,z-.044,.068,.104),(.169,a,z-.057,.065,.078)])
  band(ink,.006,.082,.151,.024,a,z)
  loft(iron,[(.032,a,z+.079,.082,.081),(.068,a,z+.078,.079,.08),(.096,a,z+.067,.06,.055)])

def save(name,scale):
 # The two anatomy bases are inputs for Blender. Never overwrite its exports.
 dest=out.parent/'Builds/Base' if name in ('Ash','Frost') else out
 dest.mkdir(exist_ok=True,parents=True)
 with open(dest/(name+'.meshbin'),'wb') as f:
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
 if id<2:
  hero(id)
  # Mark steel plates separately from trim, blades and environment metal.
  for part,_,points,_ in parts:
   if part not in ('Body','Blade','Brand'):continue
   for j,v in enumerate(points):
    if bytes(v[3:6]).hex() in (steel,iron) and v[1]>1.18:
     points[j]=(*v[:6],160)
  # Preserve the v0.3 deterministic environment seed.
  for _ in range(42):random.random()
 elif id==2:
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
# A continuous relief-mapped stone surface. Grid vertices receive local light.
for j in range(29):
 k=len(verts)
 for i in range(37):
  vertex(((i-18)*.5,-.014,(14-j)*.5),'ffffff')
  verts[-1]=(*verts[-1][:6],64)
 if j:
  for i in range(36):
   u=k+i
   faces.extend([(u-37,u-36,u),(u,u-36,u+1)])
# Cutaway foundation, chipped perimeter and broken stones.
for j in range(2):
 k=len(verts)
 for i in range(-9+j*2,9-j*2):
  z=-6.98-j*2
  slab(i+.5,.048,z,.997,.86,.37,random.choice(stone))
  slab(i+.5,-.52,z,.994,.22,.56,iron)
  for h in range(3):
   x=i+random.random()
   r=random.uniform(.025,.117)
   rod(random.choice(stone),(x,-.032,z+.19+h*.081),(x+r*.3,r*.5,z+.21+h*.081),r,r*.57,5)
 if j:
  for u in range(k,len(verts)):
   x,y,z,*cs=verts[u];verts[u]=(z,y,-x,*cs)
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
  fire='68daff' if i%8 else 'ffc15a'
  for j in range(6):
   a=tau*j/6
   x=i+.125*sin(a);w=zz+.125*cos(a);h=random.uniform(1.14,1.52)
   loft(fire,[(.81,x,w,.098,.098),(.93,x+.026,w,.091,.096),(1.04,x-.021,w,.048,.054),(h,x+.079,w,.001,.001)],5)
   rod(gold,(i+.288*sin(a),.78,zz+.288*cos(a)),(i+.241*sin(a),.98,zz+.241*cos(a)),.027,.005,5)
   for u in range(2):
    p=(x+random.uniform(-.075,.075),h+random.uniform(.061,.46),w)
    rod(fire,p,(p[0]+.01,p[1]+.045,w),.014,.002,4)
  if i==length:break
  for b in range(11):
   x=i+.42+b*.316
   rod(dark,(x,0,z),(x,2.18+1.39*sin(b*pi/10),z),.033)
  for h in [.45,1.92]:rod(iron,(i,h,z),(i+4,h,z),.052)
  # Recessed frame, masonry voussoirs and a hanging pennant.
  slab(i+2,4.66,z+.71,4.09,4.8,.32,'111325')
  for b in range(15):
   k=len(verts)
   for depth in (-.29,.24):
    for radius,h in [(1.595,1.45),(1.986,1.88)]:
     for q in (.012,.988):
      angle=pi*(b+q)/15
      vertex((i+2+radius*cos(angle),2.14+h*sin(angle),z+depth),stone[b%5])
   for A,B,C,D in [(0,1,3,2),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3),(4,6,7,5)]:
    faces.extend([(k+A,k+B,k+C),(k+A,k+C,k+D)])
  for base in (.31,3.69):
   for y in (.14,1.96,2.07):band(gold,y,.12,.12,.054,i+base,z-.23)
   rod(iron,(i+base,0,z-.23),(i+base,2.09,z-.23),.091)
  slab(i+2,4.18,z,4.01,.24,.87,iron)
  # Folds follow the emblem UV, with a split hem.
  for j in range(9):
   k=len(verts)
   for t in range(11):
    u=t/10
    vertex((i+2+(u-.5)*.93,1.74+j*.28+.41*abs(u-.5)*(1-j/8),z-.36+.058*sin(14*u)),'ffffff')
    verts[-1]=(*verts[-1][:6],80)
   if j:join(k-11,k,11,False)
  rod(gold,(i+1.37,4,z-.42),(i+2.63,4,z-.42),.041)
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
# Inlaid compass, a weathered eight-point seal.
for j in range(16):
 a=j*pi/8
 def radial(r,d=0):return (r*cos(a+d),.006,r*sin(a+d))
 for side in (-1,1):
  stroke('957345',[radial(2.52 if j%2 else 1.94),radial(2.81,.073*side),radial(3.16)],.014,4)
for r,c in [(2.8,'a38758'),(2.91,'7f745b'),(3.1,'715a49')]:
 for i in range(64):
  a,b=tau*i/64,tau*(i+1)/64
  rod(c,(r*cos(a),.001,r*sin(a)),(r*cos(b),.001,r*sin(b)),.013,n=4)
# Stone material ID used by the runtime PBR surface.
vault_stone = set(stone + [iron, '111325'])
for i, vertex_data in enumerate(verts):
 if bytes(vertex_data[3:6]).hex() in vault_stone and vertex_data[6] in (0,128):
  verts[i]=(*vertex_data[:6],72)
seal_palette = {'957345', 'a38758', '7f745b', '715a49'}
for i, v in enumerate(verts):
 x,y,z,*_ = v
 if bytes(v[3:6]).hex() in seal_palette and abs(y)<.08 and 1.5<(x*x+z*z)**.5<3.3:
  verts[i]=(*v[:6],96)
def in_gate_opening(triangle):
 x,y,z=(sum(verts[i][axis] for i in triangle)/3 for axis in range(3))
 return -5.08<x<-.58 and z>6.52 and y>.08
faces=[tri for tri in faces if not in_gate_opening(tri)]
save('Vault',1)
