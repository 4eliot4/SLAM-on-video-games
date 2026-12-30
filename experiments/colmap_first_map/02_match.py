from pathlib import Path
import pycolmap

root = Path(__file__).resolve().parent
if not (root / "database.db").exists():
    raise SystemExit("Run 01_features.py first.")
pycolmap.match_exhaustive(
    database_path=root / "database.db",
    device=pycolmap.Device.cuda,
)
