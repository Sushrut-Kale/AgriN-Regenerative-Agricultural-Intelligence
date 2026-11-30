# Training AgriScan

The existing `ml/train.py` trains the soil-to-crop Random Forest. Vision training lives under `ml/vision`.

## Reviewed datasets

| Dataset | Pinned revision | Role |
| --- | --- | --- |
| `mohanty/PlantVillage` | `9e97599868962bd0079b8db4b7f1efa9185fa1e7` | Official color train/test manifests and leaf groups. CC BY-SA 3.0. |
| `geraldmc/plantdoc-full` | `bd2f049c3900606ab5713ac08cc750d52a503eb9` | Separate field-image evaluation using the `split=test` rows from the parquet files. Repository metadata states CC BY 4.0. |
| `geraldmc/plantvillage-full` | `f808f2706d3ce50ce14652d2b6863d3cc30cf9c4` | Alternative mirror. Excluded because it overlaps PlantVillage and its card's license differs from the source dataset. |
| `hansaka01/crophelth` | `e3900bd9aee8ecb4aa75264e8717d111a2d5fbb2` | Mixed source and annotation dataset. Excluded pending source-level rights and label review. |

Dataset cards and schema details are available from [PlantVillage](https://huggingface.co/datasets/mohanty/PlantVillage), [PlantDoc](https://huggingface.co/datasets/geraldmc/plantdoc-full), [PlantVillage Full](https://huggingface.co/datasets/geraldmc/plantvillage-full) and [CropHealth](https://huggingface.co/datasets/hansaka01/crophelth).

Training uses the official color holdout and a group-aware validation split from the remaining data. The preparer checks file paths and labels, applies exact and perceptual hash deduplication, and uses the published specimen grouping where it matches image names. Class-weighted loss, training-only augmentation, AdamW, scheduler, early stopping and a fitted temperature are reproducible with a seed.

## Apple Silicon, CUDA or CPU

```sh
uv pip install -r ml/vision/requirements.txt
PYTORCH_ENABLE_MPS_FALLBACK=1 python -m ml.vision.train \
  --version plantvillage-pilot-v1 --output ml/vision/artifacts/pilot \
  --crops maize potato tomato --limit 48 --epochs 6 \
  --learning-rate 0.001 --batch-size 32 --freeze-backbone
python -m ml.vision.evaluate_field --artifacts ml/vision/artifacts/pilot
```

The launcher detects CUDA, then Apple MPS, then CPU. For a full training run, omit `--limit` and `--freeze-backbone` and use 25–50 epochs. The [Colab notebook](../ml/vision/notebooks/AgriScan_Training.ipynb) and the manual GitHub Actions workflow provide alternate training entry points.

Each bundle includes `model.onnx`, `manifest.json`, `metrics.json` and `checkpoint.pt`. The runtime checks the SHA-256 digest, tensor shapes and metadata. Publish vetted weights to a controlled Hugging Face model repository or Git LFS if sharing them. The raw training corpus and local model binaries are Git-ignored.

## Explainability

```sh
python -m ml.vision.explain \
  --bundle ml/vision/artifacts/pilot/disease \
  --image /path/to/leaf.jpg --output /path/to/gradcam.png
```

The overlay shows regions that influenced the selected classifier output. Annotation-based lesion detection and severity measurement require separate validation.
