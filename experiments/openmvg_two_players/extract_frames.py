# Usage: python3 extract_frames.py VIDEO OUTDIR FIRST LAST STEP
# Reads the recording from the start (no seeking), keeps decoded frames FIRST..LAST every STEP-th frame,
# shrinks them to 960x540 and saves them as f<frame number>.jpg. The frame number in the file name is the
# decoded frame index, so the time of a picture is (index + 4) / 60 s on the round's clock.
import sys, os, cv2
video, out, first, last, step = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
os.makedirs(out, exist_ok=True)
cap = cv2.VideoCapture(video)
i = n = 0
while i <= last:
    ok, img = cap.read()
    if not ok:
        break
    if i >= first and (i - first) % step == 0:
        img = cv2.resize(img, (960, 540), interpolation=cv2.INTER_AREA)
        cv2.imwrite(f"{out}/f{i:06d}.jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 95])
        n += 1
    i += 1
print(f"read {i} frames, saved {n} pictures to {out}")
