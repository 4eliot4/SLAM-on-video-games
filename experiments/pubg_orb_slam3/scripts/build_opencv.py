from pathlib import Path
import subprocess
root=Path(__file__).resolve().parents[1]
args=['cmake','-S',str(root/'vendor/opencv'),'-B',str(root/'vendor/opencv-build'),'-DCMAKE_BUILD_TYPE=Release','-DCMAKE_C_COMPILER=/usr/bin/clang','-DCMAKE_CXX_COMPILER=/usr/bin/clang++','-DCMAKE_POLICY_VERSION_MINIMUM=3.5','-DCMAKE_INSTALL_PREFIX='+str(root/'local'),'-DBUILD_LIST=core,imgproc,imgcodecs,features2d,calib3d,highgui']
for name in ['BUILD_TESTS','BUILD_PERF_TESTS','BUILD_EXAMPLES','BUILD_opencv_apps','BUILD_JAVA','BUILD_opencv_python3','WITH_FFMPEG','WITH_GSTREAMER','WITH_OPENEXR','WITH_OPENJPEG','WITH_TIFF','WITH_WEBP','WITH_AVIF','WITH_VTK','WITH_QT','WITH_COCOA','WITH_OPENCL','WITH_LAPACK','WITH_EIGEN']:
    args.append(f'-D{name}=OFF')
args.append('-DBUILD_SHARED_LIBS=ON')
with (root/'logs/opencv_build.log').open('w') as log:
    subprocess.run(args,stdout=log,stderr=subprocess.STDOUT,check=True)
    subprocess.run(['cmake','--build',str(root/'vendor/opencv-build'),'--parallel','3'],stdout=log,stderr=subprocess.STDOUT,check=True)
    subprocess.run(['cmake','--install',str(root/'vendor/opencv-build')],stdout=log,stderr=subprocess.STDOUT,check=True)
