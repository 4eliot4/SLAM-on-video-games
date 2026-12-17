from build import *
from PIL import Image,ImageDraw,ImageFont
import sys,zlib
def read(fn):
 with open(fn,'rb') as f:
  while f.readline()!=b'end_header\n':pass
  a=np.fromfile(f,dtype=[('p','<f4',3),('c','u1',3)])
  return a['p'],a['c']
mode=sys.argv[1];d=Path(mode)
p,col=read(d/'scene.ply')
for top in [True,False]:
 yaw=.0 if top else -.55
 elev=np.pi/2 if top else .73
 X=np.array([np.cos(yaw),np.sin(yaw),0])
 Z=np.array([np.sin(yaw)*np.cos(elev),-np.cos(yaw)*np.cos(elev),np.sin(elev)])
 A=np.array([X,-np.cross(Z,X),Z]).T
 q=p@A
 low,high=np.percentile(q[:,:2],[.1,99.9],axis=0)
 W=2000;H=1650
 s=min((W-100)/np.ptp([low[0],high[0]]),(H-300)/(high[1]-low[1]))
 offset=np.array([W/2,H/2-10])-s*(low+high)/2
 def uv(x):return np.rint(x[:,:2]*s+offset).astype(int)
 i=q[:,2].argsort()
 u,v=uv(q[i]).T
 bg=np.array([17,24,33]);im=np.full((H,W,3),bg,dtype='u1')
 ok=(u>=1)&(u<W-1)&(v>=1)&(v<H-1)
 u=u[ok];v=v[ok];rgb=col[i[ok]]
 for x,y in [(1,0),(0,1),(1,1),(0,0)]:im[v+y,u+x]=rgb
 im=Image.fromarray(im);draw=ImageDraw.Draw(im)
 def font(k):return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',k)
 draw.text((45,22),'MIRAGE     /     ROUND 4     •     '+('Ten-player visual merge' if mode=='visual' else 'Replay-assisted placement')+'      /      LoopMap',font=font(30),fill='white')
 if top:
  data=list(csv.DictReader(open(d/'paths.csv')))
  for j,n in enumerate(names):
   xy=uv(np.array([[float(r[k]) for k in ['x_m','y_m','z_m']] for r in data if r['player']==n])@A)
   color=tuple(colors[j]);pts=list(map(tuple,xy))
   for a,b in zip(pts,pts[1:]):
    if np.linalg.norm(np.subtract(a,b))<s*9:draw.line([a,b],fill=color,width=5)
   x,y=pts[0];draw.ellipse((x-7,y-7,x+7,y+7),fill=color,outline='white')
   x,y=45+j%5*385, H-95+j//5*40
   draw.rectangle((x,y,x+22,y+22),fill=color);draw.text((x+32,y-4),n,font=font(23),fill='white')
 draw.line([(W-50-s*10,49),(W-50,49)],fill='white',width=4)
 draw.text((W-50-s*10,17),'10 m',font=font(22),fill='white')
 if not top:draw.text((45,H-70),'Reconstructed from ten first-person recordings. Unseen areas remain empty.',font=font(27),fill='white')
 im.save(d/('top.jpg' if top else 'overview.jpg'),quality=94)
 im.resize((900,742)).save(d/('thumb.jpg' if top else 'view.jpg'),quality=87)


