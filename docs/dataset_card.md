# AgriN — Complete Dataset & Knowledge Base Card

> **Primary Training Dataset:** `data/processed/unified_crop_soil_dataset.csv` (`v2.0`)  
> **Primary Region:** Pan-India (**28 States, 8 Union Territories, 186 Districts, 15 ICAR Agro-Climatic Zones**)  
> **See Also:** [Data Dictionary](../DATA_DICTIONARY.md) · [Synthetic Data Documentation](../SYNTHETIC_DATA_DOCUMENTATION.md) · [Complete Reference](COMPLETE_TECHNICAL_AND_SCIENTIFIC_REFERENCE.md#3-complete-dataset--knowledge-base-inventory)

---

## 1. Multi-Dataset Architecture & Provenance Separation

AgriN maintains strict separation between **parameterized training corpora**, **synthetic stress-test data**, **structured agronomic knowledge bases**, and **leaf vision datasets**:

### 1.1 Tabular Training Corpus (`unified_crop_soil_dataset.csv` — `v2.0`)
- **Builder:** `data/scripts/build_training_dataset.py` (`seed = 42`)
- **Metadata:** `data/processed/dataset_provenance.json` (SHA-256: `20bb5e5fdd5918c9988ea22f5e2de92d83df2bf34d7cf489905c4cd8c5433a2e`)
- **Size & Classes:** **`3,450` records** across **`23` crops** (`150` balanced samples per crop) and **`15` features**:
  - `N, P, K` (`kg/ha`), `S, Zn, Fe, Cu, Mn, B` (`ppm`), `ph` (scale), `EC` (`dS/m`), `OC` (`%`), `temperature` (`°C`), `humidity` (`%`), `rainfall` (`seasonal mm`), plus target `label`.
- **Sources:** GoI Soil Health Card Scheme guidelines, ICRISAT District Level Database (DLD), ICAR crop production guides (NBSS&LUP, CICR, IIPR), and FAO EcoCrop database.

### 1.2 Legacy 7-Feature Baseline Generator (`data/scripts/generate_dataset.py`)
- **Metadata:** `data/raw/dataset_metadata.json` (`SYNTHETIC`)
- **Size & Scope:** **`2,420` records** across **`22` crops** (`110` samples/crop) with **`7` features** (`N, P, K, temperature, humidity, ph, rainfall`).
- **Sources:** Parameterized from Kaggle Crop Recommendation Dataset (Atharva Ingle, 2020), ICAR (2015–2023), TNAU Crop Production Technology (2020), and FAO requirements.
- **Limitation:** Excludes SHC secondary/micronutrients (`S, Zn, Fe, Cu, Mn, B`), `EC`, and `OC`. Superseded by `unified_crop_soil_dataset.csv`.

### 1.3 Synthetic Agronomic Data Engine (`data/synthetic/`)
- **Generator:** `data/synthetic/scripts/synthetic_engine.py` (`seed = 42`, Python Faker `en_IN` + `soil_profiles.json` + `seasonal_profiles.json`)
- **Outputs:** `data/synthetic/generated/synthetic_agricultural_dataset.json`, `crop_observations.csv`, `data_manifest.json` (`v2.1.0`)
- **Size & Coverage:** **`500` records** spanning **`28` states**, **`54` crops**, **`7` Indian soil orders**, and **`8` anomaly scenarios** (`NORMAL`: 466, `SENSOR_DRIFT`: 6, `WATERLOGGING`: 6, `SALINITY_STRESS`: 5, `SENSOR_STUCK`: 5, `HEAT_STRESS`: 5, `DROUGHT`: 4, `NUTRIENT_DEFICIENCY`: 3).
- **Mandatory Guardrail:** Every record carries `is_synthetic: true` and is strictly restricted to UI testing, Wokwi telemetry simulation, and anomaly stress tests — **never used for ML model accuracy claims**.

### 1.4 Structured Agronomic & Geographic Knowledge Bases (`knowledge/`)
| File | Scope & Verified Contents | Primary Standard / Literature |
| :--- | :--- | :--- |
| `knowledge/india/states_and_districts.json` | **28 States + 8 UTs**, **186 Districts** with `(lat, lon)` centroids, annual rainfall, temp & humidity normals | Survey of India / IMD Normals |
| `knowledge/india/agro_climatic_zones.json` | **15 National Agro-Climatic Zones** (`ACZ-01`..`ACZ-15`) | Planning Commission / ICAR |
| `knowledge/india/expanded_crop_catalogue.json` | **65 crop varieties** across 9 commodity categories (`cereal`, `pulse`, `oilseed`, `commercial`, `vegetable`, `fruit`, `spice`, `plantation`, `cover_fodder`) | ICAR / SAU Package of Practices |
| `knowledge/crop_requirements.json` | **23 crops** with optimal & critical min/max thresholds for pH, temp, rainfall, NPK, preferred soil types | ICAR-CICR / IIPR / IISS / FAO EcoCrop |
| `knowledge/soil_health_standards.json` | **12 SHC parameters** + **6 biophysical constraint rules (`SC-001`..`SC-006`)** | GoI DAC&FW SHC (2015), CSSRI Karnal, ICAR-IISS |
| `knowledge/regenerative/practices.json` | **8 regenerative agriculture practice classes** | ICAR / CRIDA / FAO |

### 1.5 AgriScan Leaf Vision Datasets (`ml/vision/`)
- **`mohanty/PlantVillage`** (HF revision `9e97599868962bd0079b8db4b7f1efa9185fa1e7`, `CC-BY-SA-3.0`): Official color train/test holdout retained; deduplicated with SHA-256 + `imagehash.phash` and split with `StratifiedGroupKFold`. Pilot corpus: **659 train / 157 validation / 272 test** images across 3 crops (`maize`, `potato`, `tomato`) and 17 disease conditions.
- **`geraldmc/plantdoc-full`** (HF revision `bd2f049c3900606ab5713ac08cc750d52a503eb9`, metadata `CC BY 4.0`): Separate wild field-image test benchmark (`split=test`, `111` crop & `101` disease mapped images) screened against PlantVillage duplicates. See [docs/MODEL_TRAINING.md](MODEL_TRAINING.md) & [docs/VISION_MODEL_CARD.md](VISION_MODEL_CARD.md).

---

## 2. Canonical Feature Schema (`unified_crop_soil_dataset.csv`)

| Feature | Description | Unit | Ingestion Guard / Normal Range | Standard Reference |
| :--- | :--- | :--- | :--- | :--- |
| `N`, `P`, `K` | Available Nitrogen, Phosphorus, Potassium | `kg/ha` | $\ge 0$ (Typical `0–800`) | GoI SHC ($\text{KMnO}_4$, Olsen/Bray, $\text{NH}_4\text{OAc}$) |
| `S`, `Zn`, `Fe`, `Cu`, `Mn`, `B` | Secondary & Micronutrients | `ppm` (`mg/kg`) | $\ge 0$ (`0.0–100.0`) | ICAR-IISS ($0.15\%\ \text{CaCl}_2$, DTPA, Hot Water) |
| `ph` | Soil Reaction (1:2.5 water equivalent) | pH scale | `0.0 – 14.0` (Ag: `4.0–9.5`) | ISO 10390 / Potentiometric Glass Electrode |
| `EC` | Electrical Conductivity (25°C) | `dS/m` | `0.0 – 50.0` (Ag: `0.0–15.0`) | CSSRI Karnal / ISO 11265 |
| `OC` | Soil Organic Carbon | `%` | `0.0 – 15.0` (Ag: `0.0–3.0`) | Walkley-Black (1934) |
| `temperature`, `humidity`, `rainfall` | Mean Temp, Relative Humidity, Seasonal Rain | `°C`, `%`, `mm` | Temp `-50–65°C`, Rain `0–15000 mm` | IMD / Open-Meteo NWP |

---

## 3. Data Integrity & Provenance Rules
1. **No Unmarked Synthetic Mixing**: `SYNTHETIC` telemetry or Faker records cannot mix with `SENSOR_MEASURED` telemetry (`iot_schemas.py` rejects mixed payloads with HTTP 422).
2. **Missing Values Are Explicit**: Uninstalled sensors (such as NPK when RS485 probe is absent) are preserved as `UNAVAILABLE` / `null` rather than silent `0.0`.
3. **Canonical SI Normalization**: All laboratory units (`mg/kg`, `lb/acre`, `µS/cm`, `% SOM`, `g/dm³`, `CaCl2`/`KCl` pH) pass through `AgriculturalUnitNormalizer` (`backend/app/services/unit_normalizer.py`).
