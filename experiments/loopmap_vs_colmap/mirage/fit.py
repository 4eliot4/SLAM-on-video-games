from pathlib import Path
import numpy as np
rng=np.random.default_rng(19)
def sim(x,y):
 a=x.mean(-2,keepdims=True);b=y.mean(-2,keepdims=True)
 X=x-a;Y=y-b
 u,s,v=np.linalg.svd(X.swapaxes(-1,-2)@Y)
 h=np.ones_like(s);h[...,2]=np.sign(np.linalg.det(u@v))
 R=(u*h[...,None,:])@v
 M=R*(((s*h).sum(-1)/(X**2).sum((-2,-1)).clip(1e-12))[...,None,None])
 T=np.zeros(M.shape[:-2]+(4,4));T[...,:3,:3]=M;T[...,3,:3]=(b-a@M)[...,0,:];T[...,3,3]=1
 return T
def tr(x,T):return x@T[:3,:3]+T[3,:3]
def edge(a):
 x=a[:,:3];y=a[:,3:6]
 pairs,counts=np.unique(a[:,6:],axis=0,return_counts=True)
 fav=pairs[counts.argsort()[-15:]]
 batches=[rng.integers(len(x),size=(2500,3))]
 for f in fav:
  ind=np.where((a[:,6:]==f).all(1))[0]
  if len(ind)>=6:batches.append(rng.choice(ind,(200,3)))
 ids=np.vstack(batches)
 ts=sim(x[ids],y[ids])
 valid=(np.linalg.det(ts[:,:3,:3])>.015)&(np.linalg.det(ts[:,:3,:3])<70)
 ts=ts[valid]
 if not len(ts):return None
 k=rng.choice(len(x),min(700,len(x)),replace=False)
 best=-1
 for t in np.array_split(ts,1+len(ts)//256):
  d=(((x[k]@t[:,:3,:3]+t[:,None,3,:3])-y[k])**2).sum(-1)
  scores=np.maximum(0,1-d/.035**2).sum(1)
  if scores.max()>best:best=scores.max();T=t[scores.argmax()]
 for tol in [.06,.04,.03,.025,.025]:
  keep=np.linalg.norm(tr(x,T)-y,axis=1)<tol
  if sum(keep)<6:return None
  T=sim(x[keep],y[keep])
 return T,a[keep]
if __name__=='__main__':
 Path('edges').mkdir(exist_ok=True)
 for f in sorted(Path('matches').glob('*.npy')):
  a=np.load(f)
  r=edge(a)
  if r is None:continue
  T,q=r
  n=len(np.unique((q[:,3:6]/.05).round(),axis=0))
  frames=len(np.unique(q[:,6:],axis=0))
  print(f.stem,len(q),n,frames,flush=True)
  np.savez('edges/'+f.stem+'.npz',T=T,q=q)

