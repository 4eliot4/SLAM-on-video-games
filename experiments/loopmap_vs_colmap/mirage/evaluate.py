from build import *
raw=np.load('visual_raw.npy')
tforms=np.load('visual/transforms.npy')
ts=[];est=[];gt=[]
with open('visual/accuracy.csv','w') as f:
 w=csv.writer(f)
 w.writerow(['player','poses','first_s','last_s','ATE_m','median_m','p95_m','max_m','worst_s','solo_ATE_m','start_error_m','end_error_m'])
 for n,T in zip(names,tforms):
  x,y,t=ref(n)
  z=tr(x,T);gt.extend(y);est.extend(z)
  e=np.linalg.norm(z-y,axis=1)
  w.writerow([n,len(t),t[0],t[-1],rms(z,y),np.median(e),np.percentile(e,95),max(e),t[e.argmax()],rms(tr(x,sim(x,y)),y),e[0],e[-1]])
  print(n,len(t),np.round([rms(z,y),np.median(e),np.percentile(e,95),max(e),t[e.argmax()],e[0],e[-1]],3))
e=np.linalg.norm(np.array(est)-gt,axis=1)
print('Pooled',len(e),np.sqrt(np.mean(e**2)),np.median(e),np.percentile(e,95),max(e),sum(e>1),sum(e>5))

