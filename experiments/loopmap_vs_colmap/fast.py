"""Round r03, decoded December AVI indices. Run from /workspace/vamr."""
import csv,fcntl,json,os,shutil,signal,subprocess as sp,sys,time,traceback
from pathlib import Path
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from tempfile import TemporaryDirectory
cache=Path('/tmp/vamrfast')
cache.mkdir(exist_ok=True)
for key in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS']: os.environ[key]='2'
B=Path('bench')
lock=open(B/'lock','w')
fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
(B/'pid').write_text(str(os.getpid()))
methods=['colmap','vggt','hybrid','loopmap']
plan=[]
for line in Path('r03.txt').read_text().splitlines():
    label,_,_,end=line.split()
    indices=np.arange(1140,int(end)+1,15)
    for j,part in enumerate(np.array_split(indices,(len(indices)+79)//80)):
        plan.append((j,label,part.tolist()))
plan.sort(key=lambda r:r[0])
(B/'plan.json').write_text(json.dumps(plan))
def log(*msg):
    print(time.strftime('%FT%TZ',time.gmtime()),*msg,flush=True)
def prep(p,label,idx):
    if (p/'frames.csv').exists(): return
    video=Path('data/m01_r03_'+label+'_clean.avi')
    assert video.is_file(),video
    dest=p/'images'
    dest.mkdir(exist_ok=True)
    filt=f"select='between(n,{idx[0]},{idx[-1]})*not(mod(n-{idx[0]},15))',scale=960:540:flags=area"
    if (cache/label/'ready').exists():
        for k,i in enumerate(idx): os.link(cache/label/('%06d.png'%((i-1140)//15)),dest/('%06d.png'%k))
    else: sp.run(['ffmpeg','-y','-nostdin','-v','error','-xerror','-i',str(video),'-vf',filt,'-fps_mode','passthrough','-start_number','0',str(dest/'%06d.png')],check=True,timeout=300)
    assert len(list(dest.glob('*.png')))==len(idx)
    (p/'settings.json').write_text(json.dumps(dict(hfov=106.260204708312,video=str(video),fps=4,width=960)))
    with (p/'frames.tmp').open('w') as f:
        w=csv.writer(f);w.writerow(['image','source_frame','video_seconds'])
        for k,i in enumerate(idx):w.writerow([f'{k:06d}.png',i,(i+4)/60])
    (p/'frames.tmp').replace(p/'frames.csv')
def run(p,m):
    out=B/p.name
    marker=out/(m+'.json')
    if marker.exists(): return
    if (p/m).exists(): (p/m).rename(p/f'interrupted-{m}-{time.time_ns()}')
    if m=='colmap' and (p/'building.db').exists():
        for f in p.glob('building.db*'): f.rename(p/('interrupted-'+str(time.time_ns())+f.name))
    log('START',p,m)
    t=time.monotonic();peak=0
    with (out/(m+'.log')).open('w') as f:
        proc=sp.Popen([sys.executable,'-u','run_fast.py',str(p),m],stdout=f,stderr=sp.STDOUT,start_new_session=True)
        while proc.poll() is None:
            try: peak=max(peak,int(sp.check_output(['nvidia-smi','--query-gpu=memory.used','--format=csv,noheader,nounits'],timeout=4).splitlines()[0]))
            except Exception: pass
            if time.monotonic()-t>1200:
                os.killpg(proc.pid,signal.SIGKILL);proc.wait();break
            time.sleep(1)
    ok=proc.returncode==0 and (p/m/'trajectory.tum').is_file() and (p/m/'trajectory.tum').stat().st_size>0
    info=dict(status='ok' if ok else 'failed',exit=proc.returncode,seconds=round(time.monotonic()-t,2),gpu_mib=peak,components=len(list((p/m/'components').glob('*'))) if m=='colmap' else '',ba_limit='NO_CONVERGENCE' in (out/(m+'.log')).read_text(errors='replace'))
    info['mode']='overlap'
    if (p/m).exists():
        if (out/m).exists(): (out/m).rename(out/f'interrupted-{m}-{time.time_ns()}')
        shutil.copytree(p/m,out/m)
    marker.write_text(json.dumps(info))
    log(info['status'],p,m,info['seconds'])
def report():
    if Path('report.py').exists():sp.run([sys.executable,'report.py'])
for path in ['weights/vggt.pt','weights/loopmap/model.safetensors']:
    target=cache/Path(path).name
    if not target.exists() or target.stat().st_size!=Path(path).stat().st_size:
        shutil.copyfile(path,target)
log('FAST mode: cached inputs, concurrent mapping and inference')
for j,label,idx in plan:
    out=B/f'{label}_{j:02d}';out.mkdir(exist_ok=True)
    if (out/'done').exists():continue
    if (B/'pause').exists() or shutil.disk_usage(B).free<3e9:sys.exit('PAUSED: check bench/pause or free space')
    try:
        with TemporaryDirectory(dir=cache) as tmp:
            p=Path(tmp)/out.name;p.mkdir()
            log('PREP',out,len(idx));prep(p,label,idx)
            for file in ['frames.csv','settings.json']:shutil.copyfile(p/file,out/file)
            if j==0: shutil.copytree(p/'images',out/'images',dirs_exist_ok=True)
            if (out/'vggt/cameras.npz').exists() and (out/'vggt.json').exists():
                shutil.copytree(out/'vggt',p/'vggt')
            with ThreadPoolExecutor(1) as pool:
                mapping=pool.submit(run,p,'colmap')
                run(p,'vggt')
                run(p,'loopmap')
                mapping.result()
            run(p,'hybrid')
            if j==0 and (p/'features.db').exists():shutil.copyfile(p/'features.db',out/'features.db')
            (out/'done').touch()
            report()
    except Exception:traceback.print_exc()
report()
log('FINISHED: inspect failures')

