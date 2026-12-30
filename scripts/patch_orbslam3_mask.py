# patch_orbslam3_mask.py: let ORB-SLAM3 ignore keypoints on masked pixels (the HUD). The mask is the PNG named by
# the environment variable ORB_SLAM3_MASK (white = ignore); without that variable ORB-SLAM3 runs as before.
# Edits src/ORBextractor.cc and keeps the original as src/ORBextractor.cc.orig_cs2. Rebuild afterwards, outside conda:
#   cd ~/ORB_SLAM3/build && make -j4 mono_tum
# Usage: python3 patch_orbslam3_mask.py ~/ORB_SLAM3    (running it twice is safe)
import os
import shutil
import sys

HELPERS = r'''
    // CS2 mask patch (VAMR project): keypoints on white pixels of the PNG named by ORB_SLAM3_MASK are dropped.
    static const cv::Mat& Cs2Mask()
    {
        static const cv::Mat mask = []() {
            cv::Mat m;
            const char* path = std::getenv("ORB_SLAM3_MASK");
            if(path && *path)
            {
                m = cv::imread(path, cv::IMREAD_GRAYSCALE);
                if(m.empty())
                    std::cerr << "[cs2 mask] cannot read " << path << std::endl;
                else
                    std::cout << "[cs2 mask] ORB-SLAM3 ignores keypoints in " << path << " (" << m.cols << "x" << m.rows << ")" << std::endl;
            }
            return m;
        }();
        return mask;
    }

    // True if the point (x, y) of an image of cols x rows pixels, or a corner of the square of half-size r around
    // it, falls on the mask.
    static bool Cs2Masked(const cv::Mat& m, float x, float y, float r, int cols, int rows)
    {
        const float sx = (float)m.cols / cols, sy = (float)m.rows / rows;
        const float dx[5] = {0.f, -r, r, -r, r};
        const float dy[5] = {0.f, -r, -r, r, r};
        for(int k = 0; k < 5; k++)
        {
            const int u = cvRound((x + dx[k]) * sx), v = cvRound((y + dy[k]) * sy);
            if(u < 0 || v < 0 || u >= m.cols || v >= m.rows)
                continue;
            if(m.at<uchar>(v, u) > 127)
                return true;
        }
        return false;
    }

'''

FILTER = r'''
        // CS2 mask patch: drop the keypoints whose ORB patch (31 x 31 pixels at their level) touches the mask
        const cv::Mat& cs2mask = Cs2Mask();
        if(!cs2mask.empty())
        {
            for(int lvl = 0; lvl < nlevels; ++lvl)
            {
                const float s = mvScaleFactor[lvl];
                std::vector<cv::KeyPoint>& kps = allKeypoints[lvl];
                kps.erase(std::remove_if(kps.begin(), kps.end(), [&](const cv::KeyPoint& k) {
                    return Cs2Masked(cs2mask, k.pt.x * s, k.pt.y * s, 15.f * s, image.cols, image.rows);
                }), kps.end());
            }
        }
'''

EDITS = [
    ("#include <iostream>\n",
     "#include <iostream>\n#include <algorithm>\n#include <cstdlib>\n#include <opencv2/imgcodecs.hpp>\n"),
    ("    int ORBextractor::operator()( InputArray _image, InputArray _mask, vector<KeyPoint>& _keypoints,\n",
     HELPERS + "    int ORBextractor::operator()( InputArray _image, InputArray _mask, vector<KeyPoint>& _keypoints,\n"),
    ("        ComputeKeyPointsOctTree(allKeypoints);\n",
     "        ComputeKeyPointsOctTree(allKeypoints);\n" + FILTER),
]

root = os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else "~/ORB_SLAM3")
path = os.path.join(root, "src", "ORBextractor.cc")
if not os.path.isfile(path):
    sys.exit(f"No {path}: give the ORB_SLAM3 folder, e.g. python3 patch_orbslam3_mask.py ~/ORB_SLAM3")
src = open(path, newline="").read()
if "Cs2Mask" in src:
    print(f"{path} is already patched")
    sys.exit(0)
crlf = "\r\n" in src
if crlf:
    src = src.replace("\r\n", "\n")
for old, _ in EDITS:
    if src.count(old) != 1:
        sys.exit(f"Cannot patch {path}: expected the line '{old.strip()}' once, found it {src.count(old)} times. "
                 "Nothing was changed.")
for old, new in EDITS:
    src = src.replace(old, new)
if crlf:
    src = src.replace("\n", "\r\n")
if not os.path.exists(path + ".orig_cs2"):
    shutil.copyfile(path, path + ".orig_cs2")
open(path, "w", newline="").write(src)
print(f"Patched {path} (the original is kept as ORBextractor.cc.orig_cs2). Now rebuild: cd {root}/build && make -j4 mono_tum")
