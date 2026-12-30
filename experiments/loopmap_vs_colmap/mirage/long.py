from pathlib import Path
import numpy as np,cv2
cv2.setNumThreads(2)
sift=cv2.SIFT_create(nfeatures=700,contrastThreshold=.025)
from loopmap.inference import LoopMapper,load_images
import torch
base=Path('/tmp/vamrfast')
mapper=LoopMapper.from_checkpoint(base/'model.safetensors',device='cuda')
def infer(paths):
 images=load_images(paths,long_side=512,resize_policy='strict')
 return dict(mapper.loop(images).primary.to_numpy(),images=images.numpy())
for name in ['T_berty','CT_esco','T_devil110','CT_allganja','CT_escq','T_logga','CT_uvuvwevwe','T_urugvay','CT_vovchik','T_f0rz1k']:
 if Path(name+'.npz').exists():continue
 paths=sorted((base/name).glob('*.png'))
 assert len(paths)>40
 idx=np.unique(np.r_[np.arange(0,len(paths),4),np.arange(0,min(48,len(paths)),2),len(paths)-1]).astype(int)
 print('start',name,len(idx),flush=True)
 a=infer([paths[k] for k in idx])
 torch.cuda.empty_cache()
 im=(a['images'].transpose(0,2,3,1)*255).round().astype('u1')
 P=a['points'];D=a['depth'];K=a['intrinsics'];C=a['camera_to_world']

 feats=[];xyz=[];rgb=[]
 for i in range(len(C)):
  if True:
   k,d=sift.detectAndCompute(cv2.cvtColor(im[i],cv2.COLOR_RGB2GRAY),None)
   f=np.zeros((700,131),np.float32)
   if k:
    uv=np.rint([q.pt for q in k[:700]]).astype(int)
    f[:len(uv),:3]=P[i,uv[:,1].clip(0,287),uv[:,0].clip(0,511)]
    f[:len(uv),3:]=np.sqrt(d[:700]/(d[:700].sum(1,keepdims=True)+1e-9))
   feats.append(f)
  x=P[i,1::3,1::3].reshape(-1,3)
  dep=D[i,1::3,1::3].ravel()
  votes=np.zeros(len(x))
  for j in [i-3,i-1,i+1,i+3]:
   if not 0<=j<len(C):continue
   h=(x-C[j,:3,3])@C[j,:3,:3]@K[j].T
   z=h[:,2];u,v=np.rint(h[:,:2]/(z[:,None]+1e-9)).astype(int).T
   votes+=(u>=0)&(u<512)&(v>=0)&(v<288)&(z>0)&(abs(D[j,v.clip(0,287),u.clip(0,511)]-z)<.028*z)
  keep=(votes>=2)&(dep>0)
  xyz.append(x[keep]);rgb.append(im[i,1::3,1::3].reshape(-1,3)[keep])
 np.savez(name+'.npz',idx=idx,pts=np.vstack(xyz),rgb=np.vstack(rgb),feat=feats,centres=C[:,:3,3])
 print(name,len(C),sum(map(len,xyz)),flush=True)

