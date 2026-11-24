# make_rgb_list.py: the image list that ORB-SLAM3's mono_tum example reads (TUM RGB-D format),
# with frame i at i / fps seconds.
# Usage, from ~/cs2: python3 make_rgb_list.py clip1_frames 15 > rgb.txt
import glob, os, sys

folder, fps = sys.argv[1].rstrip("/"), float(sys.argv[2])
print(f"# rgb\n# {os.path.basename(folder)}\n# timestamp filename")
for i, p in enumerate(sorted(glob.glob(f"{folder}/*.png"))):
    print(f"{i / fps:.6f} {folder}/{os.path.basename(p)}")
