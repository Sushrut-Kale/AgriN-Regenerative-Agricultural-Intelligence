# AgriScan pilot model card

The two pilot classifiers were trained on Apple M4 MPS on 30 November 2026 using frozen ImageNet backbones and six epochs of classifier-head training. The pilot used 659 training images, 157 validation images and 272 official PlantVillage holdout images after sampling and deduplication. Coverage includes maize, potato and tomato. The disease classifier covers 17 joint crop-condition classes. See the individual manifests for the exact class lists.

| Measure | MobileNetV3-Large crop classifier | EfficientNet-B0 disease classifier |
| --- | ---: | ---: |
| PlantVillage holdout accuracy | 97.8% | 85.7% |
| PlantVillage macro F1 | 97.4% | 85.5% |
| PlantDoc supported-class accuracy before rejection | 83.8% (111 images) | 23.8% (101 images) |
| PlantDoc accuracy among accepted supported images | 87.4% (95 accepted) | 34.3% (35 accepted) |
| PlantDoc out-of-scope rejection | 18.4% (125 images) | 73.3% (135 images) |
| Median local ONNX CPU execution | 3.06 ms | 5.53 ms |
| ONNX size | 16,813,498 bytes | 16,107,295 bytes |

The field evaluation reserves PlantDoc's official test rows, screens for exact and perceptual matches against the PlantVillage color corpus, and scores classes that can be mapped across datasets. The rejection figures reflect the image-quality checks and calibrated confidence threshold used at runtime. Relative confidence is calibrated on PlantVillage. It generalizes poorly to unfamiliar field images, especially for disease classification. Both bundles are for demonstration and research. Single-image offline WASM smoke runs measured 27 ms in Android Chromium emulation and 23 ms in iOS WebKit emulation on the M4 host. These timings cover model execution on one image. Phone hardware latency, non-plant rejection and validated lesion severity are unmeasured.

[Crop evaluation JSON](vision-evaluation/crop-metrics.json) · [Disease evaluation JSON](vision-evaluation/disease-metrics.json) · [Crop manifest](vision-evaluation/crop-manifest.json) · [Disease manifest](vision-evaluation/disease-manifest.json)
