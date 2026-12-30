import torch,numpy as np
from pathlib import Path
from itertools import combinations
names=sorted(p.stem for p in Path('.').glob('*.npz'))
assert len(names)==10
import time
fs={};ds={}
Path('matches').mkdir(exist_ok=True)
pending=set(combinations(range(10),2))
for step in range(900):
 for i,n in enumerate(names):
  if i in fs or not Path(n+'.npz').exists():continue
  try:f=np.load(n+'.npz')['feat']
  except Exception:continue
  fs[i]=f[np.unique(np.r_[0:len(f):2,0:10])]
  ds[i]=torch.tensor(fs[i][:,:,3:],device='cuda',dtype=torch.float16)
 if not pending:break
 pairs=[(i,j) for i,j in pending if i in fs and j in fs]
 if not pairs:time.sleep(2);continue
 i,j=pairs[0];pending.remove((i,j))
 out=Path(f'matches/{i}_{j}.npy')
 if out.exists():continue
 hits=[]
 for a,d in enumerate(ds[i]):
  s=d@ds[j].transpose(1,2)
  val,k=s.topk(2,dim=2)
  h=k[:,:,0]
  mask=(1-val[:,:,0] < .76**2*(1-val[:,:,1]))&(val[:,:,0]>.80)&(s.argmax(1).gather(1,h)==torch.arange(700,device='cuda'))
  b,r=torch.where(mask)
  b,r,t=[q.cpu().numpy() for q in (b,r,h[b,r])]
  hits.append(np.c_[fs[i][a,r,:3],fs[j][b,t,:3],np.full(len(b),a),b])
 x=np.vstack(hits)
 np.save(out,x)
 print(i,j,len(x),flush=True)

