# patch_orbslam3_mask_v2.py: ORB-SLAM3 ignores the HUD BEFORE it chooses its features (the first patch removed them AFTER).
# Why: ORB-SLAM3 picks its best ~1000 spots per picture. If some of them lie on the HUD and are deleted afterwards,
# nothing replaces them, so fewer spots remain. Here the spots on the mask are deleted before the choice, so all
# ~1000 are chosen from the rest of the picture.
# The mask is the PNG named by the environment variable ORB_SLAM3_MASK (white = ignore). Without that variable
# ORB-SLAM3 runs as before.
# It works from the ORIGINAL file: if src/ORBextractor.cc.orig_cs2 exists (made by the first patch) it starts from that,
# otherwise it saves the current file there first. So it is safe after the first patch, and safe to run twice.
# Usage: python3 patch_orbslam3_mask_v2.py ~/ORB_SLAM3
#        then rebuild:  cd ~/ORB_SLAM3/build && make -j4 mono_tum
import os
import shutil
import sys

HELPERS = r'''    // CS2 mask patch v2 (VAMR project): the PNG named by ORB_SLAM3_MASK marks pixels (white) where no feature is wanted.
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
                    std::cout << "[cs2 mask] ORB-SLAM3 ignores keypoints in " << path << " (" << m.cols << "x" << m.rows
                              << "), applied before the features are chosen" << std::endl;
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

FILTER = r'''            // CS2 mask patch v2: drop the candidates on the mask BEFORE the best ones are chosen, so the
            // feature budget goes to the rest of the picture. Candidate coordinates are relative to the border.
            {
                const cv::Mat& cs2mask = Cs2Mask();
                if(!cs2mask.empty())
                {
                    const float s = mvScaleFactor[level];
                    const int cols0 = mvImagePyramid[0].cols, rows0 = mvImagePyramid[0].rows;
                    vToDistributeKeys.erase(std::remove_if(vToDistributeKeys.begin(), vToDistributeKeys.end(),
                        [&](const cv::KeyPoint& k) {
                            return Cs2Masked(cs2mask, (k.pt.x + minBorderX) * s, (k.pt.y + minBorderY) * s,
                                             15.f * s, cols0, rows0);
                        }), vToDistributeKeys.end());
                }
            }

'''

A_INCLUDE = "#include <iostream>\n"
A_FUNC = "    void ORBextractor::ComputeKeyPointsOctTree(vector<vector<KeyPoint> >& allKeypoints)\n"
A_CHOOSE = "            vector<KeyPoint> & keypoints = allKeypoints[level];\n            keypoints.reserve(nfeatures);\n"

EDITS = [
    (A_INCLUDE, A_INCLUDE + "#include <algorithm>\n#include <cstdlib>\n#include <opencv2/imgcodecs.hpp>\n"),
    (A_FUNC, HELPERS + A_FUNC),
    (A_CHOOSE, FILTER + A_CHOOSE),
]

root = os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else "~/ORB_SLAM3")
path = os.path.join(root, "src", "ORBextractor.cc")
orig = path + ".orig_cs2"
if not os.path.isfile(path):
    sys.exit(f"No {path}: give the ORB_SLAM3 folder, e.g. python3 patch_orbslam3_mask_v2.py ~/ORB_SLAM3")
if not os.path.exists(orig):
    if "Cs2Mask" in open(path, newline="").read():
        sys.exit(f"{path} is patched but its backup {orig} is missing, so the original is unknown. "
                 "Restore ORBextractor.cc from git (git checkout src/ORBextractor.cc) and run this again.")
    shutil.copyfile(path, orig)
src = open(orig, newline="").read()
crlf = "\r\n" in src
if crlf:
    src = src.replace("\r\n", "\n")
for old, _ in EDITS:
    if src.count(old) != 1:
        sys.exit(f"Cannot patch: expected the line '{old.strip()}' once in {orig}, found it {src.count(old)} times. "
                 "Nothing was changed.")
for old, new in EDITS:
    src = src.replace(old, new)
if crlf:
    src = src.replace("\n", "\r\n")
open(path, "w", newline="").write(src)
print(f"Patched {path} (version 2, mask applied before the features are chosen; the original is {orig}).")
print(f"Now rebuild: cd {root}/build && make -j4 mono_tum")
