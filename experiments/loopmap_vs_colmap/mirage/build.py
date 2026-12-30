from fit import sim,tr
import numpy as np, csv
from pathlib import Path
from scipy.spatial import cKDTree
import sys
names=sorted(p.stem for p in Path('.').glob('*.npz'))
colors=np.array([[23,114,255],[0,220,255],[121,80,255],[0,157,150],[152,233,255],[249,53,68],[255,140,23],[255,55,170],[241,224,32],[165,235,33]],'u1')
def ref(n):
 a=np.load(n+'.npz')
 x=a['centres'].astype(float)
 t=1144/60+a['idx']/4
 g=np.loadtxt('../../bench/gt/m01_r03_'+n+'_gt.tum')
 y=np.stack([np.interp(t,g[:,0],g[:,i]) for i in (1,2,3)],1)*.0254
 return x,y,t
def rms(x,y):return np.sqrt(((x-y)**2).sum(1).mean())
def ply(fn,x,c):
 with open(fn+'.ply','wb') as f:
  f.write(('ply\nformat binary_little_endian 1.0\ncomment CS2 Mirage - '+fn+' - metres Z up\nelement vertex '+str(len(x))+'\nproperty float x\nproperty float y\nproperty float z\nproperty uchar red\nproperty uchar green\nproperty uchar blue\nend_header\n').encode())
  p=np.empty(len(x),dtype=[('p','<f4',3),('c','u1',3)])
  p['p']=x;p['c']=c;assert np.isfinite(x).all();p.tofile(f)
def voxel(x,c,s):
 q=np.floor(x/s).astype(np.int64)
 key=q[:,0]*10**8+q[:,1]*10**4+q[:,2]
 _,k=np.unique(key,return_index=True)
 return x[k],c[k]
def build(mode,T):
 out=Path(mode);out.mkdir(exist_ok=True)
 pts=[];rgb=[];paths=[];cols=[]
 rng=np.random.default_rng(10)
 with (out/'paths.csv').open('w') as f:
  w=csv.writer(f);w.writerow(['player','time_s','x_m','y_m','z_m','r','g','b'])
  for i,n in enumerate(names):
   a=np.load(n+'.npz');x,y,t=ref(n)
   z=tr(x,T[i]);p=tr(a['pts'],T[i]);c=a['rgb']
   mask=(p[:,2]>-12)&(p[:,2]<10)&(cKDTree(z).query(p,distance_upper_bound=22)[0]<22)
   pts.append(p[mask]);rgb.append(c[mask])
   print(n,len(x),round(rms(z,y),3),sum(mask),flush=True)
   for ti,v in zip(t,z):w.writerow([n,ti,*v,*colors[i]])
   for u,v in zip(z,z[1:]):
    if np.linalg.norm(u-v)>9:continue
    l=max(10,int(np.linalg.norm(u-v)*45))
    path=np.linspace(u,v,l)
    paths.append(path);cols.append(np.tile(colors[i],(l,1)))
 path=np.vstack(paths);cc=np.vstack(cols)
 delta=rng.normal(size=(len(path),8,3));delta*=.093/np.linalg.norm(delta,axis=2,keepdims=True)
 route=(path[:,None]+delta).reshape(-1,3);col=cc.repeat(8,axis=0)
 ply(str(out/'routes'),route,col)
 p=np.vstack(pts);c=np.vstack(rgb)
 p,c=voxel(p,c,.055)
 good=cKDTree(p).query(p,k=5,distance_upper_bound=.19,workers=4)[0][:,-1]<.19
 p=p[good];c=c[good]
 print('points',len(p))
 ply(str(out/'scene'),p,c)
 ply(str(out/'scene_routes'),np.vstack([p,route]),np.vstack([c,col]))
 np.save(out/'transforms.npy',T)
if __name__=='__main__':
 assert len(names)==10
 build('replay_assisted',[sim(*ref(n)[:2]) for n in names])

