from pathlib import Path
import argparse, json, subprocess, time
root=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser()
p.add_argument('--name',default='baseline_fov90')
p.add_argument('--fov',type=int,choices=[90,103],default=90)
p.add_argument('--walk',action='store_true')
p.add_argument('--crop',action='store_true',help='Use the cropped walk sequence and adjusted intrinsics')
a=p.parse_args()
if a.crop and a.fov != 90:
    p.error('The cropped sequence currently has only a 90-degree assumed-FOV configuration.')
out=root/'results'/a.name;out.mkdir(exist_ok=True)
if (out/'tracking.csv').exists():
    raise SystemExit('This trial already has results; choose a different --name.')
manifest=root/'data'/('manifest_walk_crop.txt' if a.crop else ('manifest_walk.txt' if a.walk else 'manifest.txt'))
settings=root/'data'/('pubg_walk_crop.yaml' if a.crop else f'pubg_fov{a.fov}.yaml')
args=[str(root/'build/run_pubg'),str(root/'vendor/ORB_SLAM3/Vocabulary/ORBvoc.txt'),str(settings),str(manifest),str(out)]
start=time.monotonic()
with (out/'run.log').open('w') as log:
    result=subprocess.run(args,cwd=out,stdout=log,stderr=subprocess.STDOUT,timeout=180)
meta={'command':args,'exit_code':result.returncode,'wall_seconds':time.monotonic()-start,'assumed_horizontal_fov_degrees':a.fov,'source_start_seconds_approx':156 if a.walk or a.crop else 132,'source_manifest':str(manifest),'crop_xywh':[0,60,960,330] if a.crop else None,'display':'headless; tracking/local mapping/loop closing enabled'}
(out/'run_metadata.json').write_text(json.dumps(meta,indent=2))
print(json.dumps(meta,indent=2))
if result.returncode:raise SystemExit(result.returncode)
