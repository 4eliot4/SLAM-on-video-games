from fit import sim,tr
import numpy as np,time
from pathlib import Path
for path in Path("../long").glob("*.npz"):
 if path.stem not in ("T_logga","T_urugvay") and not Path(path.name).exists():Path(path.name).symlink_to(path)
for player in ["T_urugvay","T_logga"]:
 if Path(player+'.npz').exists():continue
 chunks=[]
 for j in range(3):
  file=Path('../pieces')/(player+str(j)+'.npz')
  for attempt in range(500):
   try:
    with np.load(file) as data:d=dict(data)
    break
   except Exception:time.sleep(2)
  else:raise ValueError(file)
  if j:
   last=chunks[-1]
   ids,a,b=np.intersect1d(last['idx'],d['idx'],return_indices=True)
   X=d['feat'][b];Y=last['feat'][a]
   ok=(X[:,:,3:].sum(2)>0)&(X[:,:,3:]==Y[:,:,3:]).all(2)
   x=X[:,:,:3][ok].astype(float);y=Y[:,:,:3][ok].astype(float)
   assert len(x)>500
   T=sim(d['centres'][b].astype(float),last['centres'][a].astype(float))
   for _ in range(6):
    err=np.linalg.norm(tr(x,T)-y,axis=1)
    keep=err<np.quantile(err,.75)
    T=sim(x[keep],y[keep])
   print(player,j,len(ids),len(x),np.median(err),flush=True)
   for key in ['centres','pts']:d[key]=tr(d[key],T).astype('f')
   d['feat'][:,:,:3]=tr(d['feat'][:,:,:3],T)
  chunks.append(d)
 output={}
 for key in d:
  if key in ['pts','rgb']:output[key]=np.concatenate([q[key] for q in chunks])
  else:output[key]=np.concatenate([q[key][(q['idx']>=l)&(q['idx']<r)] for q,l,r in zip(chunks,[0,130,240],[130,240,368])])
 assert (np.diff(output['idx'])>0).all()
 np.savez(player+'.npz',**output)
 print(player,len(output['idx']),flush=True)

