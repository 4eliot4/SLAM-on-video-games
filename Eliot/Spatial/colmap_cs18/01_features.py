from pathlib import Path
import math
from PIL import Image
import pycolmap

root = Path(__file__).resolve().parent
images = sorted((root / "images").glob("*.png"))
if not images:
    raise SystemExit("Extract PNG frames into images/ first.")
with Image.open(images[0]) as image:
    width, height = image.size

# Initial guess, NOT measured calibration. Replace with verified recording FOV.
horizontal_fov_deg = 90.0
focal = width / (2 * math.tan(math.radians(horizontal_fov_deg) / 2))
reader = pycolmap.ImageReaderOptions()
reader.camera_model = "SIMPLE_PINHOLE"
reader.camera_params = f"{focal},{width / 2},{height / 2}"
print(f"INITIAL ASSUMPTION: horizontal FOV {horizontal_fov_deg} degrees", flush=True)
pycolmap.extract_features(
    database_path=root / "database.db",
    image_path=root / "images",
    camera_mode=pycolmap.CameraMode.SINGLE,
    reader_options=reader,
    device=pycolmap.Device.cuda,
)
