from pathlib import Path
import argparse, csv, json, subprocess
import numpy as np
import cv2
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

p=argparse.ArgumentParser()
p.add_argument('run_dir',type=Path)
p.add_argument('frames_dir',type=Path)
p.add_argument('--source-start',type=float,default=132)
a=p.parse_args(); out=a.run_dir
rows=list(csv.DictReader((out/'tracking.csv').open()))
if not rows: raise RuntimeError('No processed frames')
arr=lambda k: np.array([float(r[k]) for r in rows])
t=arr('time_s'); state=arr('state').astype(int); maps=arr('map_id').astype(int)
xyz=np.column_stack([arr(k) for k in ['x','y','z']]); valid=state==2
longest=run=0;previous_map=None
for good,mid in zip(valid,maps):
    run=run+1 if good and mid==previous_map else int(good)
    longest=max(longest,run);previous_map=mid
stats={'frames':len(rows),'duration_s':len(rows)/30,'tracking_ok_frames':int(valid.sum()),'tracking_ok_percent':round(100*float(valid.mean()),2),'state_counts':{str(s):int((state==s).sum()) for s in np.unique(state)},'map_ids_observed':list(map(int,np.unique(maps))),'longest_contiguous_tracking_s':round(longest/30,3),'median_track_call_ms':round(float(np.median(arr('track_ms'))),2),'source_start_s_approx':a.source_start,'ground_truth_available':False,'accuracy_measured':False,'trajectory_units':'arbitrary monocular scale; independent maps cannot be combined directly','tracking_ok_definition':'upstream state == 2; indicates tracker status, not ground-truth accuracy'}
(out/'summary.json').write_text(json.dumps(stats,indent=2))
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False})
fig,axes=plt.subplots(2,2,figsize=(12,7),layout='constrained')
ax=axes[0,0];ax.step(t,state,where='post',color='#2563eb');ax.set(yticks=[0,1,2,3,4],yticklabels=['No images','Initializing','Tracking OK','Recently lost','Lost'],xlabel='Clip time (s)',title='Tracker state')
ax=axes[0,1];ax.plot(t,arr('mapped_points'),color='#0d9488');ax.set(xlabel='Clip time (s)',ylabel='Map-associated features',title='Feature associations (not accuracy)')
best=None
if valid.any():best=int(max(np.unique(maps[valid]),key=lambda m:np.sum(valid&(maps==m))))
ax=axes[1,0]
if best is not None:
    good=valid&(maps==best);ids=np.flatnonzero(good)
    for segment in np.split(ids,np.where(np.diff(ids)>1)[0]+1):
        ax.plot(xyz[segment,0],xyz[segment,2],color='#2563eb',linewidth=1)
    ax.scatter(xyz[ids[0],0],xyz[ids[0],2],color='#16a34a',label='First tracked pose',s=25)
    ax.scatter(xyz[ids[-1],0],xyz[ids[-1],2],color='#dc2626',label='Last tracked pose',s=25)
    ax.legend(fontsize=8);ax.axis('equal')
else:ax.text(.5,.5,'No successful pose estimates',ha='center',transform=ax.transAxes)
ax.set(title=f'Online trajectory: map {best} only',xlabel='X (arbitrary scale)',ylabel='Z (arbitrary scale)')
ax=axes[1,1];ax.axis('off')
ax.text(0,1,f"Frames: {len(rows)}  |  clip: {len(rows)/30:.1f}s\nTracking OK: {valid.sum()} ({100*valid.mean():.1f}%)\nLongest continuous track: {longest/30:.2f}s\nObserved map IDs: {len(np.unique(maps))}\nMedian TrackMonocular call: {stats['median_track_call_ms']} ms\n\nAssumed camera intrinsics; no ground truth.\nTracking status does not establish geometric accuracy.\nDifferent maps have independent coordinates/scales.",va='top',linespacing=1.7)
fig.suptitle('PUBG / ORB-SLAM3 exploratory monocular run',fontsize=16)
fig.savefig(out/'diagnostics.png',dpi=150);plt.close(fig)
features=[json.loads(line) for line in (out/'features.jsonl').open()]
images=sorted(a.frames_dir.glob('*.jpg'))
cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pixel_format','bgr24','-video_size','1280x540','-framerate','10','-i','-','-an','-c:v','libx264','-threads','2','-preset','veryfast','-crf','23','-pix_fmt','yuv420p','-movflags','+faststart',str(out/'tracking_preview.mp4')]
process=subprocess.Popen(cmd,stdin=subprocess.PIPE)
names={0:'NO IMAGES',1:'INITIALIZING',2:'TRACKING OK',3:'RECENTLY LOST',4:'LOST'}
try:
    for i in range(0,len(rows),3):
        im=cv2.imread(str(images[i])); panel=np.full((540,320,3),28,np.uint8)
        for x,y in features[i]:cv2.circle(im,(round(x),round(y)),2,(70,240,90),1)
        color=(70,220,100) if valid[i] else (60,140,255)
        lines=['ORB-SLAM3 / CPU',names.get(int(state[i]),str(state[i])),f'Clip: {t[i]:.1f}s',f'Source: ~{a.source_start+t[i]:.1f}s',f'Map ID: {maps[i]}',f'Map associations: {int(rows[i]["mapped_points"])}','Assumed intrinsics','No ground truth']
        for j,line in enumerate(lines):cv2.putText(panel,line,(14,30+j*29),cv2.FONT_HERSHEY_SIMPLEX,.56,color if j==1 else (230,230,230),1,cv2.LINE_AA)
        mid=maps[i];allidx=np.flatnonzero(valid&(maps==mid))
        if len(allidx)>1:
            pts=xyz[allidx][:,[0,2]];lo=pts.min(axis=0);hi=pts.max(axis=0);span=max(float((hi-lo).max()),1e-6)
            def project(q):
                z=(q-lo)/span*245
                return (int(30+z[0]),int(510-z[1]*.8))
            idx=np.flatnonzero(valid&(maps==mid)&(np.arange(len(rows))<=i))
            for k in range(1,len(idx)):
                if idx[k]-idx[k-1]==1:cv2.line(panel,project(xyz[idx[k-1],[0,2]]),project(xyz[idx[k],[0,2]]),(220,150,70),1)
            if len(idx):cv2.circle(panel,project(xyz[idx[-1],[0,2]]),4,color,-1)
        cv2.putText(panel,'X-Z / arbitrary scale',(14,267),cv2.FONT_HERSHEY_SIMPLEX,.46,(180,180,180),1)
        if im.shape[0]!=540:
            canvas=np.zeros((540,960,3),np.uint8)
            canvas[:im.shape[0],:im.shape[1]]=im
            cv2.putText(canvas,'Cropped input; principal point adjusted',(20,460),cv2.FONT_HERSHEY_SIMPLEX,.7,(210,210,210),1,cv2.LINE_AA)
            im=canvas
        process.stdin.write(np.hstack([im,panel]).tobytes())
finally:process.stdin.close()
if process.wait()!=0:raise RuntimeError('Preview encoding failed')
print(json.dumps(stats,indent=2))
