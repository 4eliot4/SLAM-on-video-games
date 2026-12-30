from build import *
def load(folder):
 rows=list(csv.DictReader(open(folder+'/visual/paths.csv')))
 return {(r['player'],round(float(r['time_s']),6)):np.array([float(r[k]) for k in ['x_m','y_m','z_m']]) for r in rows}
old=load('../long');new=load('.')
keys=sorted(old.keys()&new.keys())
gts={n:np.loadtxt('../../bench/gt/m01_r03_'+n+'_gt.tum') for n in names}
truth=np.array([[np.interp(t,gts[n][:,0],gts[n][:,i])*.0254 for i in (1,2,3)] for n,t in keys])
with open('visual/comparison.csv','w') as f:
 w=csv.writer(f);w.writerow(['run','player','frames','rmse_m','median_m','p95_m','max_m'])
 for label,data in [('original',old),('refined',new)]:
  X=np.array([data[k] for k in keys]);Z=tr(X,sim(X,truth))
  for n in ['ALL']+names:
   idx=[i for i,k in enumerate(keys) if n=='ALL' or k[0]==n]
   e=np.linalg.norm(Z[idx]-truth[idx],axis=1)
   row=[label,n,len(idx),np.sqrt((e**2).mean()),np.median(e),np.percentile(e,95),max(e)]
   w.writerow(row)
   if n in ['ALL','T_logga','T_urugvay']:print(*row)

