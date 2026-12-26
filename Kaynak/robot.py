# -*- coding: utf-8 -*-
import cadquery as cq
import numpy as np
import os,sys,math,pathlib,itertools,json
from pathlib import Path
from math import cos,sin,radians,pi
C=cq.Workplane
root=Path(__file__).resolve().parent/'Yeni_cikti'
for p in ['STEP','STL','REF']: (root/p).mkdir(parents=True,exist_ok=True)
def rect(x1,x2,y1,y2,z1,z2,r=0):
 w=C("XY",origin=((x1+x2)/2,(y1+y2)/2,z1)).box(x2-x1,y2-y1,z2-z1,centered=(True,True,False))
 return w.edges("|Z").fillet(r) if r else w
def cyl(r,z1,z2,x=0,y=0):return C('XY',origin=(x,y,z1)).circle(r).extrude(z2-z1)
def slot(x,y,l,d,z1,z2,a=0):return C('XY',origin=(x,y,z1)).slot2D(l,d,a).extrude(z2-z1)
def holes(w,pts,d,z1=-75,z2=85):
 for x,y in pts:w=w.cut(cyl(d/2,z1,z2,x,y))
 return w
def mount(w,z):
 w=w.cut(rect(-31.35,11.05,-10.65,10.65,z-6,z+1,1.35))
 for x in (-34.75,14.45):
  for y in (-5,5):w=w.cut(slot(x,y,4.25,3.45,z-6,z+1))
 return w
ink='263342'; snow='EDF3F7'; metal='A7B0B9'; orange='EA6524'; black='191F28'; gray='526477'
parts={}
def part(name,w,c=snow,pr=True,flip=0):
 s=w.val() if isinstance(w,cq.Workplane) else w
 assert len(s.Solids())==1 and s.isValid(),name
 s=s.Solids()[0];parts[name]=(s,c,pr)
 print(name,round(s.Volume()/1000,2),flush=True)
 if 'check' in sys.argv or 'preview' in sys.argv:return name
 fn=root/('STEP' if pr else 'REF')/(name+'.step')
 s.exportStep(str(fn))
 if pr:
  if flip: s=s.rotate((0,0,0),(1,0,0),flip)
  b=s.BoundingBox()
  s=s.translate((-(b.xmin+b.xmax)/2,-(b.ymin+b.ymax)/2,-b.zmin))
  dest=root/'STL'/(name+'.stl')
  s.exportStl(str(dest),0.035,0.12,relative=False)
  clean_stl(dest)
 return name
def clean_stl(dest):
 data=np.fromfile(dest,dtype=[("n","<3f4"),("v","<9f4"),("a","<u2")],offset=84)
 a,b,c=data["v"].reshape(-1,3,3).transpose(1,0,2).astype(float)
 mask=np.linalg.norm(np.cross(b-a,c-a),axis=1)>1.e-9
 data=data[mask]
 pts,indices=np.unique(data['v'].reshape(-1,3),axis=0,return_inverse=True)
 t=indices.reshape(-1,3)
 line=np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]])
 edges,count=np.unique(np.sort(line,axis=1),axis=0,return_counts=True)
 ends=np.unique(edges[count==1].ravel())
 additions=[]
 for i,j in edges[count==1]:
  ab=(pts[j]-pts[i]).astype(float)
  for k in ends:
   if k==i or k==j:continue
   ac=(pts[k]-pts[i]).astype(float)
   if np.linalg.norm(np.cross(ac,ab))>1e-6 or not 0<ac@ab<ab@ab:continue
   q=np.flatnonzero((t==i).any(axis=1)&(t==j).any(axis=1))[0]
   extra=data[q].copy()
   data['v'][q].reshape(3,3)[t[q]==j]=pts[k]
   extra['v'].reshape(3,3)[t[q]==i]=pts[k]
   additions.append(extra)
   break
 if additions:data=np.concatenate([data,np.array(additions,dtype=data.dtype)])
 dest.write_bytes(dest.read_bytes()[:80]+int(len(data)).to_bytes(4,'little')+data.tobytes())
# Dört masa kulağı ve kablo çıkışı
w=cyl(51,0,40).edges('>Z').fillet(1.35)
for i in (1,-1):
 for j in (1,-1):
  w=w.union(cyl(10,0,6,i*40,j*40).edges('>Z').fillet(1.2))
  w=holes(w,[(40*i,40*j)],5.5)
w=mount(w.cut(cyl(46.5,-1,35)),40)
w=w.cut(rect(-9,9,-53,-43,-1,9)).cut(C('XZ',origin=(0,-43,9)).slot2D(18,8).extrude(12))
base=part("01_Taban",w,ink,True,180)
if 'base' in sys.argv:quit()

# 14 mm PCD delikli 25T disk
def drive(w):
 return holes(holes(w,[(0,0)],7.1),[(7,0),(0,7),(-7,0),(0,-7)],3.4)
def ring(ro,ri,a,b):
 return cyl(ro,a,b).cut(cyl(ri,a-1,b+1))
race=part('02_Kayma_halkasi',ring(49,42,40,54.5),ink)
# Eksenler arası açıklık 50.5, parçayı rahat takmak için tablada toplam 0.4 boşluk
w=drive(cyl(49,56,61).edges('>Z').fillet(1))
# tower frame (+X along up, +Y along left, +Z toward viewer) in XY plane of table: +X right +Y back
for yl in (-28.2,27.7):
 w=w.union(rect(-17,17,yl,yl+5,60,83,1.2).edges('>Z').fillet(2.5))
 for x in [-9,9]:
  for z in [68,78]:
   w=w.cut(C('XZ',origin=(x,yl+6,z)).circle(1.8).extrude(7))
for a in [-1,1]:
 # cable tie anchor
 w=w.cut(slot(32*a,0,11,4,55,62,90))
deck=part('03_Doner_tabla',w)
bolt=[(i,j) for i in (-55,-45) for j in (-9,9)]
ears=[(i,j) for i in (-34.75,14.45) for j in (-5,5)]
corners=[(i,j) for i in (-34,14) for j in (-13.7,13.7)]
def foot(z1,z2):
 w=rect(-60,-39,-17.5,17.5,z1,z2,2.1)
 w=w.cut(rect(-57,-42,-4.7,4.7,z1-1,z2+1,3))
 return holes(w,bolt,3.5)
def case_outline(z1,z2):
 return rect(-60,20,-17.5,17.5,z1,z2,4)
w=mount(case_outline(2,7),7).union(foot(2,23))
w=w.cut(rect(-57,-42,-4.7,4.7,0,25,3))
w=holes(holes(w,bolt,3.5),corners,3.4)
front=part("04_Servo_cerceve",w)
w=case_outline(-26.5,-21).union(foot(-26.5,2))
w=w.cut(rect(-57,-42,-4.7,4.7,-30,5,3))
w=holes(w,bolt,3.5)
for i in (-1,1):
 # cable channels behind the rails
 l,h=sorted([11.2*i,17.5*i])
 w=w.union(rect(-44,18,l,h,-22,2,2.75))
 w=w.cut(rect(-28,8,l-1,h+1,-17,-2,0.7).edges('|Y').fillet(3))
w=w.cut(rect(-29,-9,-8,8,-28,-20,4))
# nut access behind ear and heat set insert tapers
for x,y in ears:w=w.cut(cyl(3.6,-28,-20,x,y))
w=holes(w,corners,4.05,-4.3,3)
w=holes(w,[(0,0)],5.55,-28,-20)
back=part("05_Servo_besik",w)
if 'cage' in sys.argv:quit()

L1,L2=110,100
def profile(L,z,t,tool=False):
 # Tangent neck and radiused motor end
 a=L-55
 if tool:
  return (C('XY',origin=(0,0,z)).moveTo(0,-16).lineTo(54,-16)
  .threePointArc((61,-9),(54,-2)).lineTo(35,-2)
  .spline([(25,1),(14,10),(0,16)],tangents=[(-1,0),(-1,0)],includeCurrent=True)
  .threePointArc((-16,0),(0,-16)).close().extrude(t))
 return (C('XY',origin=(0,0,z)).moveTo(0,16)
  .spline([(a*0.48,11.8),(a,16)],tangents=[(1,0),(1,0)],includeCurrent=True)
  .lineTo(a+8,16).threePointArc((a+14,14),(a+16,8)).lineTo(a+16,-8)
  .threePointArc((a+14,-14),(a+8,-16)).lineTo(a,-16)
  .spline([(a*0.48,-11.8),(0,-16)],tangents=[(-1,0),(-1,0)],includeCurrent=True)
  .threePointArc((-16,0),(0,16)).close().extrude(t))
gripbolts=[(32,-9),(54,-9)]
def sides(idx,L,title,tool=False):
 pts=gripbolts if tool else [(x+L,y) for x,y in bolt]
 names=[]
 for f in (True,False):
  z=23 if f else -32.5
  w=profile(L,z,5,tool)
  w=w.edges('>Z' if f else '<Z').fillet(1.45)
  if f:w=drive(w)
  else:
   if not tool:w=w.union(rect(L-59,L-41,-14,14,-28,-26.5,3))
   else:
    for x,y in pts:w=w.union(cyl(5.45,-28,-26.5,x,y))
   w=holes(w,[(0,0)],6.25)
  if not tool:
   w=w.cut(slot((L-55)*.51,0,L-80,10,z-1,z+7))
  w=holes(w,pts,3.5)
  names.append(part('%02d_%s_%s'%(idx+(not f),title,'tahrik' if f else 'destek'),w,snow,True,0))
 return names
upper=sides(6,L1,"Pazu")
lower=sides(8,L2,"Onkol")
wr=sides(10,0,"Bilek",True)
# Paralel mekanizma • 30 mm kranklar, 12 x 19 mm paralelkenar
X=77
plate=rect(25,93,-16,22,-7.5,-3.5,5)
plate=plate.union(rect(56,96,-24,24,-7.5,-3.5,5))
for d in [1,-1]:
 plate=plate.union(slot(83,24.5*d,36.47,14,-7.5,-3.5,math.degrees(math.atan2(d*19,12))))
plate=plate.cut(rect(59.3,83.65,8.25,21.75,-8,-3,1))
for x in (57.45,85.55):plate=plate.cut(slot(x,15,2.9,2.3,-8,-3))
for x in [35,49]:plate=plate.cut(slot(x,6,8,3.25,-8,-3,90))
plate=holes(plate,gripbolts,3.5)
pivots=[(77,-15),(89,34),(89,-34)]
for x,y in pivots:plate=plate.union(cyl(5.4,-4,9.5,x,y))
plate=holes(plate,pivots,3.4)
jaw=part("12_Paralel_govde",plate)
s1=part("13_Kisa_19",ring(5.35,1.75,-26.5,-7.5),ink)
s2=part("14_Uzun_26_5",ring(5.35,1.75,-3.5,23),ink)
# Modül 1.25 • 24 diş • 20 derece • diş başına 0,17 mm inceltme
def gear(upper):
 rb=15*cos(radians(20)); pitch=2*pi/24
 def flank(r):
  q=math.acos(rb/r)
  return pitch/4+(math.tan(radians(20))-radians(20))-(math.tan(q)-q)-.17/30
 xy=[]
 def pt(r,t):xy.append((r*cos(t),r*sin(t)))
 for k in range(24):
  t=k*pitch+(0 if upper else pitch/2)
  # Teeth around the contact arc
  angle=math.degrees(t)
  if not ((205<=angle<=335) if upper else (20<=angle<=160)):
   for q in [-.5,-.25,0,.25]:pt(13.3,t+pitch*q)
   continue
  pt(13.3,t-pitch*.5);pt(13.3,t-flank(rb)-.006)
  for r in np.linspace(rb,16.18,6):pt(r,t-flank(r))
  pt(16.18,t)
  for r in np.linspace(16.18,rb,6):pt(r,t+flank(r))
  pt(13.3,t+flank(rb)+.006)
 w=C('XY',origin=(0,0,9.5)).polyline(xy).close().extrude(5)
 w=w.union(slot(16,0,38,10,9.5,14.5))
 w=holes(w,[(0,0)],5.8 if upper else 4.25)
 if upper:w=w.cut(slot(10.65,0,10.8,1.95,9,15))
 return holes(w,[(30,0)],4.25)
gearA=part('15_Disli_surucu',gear(True))
gearB=part('18_Disli_takipci',gear(False))
link=part('19_Paralel_kol',holes(slot(15,0,40,10,9.5,14.5),[(0,0),(30,0)],4.25))
w=slot(6,9.5,33.48,11,14.5,20.5,math.degrees(math.atan2(19,12)))
w=w.union(rect(-4,37,-7,5,14.5,20.5,3))
w=w.union(slot(18,10,32.64,11,14.5,20.5,-56.31))
w=w.union(rect(12,27,-4,10,14.5,20.5,3))
w=w.edges('>Z').fillet(.7)
for xx in (24,27,30,33):w=w.cut(cyl(.68,14,21,xx,-7))
w=holes(w,[(0,0),(12,19)],3.4)
jaw1=part('20_Parmak_A',w,ink)
jaw2=part('21_Parmak_B',w.mirror('XZ'),ink)
# Yarı açık kablo kanalı, sırtı 0.5 mm çift taraflı bant ile yan yüzeye oturur
w=rect(-40,14,-27,-18,-20,1,1).cut(rect(-42,15,-25.5,-19.5,-18.5,-.5))
w=w.cut(rect(-41,15,-29,-24,-12,-7))
for x in [-33,9]:w=w.cut(rect(x-1.8,x+1.8,-29,-24,-23,4))
raceway=part('22_Kablo_kanali',w,snow,True,-90)

def cover(L,name):
 a=L-55
 z=6.9
 w=(C('XY').moveTo(0,16).lineTo(a+7.5,16)
  .threePointArc((a+13.51,13.51),(a+16,7.5)).lineTo(a+16,-7.5)
  .threePointArc((a+13.51,-13.51),(a+7.5,-16)).lineTo(0,-16)
  .threePointArc((-16,0),(0,16)).close().extrude(z)).edges('>Z').fillet(3.9)
 w=w.cut(cyl(11.45,-1,5.35))
 w=w.cut(rect(a-4.25,a+14.25,-13,13,-1,5.35,4.05))
 w=w.cut(rect(12.9,a-6,-6.3,6.3,-1,5.35,3))
 return part(name,w,snow,True,180)
caps=[cover(L1,'16_Pazu_kapak'),cover(L2,'17_Onkol_kapak')]
if 'arm' in sys.argv:quit()

def bought(n,w,c=metal):return part('H'+n,w,c,False)
# Mili ve kulaklarıyla sadeleştirilmiş fiziksel zarflar
w=rect(-30.65,10.05,-10,10,-19.8,16.9,1.1).edges('<Z').fillet(.9)
w=w.union(rect(-37.3,16.7,-10,10,7,9.6,1))
w=holes(w,ears,3.5)
w=w.union(cyl(9.8,16.8,18.5)).union(cyl(3,18.4,22.6))
w=w.cut(cyl(1.4,14,24))
mg=bought("01_MG996R",w,black)
w=cyl(10,20.5,23).union(cyl(4.5,18.5,21))
w=holes(w,[(0,7),(0,-7),(7,0),(-7,0)],3)
w=w.cut(cyl(3.05,18,22.62)).cut(cyl(1.65,22,24))
disc=bought("02_Disk_25T",w,orange)
w=rect(41,64,-6.1+10,6.1+10,-13,13.6,.7).union(rect(36.35,68.65,4,16,4,6.1,.8))
w=holes(w,[(38.45,10),(66.55,10)],2.2)
w=w.union(cyl(5.9,13,14.5,58,10)).union(cyl(2.35,14,16.6,58,10))
w=w.cut(cyl(.95,11,18,58,10))
sg=bought("03_SG90",w,"28507D")
w=rect(-2,16,-2,2,15.5,17,1.6).union(cyl(3.7,14.5,17))
w=w.cut(cyl(2.4,14,16.7)).cut(cyl(1.1,15,18))
w=holes(w,[(i,0) for i in [6,8,10,12,14]],1.6)
micro=bought("04_Mini_servokol",w,orange)
bush=bought('05_Burc_4_6_6',ring(3,2,-32.5,-26.5),'D49A4E')
ptfe=bought('06_PTFE_1_5',ring(48,43,54.5,56),'B3C6CC')
def screw(l,d):
 r=d*.91
 w=cyl(d/2-.04,-l,.2).union(cyl(r,0,d*.63).edges('>Z').fillet(.65))
 return w.cut(C('XY',origin=(0,0,d*.3)).polygon(6,d*.83).extrude(4))
def nut(d,od,h):
 return C("XY").polygon(6,od/cos(pi/6)).extrude(h).cut(cyl(d/2,-1,h+1))
bolt65=bought("07_M3x65",screw(65,3),gray)
nut3=bought("08_M3_Somun",nut(3,5.5,2.4),metal)
bolt8=bought("09_M3x8",screw(8,3),gray)
bolt12=bought("10_M3x12",screw(12,3),gray)
bolt4=bought("11_M4x10",screw(10,4),gray)
washer=bought("12_M4_Pul",ring(4.5,2.1,-33.3,-32.5))
if 'hardware' in sys.argv:quit()
def transform(x=0,y=0,z=0,az=0,ax=0,ay=0):
 a,b,c=map(radians,[az,ax,ay])
 m=np.eye(4)
 m[:3,:3]=np.array([[cos(a),-sin(a),0],[sin(a),cos(a),0],[0,0,1]]) @ np.array([[1,0,0],[0,cos(b),-sin(b)],[0,sin(b),cos(b)]]) @ np.array([[cos(c),0,sin(c)],[0,1,0],[-sin(c),0,cos(c)]])
 m[:3,3]=[x,y,z];return m
T=transform
def cqLoc(m):
 from OCP.gp import gp_Trsf
 t=gp_Trsf();t.SetValues(*m[:3,:].ravel());return cq.Location(t)
groups=['K00_Taban','K01_Kule','K02_Pazu','K03_Onkol','K04_Tutucu','K05_Surucu','K06_Takipci','K07_KolA','K08_KolB','K09_CeneA','K10_CeneB']
def positions(a=54,b=89,c=68,f=10,baseangle=0):
 y=T(ay=baseangle)
 u=y@T(0,123,0,a)
 v=u@T(L1,0,0,b)
 w=v@T(L2,0,0,c)
 p=w@T(77,15,0,f);q=w@T(77,-15,0,-f)
 return [T(),y,u,v,w,p,q,w@T(89,34,0,f),w@T(89,-34,0,-f),p@T(30)@T(az=-f),q@T(30)@T(az=f)]
layout=[[] for g in groups]
def add(g,n,m=None):layout[g].append((n,T() if m is None else m))
def longbolts(g,ref,pts,z0=28,z1=-32.5):
 for x,y in pts:
  add(g,bolt65,ref@T(x,y,z0))
  add(g,nut3,ref@T(x,y,z1,ax=180))
def driveparts(g,m):
 add(g,disc,m)
 for x,y in [(7,0),(-7,0),(0,7),(0,-7)]:add(g,bolt8,m@T(x,y,28))
def motor(g,m):
 add(g,mg,m)
 for x,y in ears:
  add(g,bolt12,m@T(x,y,9.6))
  add(g,nut3,m@T(x,y,2,ax=180))
def cage(g,m):
 for n in [front,back]:add(g,n,m)
 motor(g,m)
 for x,y in corners:add(g,bolt8,m@T(x,y,7))
 add(g,bush,m);add(g,washer,m);add(g,bolt4,m@T(0,0,-33.3,ax=180))
flat=T(ax=-90)
for p in [base,race,ptfe]:add(0,p,flat)
motor(0,flat@T(0,0,33))
add(1,deck,flat)
driveparts(1,flat@T(0,0,33))
upr=T(0,123,0,90)
cage(1,upr)
longbolts(1,upr,bolt,28.2,-32.7)
for i,ls,L in [(2,upper,L1),(3,lower,L2),(4,wr,None)]:
 driveparts(i,T())
 for n in ls:add(i,n)
 if L:
  m=T(L,0,0);cage(i,m);longbolts(i,m,bolt)
add(4,jaw);add(4,sg,T(19,5,-7.5))
for k,ref in [(1,upr),(2,T(L1)),(3,T(L2-18))]:add(k,raceway,ref)
for x,y in gripbolts:
 for n in [s1,s2]:add(4,n,T(x,y))
longbolts(4,T(),gripbolts)
add(5,gearA);add(5,micro,T(z=-7.5));add(6,gearB)
for k in (7,8):add(k,link)
add(9,jaw1);add(10,jaw2)
bolt25=bought('13_M3x25',screw(25,3),gray)
bolt16=bought('14_M3x16',screw(16,3),gray)
tube=bought('15_Yatak_3_4_5',ring(2,1.5,9.5,14.5),'C79751')
for x,y in pivots:
 add(4,tube,T(x,y));add(4,bolt25,T(x,y,14.5));add(4,nut3,T(x,y,-7.5,ax=180))
for i,j in [(9,1),(10,-1)]:
 for x,y in [(0,0),(12,19*j)]:
  add(i,tube,T(x,y));add(i,bolt16,T(x,y,20.5));add(i,nut3,T(x,y,9.5,ax=180))
for i,n in enumerate(caps):
 add(i+2,n,T(z=28.5))
 add(i+2,n,T(z=-33,ax=180))
def swmat(m):
 return ' '.join('%.11g'%v for v in list(m[:3,:3].T.flatten())+list(m[:3,3]*.001)+[1,0,0,0])
def save():
 (root/'parts.txt').write_text(''.join('%s %s\n'%(n,d[1]) for n,d in parts.items()))
 out=cq.Assembly(name='MG996R_Robot_Kol')
 lines=[]
 for i,(gr,m) in enumerate(zip(groups,positions())):
  sub=cq.Assembly(name=gr)
  for j,(n,rel) in enumerate(layout[i]):
   s,c,p=parts[n]
   rgb=[int(c[k:k+2],16)/255 for k in (0,2,4)]
   sub.add(s,name=n+'_%02d'%j,loc=cqLoc(rel),color=cq.Color(*rgb))
   lines.append(gr+' '+n+' '+swmat(rel))
  out.add(sub,loc=cqLoc(m))
  lines.append('Robot_Kol '+gr+' '+swmat(m))
 (root/'sw.txt').write_text('\n'.join(lines)+'\n')
 (root/'motion.txt').write_text('\n'.join(swmat(m) for m in positions(60,78,64,3,15)))
 out.export(str(root/'Robot_Kol.step'))
 print('Components:',[len(ls) for ls in layout],flush=True)
if 'check' not in sys.argv and 'preview' not in sys.argv:save()

def solids(joints,all=True):
 for g,m in enumerate(joints):
  for k,(n,r) in enumerate(layout[g]):
   s,c,p=parts[n]
   if not all and not(p or n in [sg,mg,disc]): continue
   a=s.moved(cqLoc(m@r))
   b=a.BoundingBox()
   yield g,n,k,a,np.array([b.xmin,b.ymin,b.zmin,b.xmax,b.ymax,b.zmax])
def collide(joints,inner=False):
 bodies=list(solids(joints))
 tests,err=0,0
 for (g,n,i,a,b),(h,q,j,d,e) in itertools.combinations(bodies,2):
  if g==h and not inner:continue
  if np.any(b[:3]>=e[3:]-.0005) or np.any(e[:3]>=b[3:]-.0005):continue
  tests+=1
  v=a.intersect(d).Volume()
  if v>1.e-3:
   print('CLASH',g,n,i,'vs',h,q,j,round(v,4),flush=True);err+=1
 print(tests,'pairs,',err,'collisions',flush=True)
 return err
if 'check' in sys.argv:
 collide(positions(),True)
 for i in range(11):
  mass=0
  for n,rel in layout[i]:
   s,c,p=parts[n]
   mass+= s.Volume()*.00071 if p else {mg:55,sg:9,disc:2,ptfe:4.5,micro:.25}.get(n,s.Volume()*.00785)
  print(groups[i],mass)

if 'sweep' in sys.argv:
 for ang in [-15,0,24]:
  print('Ang',ang);collide(positions(f=ang))
