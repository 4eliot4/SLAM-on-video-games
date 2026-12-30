"""Score finished jobs, using raw replay tick timestamps and metric positions."""
import csv,json,traceback
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
B=Path('bench')
methods=['colmap','vggt','hybrid','loopmap']
rows=[];events=[];jobs=[]
def save(name,data):
    if not data:return
    dest=B/name
    with dest.with_suffix('.tmp').open('w') as f:
        w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
    dest.with_suffix('.tmp').replace(dest)
def rmse(x):
    return np.sqrt(np.mean(np.sum(x*x,axis=1))) if len(x) else np.nan
def score(j,label,idx):
    p=B/f'{label}_{j:02d}'
    meta={m:json.loads((p/(m+'.json')).read_text()) for m in methods if (p/(m+'.json')).exists()}
    if not meta:return
    for m,d in meta.items():
        d.setdefault('mode','sequential')
        d['cloud']='saved' if (p/m/'cloud.ply').exists() else 'absent'
        if m=='vggt' and 'No depth survived' in (p/'vggt.log').read_text(errors='replace'):
            d['cloud']='empty_filter'
            if (p/m/'trajectory.tum').exists():
                arr=np.loadtxt(p/m/'trajectory.tum',ndmin=2)
                if len(arr)==len(idx) and np.isfinite(arr).all() and np.allclose(arr[:,0],(np.array(idx)+4)/60):
                    d['status']='ok'
    for m,d in meta.items():jobs.append(dict(window=p.name,method=m,**d))
    t=(np.array(idx)+4)/60
    gt=B/'gt'/('m01_r03_'+label)
    g=np.loadtxt(str(gt)+'_gt.tum')
    assert g[0,0]<=t.min() and g[-1,0]>=t.max() and np.all(np.diff(g[:,0])>0)
    k=np.searchsorted(g[:,0],t)
    assert np.max(g[k,0]-g[k-1,0])<.025
    y=np.column_stack([np.interp(t,g[:,0],g[:,i]) for i in [1,2,3]])*.0254
    flags=np.genfromtxt(str(gt)+'_flags.csv',delimiter=',',names=True)
    f=flags[np.where(t-g[k-1,0]<=g[k,0]-t,k-1,k)]
    assert not f['scoped'].any() and f['alive'].all()
    length=np.linalg.norm(np.diff(y,axis=0),axis=1).sum()
    xs={}
    for m,d in meta.items():
        if d['status']!='ok':continue
        a=np.loadtxt(p/m/'trajectory.tum',ndmin=2)
        i=np.rint((a[:,0]-t[0])*4).astype(int)
        assert len(set(i))==len(i) and min(i)>=0 and max(i)<len(t) and max(abs(t[i]-a[:,0]))<1e-5 and np.isfinite(a).all()
        x=np.full_like(y,np.nan);x[i]=a[:,1:4];xs[m]=x
    if not xs:return
    common=np.logical_and.reduce([np.isfinite(x[:,0]) for x in xs.values()])
    plots={}
    for m,x in xs.items():
        valid=np.isfinite(x[:,0])
        for fit,mask in [('available',valid),('common',common)]:
            if fit=='common' and len(xs)!=4:continue
            a,b=x[mask],y[mask]
            if len(a)<3 or min(np.linalg.matrix_rank(z-z.mean(0)) for z in (a,b))<2:continue
            A,D=a-a.mean(0),b-b.mean(0)
            u,s,v=np.linalg.svd(A.T@D)
            sign=np.array([1,1,np.sign(np.linalg.det(u@v))])
            scale=s@sign/(A*A).sum()
            z=scale*(x-a.mean(0))@(u*sign)@v+b.mean(0)
            e=z-y
            r=np.linalg.norm(e[mask],axis=1)
            ate=rmse(e[mask])
            row=dict(window=p.name,player=label,method=m,fit=fit,start=t[0],last=t[-1],n=len(r),total=len(t),coverage_pct=100*valid.mean(),path_m=length,ate_m=ate,ate_pct=100*ate/length if length>1e-6 else np.nan,median_m=np.median(r),p95_m=np.percentile(r,95),max_m=max(r),worst_s=t[mask][np.argmax(r)],**meta[m])
            for h in [4,20]:
                pair=mask[h:]&mask[:-h]
                row[f'disp_{h//4}s_m']=rmse((e[h:]-e[:-h])[pair])
                row[f'pairs_{h//4}s']=sum(pair)
            rows.append(row)
            if fit=='available':
                plots[m]=z
                np.savetxt(p/m/'aligned.csv',np.c_[t,z,y,np.linalg.norm(e,axis=1)],delimiter=',',header='t,x,y,z,ref_x,ref_y,ref_z,error_m')
                for flag in ['clean','flashed','hit','hazard']:
                    subset=mask&(f[flag]==1)
                    events.append(dict(window=p.name,method=m,flag=flag,n=sum(subset),rmse_m=rmse(e[subset])))
    if plots and not (p/f'plot_{len(meta)}.done').exists():
        fig,(ax,er)=plt.subplots(1,2,figsize=(12,5),layout='constrained')
        ax.plot(*y[:,:2].T,'k-',lw=3,label='Replay')
        for m,z in plots.items():
            ax.plot(*z[:,:2].T,'.-',ms=3,label=m)
            er.plot(t,np.linalg.norm(z-y,axis=1),'.-',label=m)
        ax.set(aspect='equal',xlabel='X (m)',ylabel='Y (m)',title='Top view')
        er.set(xlabel='Recording time (s)',ylabel='Position error (m)',title='3D error after per-window alignment',ylim=(0,None))
        for a in [ax,er]:a.grid(alpha=.2);a.legend()
        fig.suptitle(p.name);fig.savefig(p/'comparison.png');plt.close(fig)
        (p/f'plot_{len(meta)}.done').touch()
for args in json.loads((B/'plan.json').read_text()):
    try:score(*args)
    except Exception:traceback.print_exc()
save('metrics.csv',rows);save('conditions.csv',events);save('jobs.csv',jobs)
summary=[]
for fit in ['available','common']:
    groups=[]
    for m in methods:
        data=[r for r in rows if r['method']==m and r['fit']==fit]
        groups.append([r['ate_m'] for r in data])
        if data:
            summary.append(dict(method=m,fit=fit,scored=len(data),**{'median_'+key:np.nanmedian([r[key] for r in data]) for key in ['ate_m','coverage_pct','disp_1s_m','seconds','gpu_mib']}))
    if any(groups):
        fig,ax=plt.subplots(figsize=(7,4),layout='constrained')
        ax.boxplot(groups,showmeans=True);ax.set_xticks(range(1,5),methods)
        ax.set(ylabel='ATE (m)',title=f'Per-window position RMSE • {fit}');fig.savefig(B/(fit+'.png'));plt.close(fig)
save('summary.csv',summary)

