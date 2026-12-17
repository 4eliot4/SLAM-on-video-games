from build import *
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
def pack(t):
 s=np.cbrt(np.linalg.det(t[:3,:3]))
 return np.r_[np.log(s),Rotation.from_matrix(t[:3,:3]/s).as_rotvec(),t[3,:3]]
def unpack(x):
 t=np.eye(4);t[:3,:3]=np.exp(x[0])*Rotation.from_rotvec(x[1:4]).as_matrix();t[3,:3]=x[4:]
 return t
def merge():
 E=[]
 for f in sorted(Path('edges').glob('*.npz')):
  i,j=map(int,f.stem.split('_'));a=np.load(f);q=a['q']
  _,k=np.unique((q[:,3:6]/.05).round(),axis=0,return_index=True)
  if len(k)<25 or len(np.unique(q[:,6:],axis=0))<5:continue
  E.append((len(k),i,j,a['T'],q[k,:6]))
 E.sort(reverse=True,key=lambda e:e[0])
 T={0:np.eye(4)}
 while len(T)<len(names):
  for w,i,j,m,q in E:
   if (i in T)==(j in T):continue
   if i in T:T[j]=np.linalg.inv(m)@T[i]
   else:T[i]=m@T[j]
   print('join',i,j,w)
   break
  else:raise ValueError(f'disconnected: {T.keys()}')
 def mats(z):return [np.eye(4)]+[unpack(v) for v in z.reshape(-1,7)]
 def residual(z):
  t=mats(z)
  return np.concatenate([(tr(q[:,:3],t[i])-tr(q[:,3:6],t[j])).ravel() for _,i,j,_,q in E])
 z=np.concatenate([pack(T[i]) for i in range(1,len(names))])
 fit=least_squares(residual,z,loss='soft_l1',f_scale=.025,max_nfev=50)
 fit=least_squares(residual,fit.x,loss="cauchy",f_scale=.025,max_nfev=50)
 t=mats(fit.x)
 for w,i,j,_,q in E:
  e=np.linalg.norm(tr(q[:,:3],t[i])-tr(q[:,3:6],t[j]),axis=1)
  print('edge',i,j,w,round(np.median(e),4))
 return t
if __name__=='__main__':
 assert len(names)==10
 t=merge()
 np.save('visual_raw.npy',t)
 # Only now touch replay for a single coordinate conversion and evaluation.
 x=np.vstack([tr(ref(n)[0],m) for n,m in zip(names,t)])
 y=np.vstack([ref(n)[1] for n in names])
 common=sim(x,y)
 print('one shared fit RMSE',rms(tr(x,common),y))
 build('visual',[m@common for m in t])


