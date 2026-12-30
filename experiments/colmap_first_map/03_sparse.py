from pathlib import Path
import pycolmap

root = Path(__file__).resolve().parent
out = root / "sparse"
out.mkdir(exist_ok=True)
models = pycolmap.incremental_mapping(
    database_path=root / "database.db",
    image_path=root / "images",
    output_path=out,
)
if not models:
    raise SystemExit("No reconstruction initialized. Inspect matches and camera assumptions.")
for model_id, model in models.items():
    print(f"MODEL {model_id}\n{model.summary()}")
best_id = max(models, key=lambda i: models[i].num_reg_images())
best = models[best_id]
selected = root / "selected_sparse"
selected.mkdir(exist_ok=True)
best.write(selected)
best.write_text(selected)
best.export_PLY(root / "sparse.ply")
print(f"Selected component {best_id}; components were NOT merged.")
print(best.summary())
