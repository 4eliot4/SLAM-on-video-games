from pathlib import Path
import subprocess
root=Path(__file__).resolve().parents[1]
args=['cmake','-S',str(root),'-B',str(root/'build'),'-DCMAKE_C_COMPILER=/usr/bin/clang','-DCMAKE_CXX_COMPILER=/usr/bin/clang++','-DOpenCV_DIR='+str(root/'local/lib/cmake/opencv4'),'-DEigen3_DIR=/opt/homebrew/opt/eigen@3/share/eigen3/cmake','-DOPENSSL_ROOT_DIR=/opt/homebrew/opt/openssl@3']
with (root/'logs/slam_build.log').open('w') as log:
    subprocess.run(args,stdout=log,stderr=subprocess.STDOUT,check=True)
    subprocess.run(['cmake','--build',str(root/'build'),'--parallel','2'],stdout=log,stderr=subprocess.STDOUT,check=True)
print('ORB-SLAM3 executable:',root/'build/run_pubg')
