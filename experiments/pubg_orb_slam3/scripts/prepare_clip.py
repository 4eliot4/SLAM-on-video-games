from pathlib import Path
import json, math, subprocess
root=Path(__file__).resolve().parents[1]
video=root/'data'/'pubg_clip.mp4'
frames=root/'data'/'frames'; frames.mkdir(exist_ok=True)
meta=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_format','-show_streams','-of','json',str(video)]))
(root/'data'/'video_metadata.json').write_text(json.dumps(meta,indent=2))
subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-i',str(video),'-t','30','-vf','fps=30,scale=960:540','-q:v','3',str(frames/'%06d.jpg')],check=True)
images=sorted(frames.glob('*.jpg'))
with (root/'data'/'manifest.txt').open('w') as f:
    for i,p in enumerate(images):
        f.write(f'{i/30:.9f} "{p}"\n')
template=(root/'vendor'/'ORB_SLAM3'/'Examples'/'Monocular'/'TUM1.yaml').read_text()
for fov in [90,103]:
    fx=960/(2*math.tan(math.radians(fov)/2))
    vals={'Camera1.fx':fx,'Camera1.fy':fx,'Camera1.cx':480.0,'Camera1.cy':270.0,'Camera1.k1':0.0,'Camera1.k2':0.0,'Camera1.k3':0.0,'Camera1.p1':0.0,'Camera1.p2':0.0,'Camera.fps':30,'Camera.RGB':0,'Camera.width':960,'Camera.height':540,'ORBextractor.nFeatures':1500}
    out=[]
    for line in template.splitlines():
        key=line.split(':')[0]
        out.append(f'{key}: {vals[key]}' if key in vals else line)
    (root/'data'/f'pubg_fov{fov}.yaml').write_text('\n'.join(out)+'\n')
metadata={'source_url':'https://www.youtube.com/watch?v=zyeUfeHmA3Q','requested_source_start_s':132,'download_requested_duration_s':60,'analysis_duration_s':len(images)/30,'analysis_frames':len(images),'fps':30,'resolution':[960,540],'camera_parameters':'assumed pinhole, centered principal point, square pixels, zero distortion; not calibrated','hfov_degrees_candidates':[90,103],'ground_truth':None,'upstream_commit':subprocess.check_output(['git','-C',str(root/'vendor'/'ORB_SLAM3'),'rev-parse','HEAD'],text=True).strip()}
(root/'data'/'experiment.json').write_text(json.dumps(metadata,indent=2))
print(json.dumps(metadata,indent=2))
