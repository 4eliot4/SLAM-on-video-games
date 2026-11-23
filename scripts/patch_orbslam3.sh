#!/bin/bash
# patch_orbslam3.sh: the changes we made to a fresh clone of ORB-SLAM3 before building it (Ubuntu 22.04, WSL2).
# Usage: cd ~/ORB_SLAM3 && bash ~/VAMR_CS2/scripts/patch_orbslam3.sh && ./build.sh
set -e
test -f Examples/Monocular/mono_tum.cc || { echo "Run this inside the ORB_SLAM3 folder"; exit 1; }
# Ubuntu 22.04: a newer C++ standard, and accept its OpenCV 4.5
sed -i 's/++11/++14/g' CMakeLists.txt
sed -i 's/find_package(OpenCV 4.4)/find_package(OpenCV 4)/' CMakeLists.txt
# Fewer parallel compile jobs, so the build does not run out of memory
sed -i 's/make -j$/make -j4/' build.sh
# mono_tum: also save the biggest map; ORB-SLAM3 starts a new map after each tracking loss and normally saves only the last
grep -q SaveKeyFrameTrajectoryEuRoC Examples/Monocular/mono_tum.cc || \
  sed -i 's|SLAM.SaveKeyFrameTrajectoryTUM("KeyFrameTrajectory.txt");|&\n    SLAM.SaveKeyFrameTrajectoryEuRoC("KeyFrameTrajectoryBiggestMap.txt");|' Examples/Monocular/mono_tum.cc
# mono_tum: no 3D viewer, which crashes under WSL right after "Starting the Viewer"
sed -i 's/System::MONOCULAR,true);/System::MONOCULAR,false);/' Examples/Monocular/mono_tum.cc
chmod +x build.sh
echo "Patched. Now run ./build.sh"
