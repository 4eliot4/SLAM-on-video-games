import cv2, glob, os
m = cv2.imread(os.path.expanduser("~/cs2/masks/clipD_hud.png"), 0)
ign = m > 127                                  # white = ignored
print("ignored before: %.0f%%" % (100*ign.mean()))
h, w = ign.shape
ign[int(h*0.5):, int(w*0.5):] = True           # lower-right quarter
print("ignored after:  %.0f%%" % (100*ign.mean()))
cv2.imwrite(os.path.expanduser("~/cs2/masks/clipD_gun_hud.png"), (ign*255).astype("uint8"))
f = sorted(glob.glob(os.path.expanduser("~/cs2/look/*")))[0]
img = cv2.resize(cv2.imread(f), (w, h)).astype("float32")
img[ign] = img[ign]*0.5 + [0, 0, 127]
cv2.imwrite(os.path.expanduser("~/cs2/look/gun_preview.jpg"), img.astype("uint8"))
