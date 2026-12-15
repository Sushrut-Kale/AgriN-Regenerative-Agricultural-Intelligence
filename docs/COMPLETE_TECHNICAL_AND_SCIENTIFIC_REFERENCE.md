# AgriN — Complete Technical, Pipeline, Dataset, Formula & Literature Reference

> **Navigation:** [Root README](../README.md) · [Docs Hub](README.md) · [Data Dictionary](../DATA_DICTIONARY.md) · [Model Card](model_card.md) · [Vision Model Card](VISION_MODEL_CARD.md) · [Dataset Card](dataset_card.md) · [System Status](../SYSTEM_STATUS.md)

This document is the authoritative, end-to-end engineering and scientific reference for **AgriN — Regenerative Agricultural Intelligence Network (powered by AgriSense IoT)**. Every term, pipeline stage, dataset, mathematical formula, calibration constant, and literature citation documented below corresponds directly to the verified source code and knowledge bases in this repository.

---

## Table of Contents

- [1. Master Glossary of All Terms Used](#1-master-glossary-of-all-terms-used)
- [2. End-to-End System Pipeline: How Everything Works](#2-end-to-end-system-pipeline-how-everything-works)
- [3. Complete Dataset & Knowledge Base Inventory](#3-complete-dataset--knowledge-base-inventory)
- [4. Every Formula Used in AgriN (By Subsystem)](#4-every-formula-used-in-agrin-by-subsystem)
  - [4.1 Embedded IoT & Sensor Physics (`firmware/`)](#41-embedded-iot--sensor-physics-firmware)
  - [4.2 Unit Normalization & Interoperability (`unit_normalizer.py`, `telemetry_to_intelligence.py`)](#42-unit-normalization--interoperability-unit_normalizerpy-telemetry_to_intelligencepy)
  - [4.3 Soil Health Card Diagnostics (`soil_intelligence.py`)](#43-soil-health-card-diagnostics-soil_intelligencepy)
  - [4.4 Machine Learning & Hybrid Crop Suitability (`ml/`, `suitability_scorer.py`)](#44-machine-learning--hybrid-crop-suitability-ml-suitability_scorerpy)
  - [4.5 Irrigation & Field Water Balance (`irrigation_intelligence.py`)](#45-irrigation--field-water-balance-irrigation_intelligencepy)
  - [4.6 Farm Resilience Index (`farm_resilience.py`)](#46-farm-resilience-index-farm_resiliencepy)
  - [4.7 Data Confidence & Data Quality (`confidence_engine.py`)](#47-data-confidence--data-quality-confidence_enginepy)
  - [4.8 Geospatial, Satellite Remote Sensing & Computer Vision (`geo_service.py`, `satellite_service.py`, `ml/vision/`, `vision_model.py`)](#48-geospatial-satellite-remote-sensing--computer-vision-geo_servicepy-satellite_servicepy-mlvision-vision_modelpy)
  - [4.9 Farm Economics (`routes_farmer_economics.py`)](#49-farm-economics-routes_farmer_economicspy)
- [5. Complete Literature & Technical Standards Bibliography](#5-complete-literature--technical-standards-bibliography)

---

## 1. Master Glossary of All Terms Used

### 1.1 Agronomic & Soil Science Terms
| Term / Symbol | Full Name / Expansion | Definition & Role in AgriN |
| :--- | :--- | :--- |
| **SHC** | Soil Health Card | Government of India (DAC&FW) 12-parameter laboratory soil standard covering N, P, K, S, Zn, Fe, Cu, Mn, B, pH, EC, and OC. |
| **N, P, K** | Nitrogen, Phosphorus, Potassium | Primary macronutrients (`kg/ha`); N drives vegetative chlorophyll/amino acids, P drives root ATP/flowering, K governs stomatal turgor and drought/disease resilience. |
| **S, Zn, Fe, Cu, Mn, B** | Sulphur, Zinc, Iron, Copper, Manganese, Boron | Secondary/micronutrients (`ppm` = `mg/kg`) evaluated against DTPA, $0.15\%\ \text{CaCl}_2$, and hot-water critical thresholds. |
| **pH** | Soil Reaction ($-\log_{10}[\text{H}^+]$) | Acidity/alkalinity on $0\text{–}14$ scale (1:2.5 soil-water suspension). Controls aluminum toxicity ($<5.5$), phosphorus fixation, and sodicity dispersion ($>8.5$). |
| **EC ($\text{EC}_{25}$)** | Electrical Conductivity | Concentration of dissolved soluble salts in pore water ($\text{dS/m}$ normalized to $25^\circ\text{C}$); $>2.0\text{ dS/m}$ indicates root-zone salinity osmotic stress. |
| **OC / SOC** | Organic Carbon / Soil Organic Carbon | Fraction of carbon in soil organic matter ($\%$); critical master indicator ($<0.50\%$ depleted, $\ge 0.75\%$ healthy) driving CEC and water retention. |
| **SOM** | Soil Organic Matter | Total organic fraction derived from SOC via the Van Bemmelen conversion ($\text{SOM} = 1.724 \times \text{OC}$). |
| **CEC** | Cation Exchange Capacity | Soil's ability to retain exchangeable cations ($\text{Ca}^{2+}, \text{Mg}^{2+}, \text{K}^+, \text{NH}_4^+$); strongly boosted by SOC and clay minerals. |
| **ESP** | Exchangeable Sodium Percentage | Percentage of CEC occupied by $\text{Na}^+$; ESP $> 15$ with $\text{pH} > 8.5$ characterizes sodic soil requiring gypsum ($\text{CaSO}_4\cdot 2\text{H}_2\text{O}$) reclamation. |
| **ACZ** | Agro-Climatic Zone | One of 15 ICAR / Planning Commission agro-ecological classifications across India (e.g., `IN_ACZ_09` Western Plateau & Hills / Deccan). |
| **Kharif / Rabi / Zaid** | Indian Cropping Seasons | Monsoon sowing (June–Oct, **Kharif**), winter residual/irrigated sowing (Nov–Mar, **Rabi**), and summer catch crop (Apr–May, **Zaid**). |
| **RDF / INM** | Recommended Dose of Fertilizer / Integrated Nutrient Management | Combining balanced chemical fertilizers with biofertilizers (`Rhizobium`, `PSB`, `VAM`), green manuring, and FYM/compost. |
| **BBF** | Broad Bed and Furrow | $100\text{–}120\text{ cm}$ raised beds with $30\text{ cm}$ contour furrows for in-situ rainwater harvesting and waterlogging prevention. |
| **FYM** | Farmyard Manure | Composted organic livestock manure applied at $5\text{–}10\text{ t/ha}$ to rebuild SOC. |
| **KVK** | Krishi Vigyan Kendra | District-level ICAR agricultural extension and soil-testing center cited for local agronomic verification. |

### 1.2 Hydrology & Irrigation Terms
| Term / Symbol | Full Name | Definition & Role in AgriN |
| :--- | :--- | :--- |
| **VWC ($\theta$)** | Volumetric Water Content | Soil moisture percentage ($\%$) measured in-situ by the capacitive dielectric sensor. |
| **FC** | Field Capacity | Upper drained moisture limit ($\%$) held against gravity by soil texture (`clay`, `black`, `loam`, `sand`, etc.). |
| **PWP** | Permanent Wilting Point | Lower moisture limit ($\%$) below which plant roots cannot extract water and crop wilts irreversibly. |
| **TAW** | Total Available Water | $\text{FC} - \text{PWP}$ ($\%$); moisture reservoir available to roots. |
| **MAD ($p$)** | Maximum Allowable Depletion | Crop-specific fraction of TAW depletable before water stress starts (FAO-56 Table 22; e.g., Rice $0.20$, Cotton $0.65$). |
| **RAW ($\theta_{\text{RAW}}$)** | Readily Available Water Threshold | Moisture threshold $\text{FC} - (\text{TAW} \times \text{MAD})$ below which irrigation is triggered. |
| **$\text{ET}_0$ / $\text{ET}_c$** | Reference / Crop Evapotranspiration | Atmospheric evaporative demand ($\text{mm}$) scaled by crop coefficient $K_c$ ($\text{ET}_c = K_c \cdot \text{ET}_0$). |
| **$f_{\text{eff}}$ / $\eta_{\text{app}}$** | Effective Rain Fraction / Application Efficiency | Fraction of forecasted rain entering the root zone and fraction of applied irrigation retained without runoff/percolation losses. |

### 1.3 Embedded Systems, IoT & Telemetry Terms
| Term / Symbol | Full Name | Definition & Role in AgriN |
| :--- | :--- | :--- |
| **ESP32-DevKit-V1** | Espressif ESP32-WROOM-32 Board | Dual-core $240\text{ MHz}$, $3.3\text{V}$ logic microcontroller running PlatformIO Arduino/ESP-IDF firmware. |
| **ADS1115** | TI 16-bit $\Delta\Sigma$ ADC | External I2C analog-to-digital converter at `0x48` (`PGA = ±6.144V` or `±4.096V`, $0.1875\text{ mV/LSB}$ at `2/3x` gain) powered strictly from $3.3\text{V}$. |
| **DS18B20** | 1-Wire Waterproof Temp Sensor | Digital soil thermometer on `GPIO 4` ($4.7\text{ k}\Omega$ pull-up) with Dallas CRC-8 check; filters `-127°C` (disconnected) and `85°C` (power-on reset). |
| **MAX3485** | $3.3\text{V}$ RS485 Transceiver | Half-duplex differential transceiver on `UART2` (`RX=16`, `TX=17`, `DE/RE=27` with $10\text{ k}\Omega$ pull-down) for optional Modbus RTU NPK probe. |
| **Modbus RTU / FC 0x03** | Industrial Serial Protocol / Read Holding Registers | Binary RS485 frame (`9600 8N1`) protected by Modbus CRC-16 (`0xA001` polynomial). |
| **EMA** | Exponential Moving Average | Recursive low-pass noise filter ($\alpha = 0.3$) applied to raw capacitive moisture ADC counts. |
| **NVS / LittleFS** | Non-Volatile Storage / Little Filesystem | ESP32 flash partitions persisting device credentials (`Preferences`) and FIFO offline telemetry queue (`/telemetry_queue.dat`). |
| **OCV** | Open-Circuit Voltage | Unloaded terminal voltage mapped via a 12-point piecewise Li-ion curve (`3.20V`–`4.18V`) to estimate battery percentage. |
| **HIL** | Hardware-in-the-Loop | Automated ingestion & failure test harness (`hardware/bench_test/hil_test_harness.py`) separating simulated checks from `NOT TESTED` physical checks. |
| **`X-Device-Token` / `X-Field-Token`** | Bearer/Header Credentials | Per-device and per-field secret tokens required by FastAPI for telemetry ingestion, reads, scans, and workspace access. |

### 1.4 AI, Machine Learning, Vision & Remote Sensing Terms
| Term / Symbol | Full Name | Definition & Role in AgriN |
| :--- | :--- | :--- |
| **Random Forest** | Ensemble Bagged Decision Trees | Primary 15-feature tabular crop suitability classifier (`200` trees, `max_depth=20`, `79.71%` accuracy). |
| **Hard Eligibility Gates** | Agronomic Override Multipliers | Multiplicative domain safeguards ($0.15\times$ off-season, $0.25\times$ high-water rainfed deficit, $0.20\times$ critical pH breach). |
| **AgriScan** | Plant Leaf Vision Subsystem | Dual ONNX classifiers: `MobileNetV3-Large` (crop ID) and `EfficientNet-B0` (17 crop-condition disease classes). |
| **Temperature Scaling ($T$)** | Post-Hoc Logit Calibration | Validation-fitted positive scalar $T$ softening softmax probabilities ($\text{softmax}(z/T)$) without altering top-1 accuracy. |
| **ECE** | Expected Calibration Error | 15-bin weighted gap between predicted confidence and empirical accuracy. |
| **Grad-CAM** | Gradient-Weighted Class Activation Mapping | Visual attribution overlay (`ml/vision/explain.py`) highlighting image regions driving classifier logits. |
| **NDVI / NDMI / NDWI / EVI / SAVI** | Spectral Vegetation Indices | Satellite-derived canopy greenness, foliage water content, atmospheric-corrected vigor, and soil-adjusted cover indices. |
| **STAC / SCL** | SpatioTemporal Asset Catalog / Scene Classification Layer | Cloud Earth Observation query interface and Sentinel-2 Level-2A cloud/shadow masking pixels (`SCL 3, 8, 9, 10`). |

### 1.5 Data Provenance, Confidence & Interoperability Terms
| Term | Definition |
| :--- | :--- |
| **Provenance (`DataSource`)** | Strict origin tag preventing synthetic, estimated, or unavailable readings from impersonating physical sensor data (`SENSOR_MEASURED`, `EXTERNAL_OBSERVED`, `FARMER_ENTERED`, `CALCULATED`, `SYNTHETIC`, `UNAVAILABLE`). |
| **`UNAVAILABLE` Rule** | Explicit non-fabrication invariant: disconnected sensors (e.g., uninstalled NPK probe, unlinked Sentinel-2 STAC) yield `null` / `UNAVAILABLE`, **never silent `0.0`**. |
| **ADE** | AgriN Data Exchange: country-neutral Pydantic interoperability schema (`backend/app/services/agri_interoperability.py`) standardized on SI units (`degC`, `mm`, `ha`, `mg/kg`, `dS/m`, `EPSG:4326` WGS84). |
| **Data Confidence vs. Resilience** | Strict separation between *how complete/fresh the inputs are* (`confidence_engine.py`) and *how biophysically resilient the farm is* (`farm_resilience.py`). |

---

## 2. End-to-End System Pipeline: How Everything Works

AgriN connects six layers in sequence across **physical/simulated IoT telemetry**, **manual Soil Health Card entry**, and **leaf image triage**:

```text
[1] SENSING & EDGE LAYER (firmware/ or firmware/wokwi/ or React UI Input)
    ├── Physical ESP32 DevKit V1 (HardwareBringup boots with analog sensors LOCKED)
    │     ├── ADS1115 I2C (0x48): Moisture (A0 + EMA), pH (A1 + Nernst), EC (A2 + 25°C comp)
    │     ├── DS18B20 1-Wire (GPIO 4): Temp (°C) + CRC-8 + -127°C/85°C fault traps
    │     ├── MAX3485 RS485 (GPIO 16/17/27): Optional Modbus FC 0x03 NPK (x 2.70 -> kg/ha)
    │     └── LittleFS Flash Queue (/telemetry_queue.dat) + TLS ISRG Root X1 + X-Device-Token
    ├── Wokwi Virtual Lab: Emits explicitly tagged is_synthetic / SYNTHETIC telemetry
    └── Farmer Web Input: 12-param Soil Test Card or Leaf Photo (Camera / Offline IndexedDB Queue)
           │
           ▼
[2] FASTAPI INGESTION & SECURITY LAYER (backend/app/main.py — 15 Routers under /api)
    ├── Auth & Bounds: Verifies X-Device-Token / X-Field-Token, farm/field ownership,
    │                  timestamp window (<=24h past, <=15m future), SHA-256 deduplication
    ├── Unit Normalizer (unit_normalizer.py): Converts localized units to canonical SI
    └── Storage (SQLAlchemy / SQLite / PostgreSQL + Alembic): Devices, Fields, Telemetry, Scans
           │
           ▼
[3] PROVENANCE BRIDGE & ENRICHMENT (telemetry_to_intelligence.py, geo_service.py, weather_service.py)
    ├── Telemetry Bridge: Indexes valid measurements; keeps missing NPK as UNAVAILABLE
    ├── Geo Resolution: Maps (lat, lon) or State/District -> 36 States/UTs, 186 Districts, 15 ICAR ACZs
    └── Live Weather: Queries Open-Meteo API (fallback: district climatology normal + recent 7d rain)
           │
           ▼
[4] AGRIN AGRICULTURAL INTELLIGENCE ORCHESTRATOR (agrin_intelligence.py)
    ├── 4A. 12-Param Soil Health Card Engine (soil_intelligence.py): Ratings + SC-001..006 constraints
    ├── 4B. Hybrid Crop Suitability (crop_prediction.py + suitability_scorer.py + ml/predict.py):
    │       Random Forest (50%) + ICAR Rules (50%) x Missing Penalty x Hard Eligibility Gates
    ├── 4C. Irrigation & Water Balance (irrigation_intelligence.py):
    │       TAW/MAD trigger from live moisture OR ETc water balance from Open-Meteo ET0
    ├── 4D. Risk & Regenerative Engines (agricultural_risk_engine.py, regenerative_advisor.py):
    │       4 Risk Pillars + 8 Regenerative Practice Classes
    ├── 4E. Resilience & Confidence (farm_resilience.py, confidence_engine.py):
    │       5-Pillar Farm Resilience Index (prototype) decoupled from 5-Dim Confidence & DQI
    └── 4F. Explainability & What-If (nlg_explainer.py, what_if.py):
            Deterministic template NLG (zero LLM hallucination) & Before/After perturbation comparison
           │
           ▼
[5] AGRISCAN VISION & SATELLITE LAYER (disease_service.py, vision_model.py, satellite_service.py)
    ├── AgriScan: Image decode/quality check (blur/exposure/res) -> ONNX Inference -> T-scaled softmax
    └── Satellite: Copernicus Sentinel-2 / USGS Landsat STAC abstraction (honest NOT_CONNECTED if unlinked)
           │
           ▼
[6] REACT 19 FARMER DASHBOARD (frontend/ — EN / HI / MR i18n & Simple/Advanced UX)
    ├── Unified Report + Animated Recharts (ReportCharts.jsx)
    ├── AgriSense Live Monitor (SSE + polling) & Field Workspace (timeline, events, irrigation)
    └── Crop Explorer (65+ crops), 3-Season Planner, Soil Health, AgriScan (offline WASM), AgriLedger
```

### Detailed Step-by-Step Pipeline Execution
1. **Hardware Boot & Safety Gate (`firmware/src/diagnostics/hardware_bringup.cpp`)**: On startup, ESP32 sets `GPIO 27` (`RS485 DE/RE`) `LOW` via an external $10\text{ k}\Omega$ pull-down, scans `I2C` (`0x48` for ADS1115) and `1-Wire` (`GPIO 4`), and **locks all analog acquisition channels** (`AWAITING_VOLTAGE_VERIFICATION`) until explicitly unlocked after bench multimeter safety verification.
2. **Telemetry Serialization & Offline Recovery (`telemetry_serializer.cpp`, `telemetry_buffer.cpp`)**: Valid sensor readings carry raw values, calibrated SI values, `quality` (`GOOD`, `INVALID`, `MISSING`), and `data_source` (`SENSOR_MEASURED` or `SYNTHETIC`). If Wi-Fi drops, packets append to LittleFS `/telemetry_queue.dat` and drain FIFO upon reconnection.
3. **API Validation & Deduplication (`backend/app/models/iot_schemas.py`, `iot_service.py`)**: FastAPI checks `X-Device-Token`, rejects mixed `SENSOR_MEASURED` + `SYNTHETIC` batches, enforces plausibility bounds, rejects stale ($>24\text{ h}$) or future ($>15\text{ min}$) timestamps, and computes a deterministic SHA-256 packet hash over `(device_id, timestamp, sequence_number)`.
4. **Orchestration (`run_full_agricultural_intelligence` & `run_intelligence_from_telemetry`)**: When analyzing a farm or live device telemetry, missing NPK readings are **flagged `UNAVAILABLE` in the user-facing provenance report**, while `ml/predict.py` discloses any training-median imputation used internally for the 15-feature vector.
5. **Decision Support & Visual Delivery**: Results stream to `/recommendations` (interactive Recharts dashboard), `/device-monitor` (SSE live updates), `/field-workspace` (combined scans + telemetry + farmer logs + water balance), `/agriscan` (online/offline leaf screening), `/crop-explorer` (65 varieties), `/crop-planner` (3-season sequence), `/what-if` (counterfactual delta), and `/economics` (AgriLedger P&L).

---

## 3. Complete Dataset & Knowledge Base Inventory

Every dataset and structured knowledge store in AgriN has an explicit role, schema, and provenance boundary:

| Dataset / Knowledge Artifact | File Path | Records / Size | Features / Scope | Provenance & Nature | Intended Role |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Unified Multi-Crop Soil Dataset (v2.0)** | `data/processed/unified_crop_soil_dataset.csv` (+ `dataset_provenance.json`, SHA-256 `20bb5e5f...`) | **3,450 rows** (`2,760` train / `690` test) across **23 crops** (150/crop) | **15 features**: `N, P, K, S, Zn, Fe, Cu, Mn, B, ph, EC, OC, temperature, humidity, rainfall` + `label` | `VERIFIED_MULTI_SOURCE_OPEN_DATA` parameterized from GoI SHC, ICRISAT DLD, ICAR guides, FAO Ecocrop (`seed=42`) | Primary training & evaluation dataset for `ml/train.py` |
| **Legacy 7-Feature Crop Dataset Metadata** | `data/raw/dataset_metadata.json` (`generate_dataset.py` -> `crop_recommendation_synthetic.csv`) | **2,420 rows** across **22 crops** (110/crop) | **7 features**: `N, P, K, temperature, humidity, ph, rainfall` | `SYNTHETIC` (parameterized from Kaggle Atharva Ingle 2020 + ICAR/TNAU/FAO) | Historical baseline generator (does not include SHC micronutrients `S, Zn, Fe, Cu, Mn, B, OC, EC`) |
| **Synthetic Agronomic Data Engine Corpus** | `data/synthetic/generated/synthetic_agricultural_dataset.json`, `crop_observations.csv`, `data_manifest.json` | **500 rows**, **28 states**, **54 crops**, **8 scenario classes** | Full soil, seasonal climate, Faker identity, `is_synthetic: true`, anomaly tags (`NORMAL`: 466, stress/sensor faults: 34) | `SYNTHETIC` (Python Faker `en_IN` + `soil_profiles.json` + `seasonal_profiles.json`, `seed=42`) | UI testing, sensor simulation, stress & edge-case validation (**restricted from ML accuracy claims**) |
| **Expanded Indian Crop Catalogue** | `knowledge/india/expanded_crop_catalogue.json` | **65 crop varieties** across **9 categories** | Botanical names, growing seasons, optimal pH/NPK/water bounds, duration days, regional suitability | ICAR / DAC&FW / State Agricultural University (SAU) agronomic references | Powers `/crop-explorer` & 3-season rotation planner |
| **Core Crop Agronomic Requirements** | `knowledge/crop_requirements.json` | **23 crops** (aligned with ML classes) | Optimal & critical min/max pH, temp, rainfall, NPK demands, preferred soils | GoI SHC / ICAR-CICR / ICAR-IIPR / ICAR-IISS / FAO | Deterministic rule scoring & Hard Eligibility Gates (`suitability_scorer.py`) |
| **Pan-India Geo & ACZ Registry** | `knowledge/india/states_and_districts.json`, `agro_climatic_zones.json`, `national_crop_calendar.json` | **28 States + 8 UTs**, **186 Districts**, **15 ICAR ACZs** | District centroids `(lat, lon)`, annual rainfall, temp/humidity defaults, state crop calendars | Survey of India / Planning Commission / ICAR ACZ & IMD normals | Spatial lookup, season gating & weather fallback |
| **Soil Health Standards** | `knowledge/soil_health_standards.json` (`v2.1.0`) | **12 parameters** + **6 constraint rules (`SC-001`..`SC-006`)** | Critical limits, Low/Medium/High bands, analytical lab methods, remedies | GoI DAC&FW SHC (2015), ICAR-IISS, CSSRI Karnal, ICAR-NBSS&LUP | Soil Health Card scoring & constraint remediation |
| **Regenerative Practices Knowledge Base** | `knowledge/regenerative/practices.json` | **8 practice classes** | Triggers, practice actions, expected benefits, limitations | ICAR / CRIDA / FAO Conservation Agriculture guidelines | `regenerative_advisor.py` recommendations |
| **AgriScan Vision Training Corpus** | `mohanty/PlantVillage` (HF rev `9e975998...`) | Pilot subset: **659 train / 157 val / 272 test** (**1,088 images**, 3 crops, 17 conditions) | RGB leaf images (`224×224` input); deduplicated via SHA-256 + `imagehash.phash` & `StratifiedGroupKFold` | `CC-BY-SA-3.0` (Official color train/test holdout retained) | Training & calibrating `MobileNetV3-Large` (crop) & `EfficientNet-B0` (disease) |
| **AgriScan Field Evaluation Corpus** | `geraldmc/plantdoc-full` (HF rev `bd2f049c...`) | **111 crop** & **101 disease** mapped test rows (+ 125/135 out-of-scope check) | In-the-wild field leaf photographs (`split=test`), screened against PlantVillage duplicates | `CC BY 4.0` (per HuggingFace repository metadata) | External out-of-distribution generalization & rejection benchmark |

---

## 4. Every Formula Used in AgriN (By Subsystem)

### 4.1 Embedded IoT & Sensor Physics (`firmware/`)

| # | Formula Name & Purpose | Exact Equation & Constants Used in Code | Code Location | Literature / Standard Reference |
| :-: | :--- | :--- | :--- | :--- |
| **1** | **Capacitive Moisture Dielectric Calibration** | $$\text{VWC}\% = \text{clip}\!\left(\frac{\text{ADC}_{\text{dry}} - \text{ADC}_{\text{raw}}}{\text{ADC}_{\text{dry}} - \text{ADC}_{\text{wet}}} \times 100,\ 0.0,\ 100.0\right)$$ <br> Defaults (lab-overridable): $\text{ADC}_{\text{dry}} = 2850.0$, $\text{ADC}_{\text{wet}} = 1350.0$. Guard: $|\text{ADC}_{\text{dry}} - \text{ADC}_{\text{wet}}| \ge 1.0$. Hardware fault reject if $\text{ADC}_{\text{filtered}} < 100$ or $> 32500$. | `firmware/include/calibration.h` (`rawToSoilMoisture`), `moisture_sensor.cpp` | Capacitive fringing-field dielectric permittivity principle ($\varepsilon_r$ water $\approx 80$ vs dry soil $\approx 3\text{–}5$); Topp et al. (1980), *Water Resources Research* |
| **2** | **Capacitive ADC Noise Filter (EMA)** | $$y_t = \alpha x_t + (1 - \alpha) y_{t-1}, \quad \alpha = 0.30$$ | `firmware/src/sensors/moisture_sensor.cpp` | Exponentially Weighted Moving Average discrete first-order IIR low-pass filter (Oppenheim & Schafer) |
| **3** | **pH Nernst Temperature-Compensated Equation** | $$T_K = 273.15 + \text{clip}(T_{\text{soil}}, 0.0, 60.0), \quad f_T = \frac{T_K}{298.15}$$ $$S_{\text{acid}} = \frac{7.00 - 4.01}{V_{\text{pH7}} - V_{\text{pH4}}} \cdot f_T, \quad S_{\text{alk}} = \frac{10.00 - 7.00}{V_{\text{pH10}} - V_{\text{pH7}}} \cdot f_T$$ $$\text{pH} = \text{clip}\!\big(7.00 + (V - V_{\text{pH7}}) \cdot S,\ 3.0,\ 10.0\big)$$ <br> Zero-div guard: $|V_{\text{pH7}} - V_{\text{pH4}}| \ge 0.05\text{ V}$. Fault reject: $V < 0.10\text{ V}$ or $> 3.25\text{ V}$. | `firmware/include/calibration.h` (`voltageToPh`), `ph_sensor.cpp` | **Nernst Equation** ($E = E_0 - \frac{2.303 RT}{F}\text{pH}$; $-59.16\text{ mV/pH}$ at $298.15\text{ K}$); IUPAC / NIST Traceable Buffer Calibration (4.01, 7.00, 10.00) |
| **4** | **ADS1115 ADC Voltage Conversion** | $$V = \text{ADC}_{\text{int16}} \times 0.0001875\text{ V}$$ <br> Gain `GAIN_TWOTHIRDS` ($\pm 6.144\text{ V}$ FSR, $16$-bit signed $\implies 187.5\ \mu\text{V}/\text{LSB}$). Fallback internal ADC: $( \text{raw} / 4095.0 ) \times 3.3\text{ V}$. | `ph_sensor.cpp`, `ec_sensor.cpp` | Texas Instruments **ADS1115 Datasheet (SBAS444D)** |
| **5** | **Soil EC Temperature Normalization to $25^\circ\text{C}$** | $$\text{EC}_{\text{raw}} = \left(\frac{V}{V_{1413}}\right) \times 1.413\text{ dS/m}$$ $$\text{EC}_{25} = \text{clip}\!\left(\frac{\text{EC}_{\text{raw}}}{\max(0.1,\ 1 + \alpha (\text{clip}(T_{\text{soil}}, 0, 50) - 25.0))},\ 0.0,\ 20.0\right)$$ <br> Temp coefficient $\alpha = 0.02\ ^\circ\text{C}^{-1}$ ($2.0\% / ^\circ\text{C}$); $1413\ \mu\text{S/cm} = 1.413\text{ dS/m}$ KCl standard. | `firmware/include/calibration.h` (`voltageToEc`), `ec_sensor.cpp` | **USDA Salinity Laboratory Handbook No. 60 (Richards, 1954)**; **ISO 11265:1994**; **CSSRI Karnal** |
| **6** | **Modbus RTU CRC-16 Integrity Check** | Iterative bitwise polynomial division over payload bytes with initial register `0xFFFF` and reflected generator polynomial **`0xA001`** ($x^{16} + x^{15} + x^2 + 1$). | `firmware/src/sensors/npk_sensor.cpp` (`calculateCrc16`) | **Modbus over Serial Line Specification & Implementation Guide V1.02** (Modbus.org) |
| **7** | **NPK Volumetric-to-Area Mass Conversion (Firmware)** | $$\text{Nutrient}_{\text{kg/ha}} = \text{Nutrient}_{\text{mg/kg}} \times (\rho_b \times d_{\text{cm}} \times 0.1) = \text{Nutrient}_{\text{mg/kg}} \times 2.70$$ <br> Uses $\rho_b = 1.35\text{ g/cm}^3$ (typical black/alluvial soil), sampling depth $d = 20.0\text{ cm}$. | `npk_sensor.cpp`, `telemetry_to_intelligence.py` | **ICAR Soil Testing Manual (2017), Chapter 3** |
| **8** | **Battery Voltage Divider & OCV Piecewise Curve** | $$V_{\text{batt}} = V_{\text{ADC}} \times K, \quad K = \frac{R_1 + R_2}{R_2} = \frac{100\text{ k}\Omega + 100\text{ k}\Omega}{100\text{ k}\Omega} = 2.000$$ <br> Piecewise-linear interpolation across 12 Li-ion OCV anchors: `{(4.18V, 100%), (4.05V, 90%), (3.95V, 80%), (3.86V, 70%), (3.80V, 60%), (3.76V, 50%), (3.72V, 40%), (3.68V, 30%), (3.64V, 20%), (3.55V, 10%), (3.40V, 5%), (3.20V, 0%)}`. | `firmware/include/pins.h`, `calibration.h` (`batteryVoltageToPercent`), `battery_monitor.cpp` | Standard resistive voltage divider + **18650 $\text{LiCoO}_2$/NMC Open-Circuit Voltage Discharge Curve**; Espressif ADC1 eFuse calibration (`analogReadMilliVolts`) |
| **9** | **I2C Parallel Bus Pull-Up Assessment** | $$R_{\text{eff}} = \frac{R_{\text{carrier}} \times R_{\text{breakout}}}{R_{\text{carrier}} + R_{\text{breakout}}} = \frac{4.7\text{ k}\Omega \times 10.0\text{ k}\Omega}{4.7\text{ k}\Omega + 10.0\text{ k}\Omega} = 3.197\text{ k}\Omega$$ <br> Acceptable 100/400 kHz range: $2.0\text{ k}\Omega \le R_{\text{eff}} \le 4.8\text{ k}\Omega$; sink threshold $V_{IL} = 0.3 \times 3.3\text{V} = 0.99\text{V}$. | `hardware/commissioning/UNIT_01_MEASUREMENT_REGISTER.md` | **NXP UM10204 I2C-bus Specification and User Manual** (Rev. 7) |

---

### 4.2 Unit Normalization & Interoperability (`unit_normalizer.py`, `telemetry_to_intelligence.py`)

| # | Conversion / Formula | Exact Mathematical Equation | Code Location | Literature / Standard Reference |
| :-: | :--- | :--- | :--- | :--- |
| **10** | **Temperature Unit Standardization** | $$T_{^\circ\text{C}} = (T_{^\circ\text{F}} - 32) \times \frac{5}{9}, \quad T_{^\circ\text{C}} = T_{\text{K}} - 273.15$$ Plausibility bounds: $[-50.0, +65.0]^\circ\text{C}$. | `unit_normalizer.py` | **BIPM SI Brochure (9th ed.)** |
| **11** | **Electrical Conductivity Unit Standardization** | $$1\text{ dS/m} = 1\text{ mS/cm} = 1\text{ mmhos/cm} = 1000\ \mu\text{S/cm} = 0.1\text{ S/m}$$ Bounds: $[0.0, 50.0]\text{ dS/m}$. | `unit_normalizer.py` | **USDA Handbook No. 60** |
| **12** | **Soil pH Extraction Method Harmonization** | $$\text{pH}_{\text{H}_2\text{O}(1:2.5)} = \text{pH}_{0.01\text{M CaCl}_2} + 0.6 = \text{pH}_{1\text{M KCl}} + 0.9$$ Bounds: $[0.0, 14.0]$. | `unit_normalizer.py` (`normalize_soil_ph`) | **ISO 10390:2021**; **EMBRAPA Manual of Soil Analysis**; Schofield & Taylor (1955) salt-effect shift |
| **13** | **Van Bemmelen Organic Carbon / SOM Conversion** | $$\text{OC}\% = \frac{\text{SOM}\%}{1.724} = \frac{g_{\text{OC}}/\text{kg}}{10.0} = \frac{g_{\text{SOM}}/\text{dm}^3}{17.24}$$ Bounds: $[0.0, 20.0]\%$. | `unit_normalizer.py` (`normalize_organic_carbon`) | **Van Bemmelen (1890)** ($58\%\text{ C}$ in SOM $\implies 1/0.58 \approx 1.724$); **Walkley & Black (1934)**; **EMBRAPA** ($\text{g/dm}^3$) |
| **14** | **Furrow-Slice Nutrient Mass Conversion** | $1\text{ ha} \times 0.15\text{ m} \times 1330\text{ kg/m}^3 \approx 2.0 \times 10^6\text{ kg}$ soil $\implies \text{kg/ha} = \text{mg/kg} \times 2.0$; $1\text{ lb/acre} = 1.12085\text{ kg/ha}$. | `unit_normalizer.py` (`normalize_soil_nutrient`) | **Brady & Weil**, *The Nature and Properties of Soils*; **NIST Handbook 44** |
| **15** | **Land Area & Water Volume** | $1\text{ ha} = 2.47105\text{ acres} = 10{,}000\text{ m}^2$; $1\text{ m}^3 = 1{,}000\text{ L}$. | `unit_normalizer.py` | **BIPM SI** |

---

### 4.3 Soil Health Card Diagnostics (`soil_intelligence.py`)

| # | Score / Threshold Rule | Exact Equations & Thresholds | Code Location | Literature / Standard Reference |
| :-: | :--- | :--- | :--- | :--- |
| **16** | **12-Parameter GoI SHC Ratings** | **N (`kg/ha`)**: $<280$ (Low, score `50`), $280\text{–}560$ (Medium, `90`), $>560$ (High, `75`).<br>**P (`kg/ha`)**: $<10$ (`50`), $10\text{–}25$ (`95`), $>25$ (`85`).<br>**K (`kg/ha`)**: $<108$ (`55`), $108\text{–}280$ (`95`), $>280$ (`90`).<br>**pH**: $<5.5$ (`40`, `SC-002`), $5.5\text{–}6.5$ (`85`), $6.5\text{–}7.5$ (`100`), $7.5\text{–}8.5$ (`80`), $>8.5$ (`35`, `SC-003`).<br>**EC (`dS/m`)**: $\le 1.0$ (`100`), $1.0\text{–}2.0$ (`70`), $>2.0$ (`40`, `SC-004`).<br>**OC (`%`)**: $<0.50$ (`45`, `SC-001`), $0.50\text{–}0.75$ (`80`), $>0.75$ (`98`).<br>**Micronutrients (`ppm`)**: $\text{Zn} < 0.60$ (`SC-005`), $\text{B} < 0.50$ (`SC-006`), $\text{Fe} < 4.50$, $\text{Mn} < 2.00$, $\text{Cu} < 0.20$, $\text{S} < 10.0$. | `soil_intelligence.py`, `knowledge/soil_health_standards.json` | **GoI DAC&FW Soil Health Card Guidelines (2015)**; **Subbiah & Asija (1956)** ($\text{KMnO}_4$-N); **Olsen et al. (1954)** / **Bray & Kurtz (1945)** (P); **Hanway & Heidel (1952)** (K); **Walkley & Black (1934)** (OC); **Lindsay & Norvell (1978)** (DTPA micronutrients); **CSSRI Karnal** |
| **17** | **Composite Soil Health Score** | $$S_{\text{base}} = \frac{1}{m} \sum \left(\overline{S}_{\text{NPK}},\ \overline{S}_{\text{chem}},\ S_{\text{OM}}\right)$$ $$S_{\text{soil}} = \text{clip}\!\big(S_{\text{base}} - 15 n_{\text{critical}} - 8 n_{\text{high}},\ 10.0,\ 99.0\big)$$ Tiers: $\ge 80$ `OPTIMAL`, $\ge 60$ `SUB_OPTIMAL`, $\ge 40$ `DEGRADED`, $< 40$ `CRITICAL`. | `soil_intelligence.py` (`assess_soil_health`) | AgriN Soil Health Card weighted composite design benchmarked to ICAR-IISS |

---

### 4.4 Machine Learning & Hybrid Crop Suitability (`ml/`, `suitability_scorer.py`)

| # | Formula Name | Exact Equations & Constants | Code Location | Literature / Reference |
| :-: | :--- | :--- | :--- | :--- |
| **18** | **Z-Score Feature Scaling & Missing Imputation** | $$z_j = \frac{x_j - \mu_j}{\sigma_j}$$ Missing numeric features use training-distribution medians (`DEFAULT_MEDIANS` derived from unified dataset) internally while marking user provenance as `uncertain`/`UNAVAILABLE`. | `ml/train.py`, `ml/predict.py` | **Breiman (2001)** Random Forests; **scikit-learn** `StandardScaler` |
| **19** | **Agronomic Rule Weighted Score ($S_{\text{rule}}$)** | $$S_{\text{rule}} = 0.20\,S_{\text{pH}} + 0.25\,S_{\text{NPK}} + 0.15\,S_{\text{micro}} + 0.15\,S_{\text{temp}} + 0.15\,S_{\text{rain}} + 0.10\,S_{\text{context}}$$ <br> Inside tolerable non-optimal pH bounds: $S_{\text{pH}} = \max\!\big(0.15,\ 1.0 - 0.8 \cdot \frac{\text{dist}}{\text{span}}\big)$. Deficit rain without irrigation: $S_{\text{rain}} = \max\!\big(0.35,\ 0.4 + 0.4 \cdot \frac{R - R_{\text{crit}}}{R_{\text{opt\_min}} - R_{\text{crit}}}\big)$. | `suitability_scorer.py` | **FAO Framework for Land Evaluation (Soils Bulletin 32, 1976)** parametric suitability rating |
| **20** | **Hybrid Blended Suitability Score & Hard Eligibility Gates** | $$M_{\text{missing}} = \max(0.0,\ 1.0 - 0.03 \cdot n_{\text{missing\_soil}})$$ $$G_{\text{hard}} = G_{\text{season}} \times G_{\text{water}} \times G_{\text{pH}}$$ $$\text{Final Score} = \text{clip}\!\Big(100 \times \big(0.50\,P_{\text{ML}} + 0.50\,S_{\text{rule}}\big) \times M_{\text{missing}} \times G_{\text{hard}},\ 0.0,\ 100.0\Big)$$ <br> Gates: $G_{\text{season}} = 0.15$ (wrong season), $G_{\text{water}} = 0.25$ (`rice`/`banana`/`jute`/`sugarcane` below $R_{\text{crit}}$ without irrigation), $G_{\text{pH}} = 0.20$ (outside `crit_min`–`crit_max`); else `1.0`. Tiers: $\ge 75$ Highly Suitable, $\ge 55$ Suitable, $\ge 35$ Moderately Suitable, $\ge 20$ Low, $<20$ Poor. | `suitability_scorer.py` (`compute_suitability_score`) | Neuro-symbolic / Hybrid AI + Deterministic ICAR Cropping Calendar & Threshold Gates |

*(Note: `agrin_intelligence.py` line 273 contains a display label mentioning `"60% Random Forest ML + 40% ICAR Agronomic Rules"`, whereas the authoritative computation executed in `suitability_scorer.py` uses `ML_WEIGHT = 0.50` and `RULE_WEIGHT = 0.50`.)*

---

### 4.5 Irrigation & Field Water Balance (`irrigation_intelligence.py`)

| # | Formula Name | Exact Equations & Constants | Code Location | Literature / Reference |
| :-: | :--- | :--- | :--- | :--- |
| **21** | **Soil Available Water & MAD Trigger** | $$\text{TAW} = \max(1.0,\ \text{FC} - \text{PWP}), \quad \theta_{\text{RAW}} = \text{FC} - (\text{TAW} \times \text{MAD})$$ $$\text{Depletion Fraction } D = \frac{\text{FC} - \theta}{\text{TAW}}$$ <br> Texture `(FC%, PWP%)`: `clay (40, 22)`, `black (38, 20)`, `clay_loam (34, 18)`, `silt_loam (30, 12)`, `loam (26, 10)`, `red_loam (24, 9)`, `sandy_loam (18, 7)`, `sand (10, 4)`. Crop `MAD` ranges from `0.20` (Rice) and `0.35` (Banana) to `0.65` (Cotton/Sugarcane/Pigeonpea) and `0.70` (Mothbeans). | `irrigation_intelligence.py` (`compute_irrigation_advisory`) | **FAO Irrigation & Drainage Paper No. 56 (Allen et al., 1998), Table 22**; **USDA NRCS** & **ICAR Soil Physics** |
| **22** | **Sensor-Driven Net Irrigation Depth** | Assuming a $200\text{ mm}$ effective topsoil root zone ($1\%$ VWC deficit $\approx 2.0\text{ mm}$ water): $$\Delta_{\text{mm}} = 2.0 \times (\text{FC} - \theta), \quad R_{\text{eff}} = \max(0,\ 0.8 \times R_{48\text{h}})$$ $$\text{Recommended Depth (mm)} = \max(0.0,\ \Delta_{\text{mm}} - R_{\text{eff}})$$ (Minimum floor `10.0 mm` if $\theta \le \text{PWP}$). Returns explicit `UNAVAILABLE` if $\theta$ is absent or `INVALID`/`MISSING`. | `irrigation_intelligence.py` (`compute_irrigation_advisory`) | **FAO-56 Root-Zone Water Deficit** & **Open-Meteo NWP 48h Rain Discount** |
| **23** | **Forecast Field Water Balance (v3 Workspace)** | $$\text{ET}_c = K_c \cdot \text{ET}_0, \quad R_{\text{eff}} = R_{\text{forecast}} \cdot f_{\text{eff}}$$ $$\text{Replenishment} = \max(0,\ \text{ET}_c - R_{\text{eff}}), \quad \text{Gross (mm)} = \frac{\text{Replenishment}}{\eta_{\text{app}}}$$ $$\text{Volume (L)} = \text{Gross (mm)} \times A_{\text{ha}} \times 10{,}000$$ Triggered when $\theta \le \text{PWP} + 0.5(\text{FC} - \text{PWP})$ and $\text{Replenishment} > 0$. | `irrigation_intelligence.py` (`calculate_field_water_balance`) | **FAO-56 Penman-Monteith Crop Evapotranspiration** (`https://www.fao.org/4/x0490e/x0490e00.htm`) & **Open-Meteo API** |

---

### 4.6 Farm Resilience Index (`farm_resilience.py`)

| # | Formula Name | Exact Equations & Constants | Code Location | Literature / Reference |
| :-: | :--- | :--- | :--- | :--- |
| **24** | **AgriN Farm Resilience Index — prototype** | $$\text{FRI} = 0.25\,C_{\text{soil}} + 0.25\,C_{\text{water}} + 0.20\,C_{\text{climate}} + 0.15\,C_{\text{diversity}} + 0.15\,C_{\text{suitability}}$$ <br> Sub-models:<br>- **$C_{\text{soil}}$**: `soil_profile["score"]`.<br>- **$C_{\text{water}}$**: Assured irrigation `85`, partial `65`, rainfed ($\ge 1000\text{ mm} \to 75$; $\ge 600\text{ mm} \to 60$; $<600\text{ mm} \to 40$).<br>- **$C_{\text{climate}}$**: $\text{clip}(90 - \sum\text{penalties}, 20, 95)$ where penalties add $+25$ ($T>40^\circ\text{C}$), $+20$ ($T<10^\circ\text{C}$), $+15$ ($\text{RH}>85\%$), $+15$ ($\text{RH}<30\%$).<br>- **$C_{\text{diversity}}$**: $\text{clip}(50 + 25\cdot\mathbb{I}_{\text{intercrop}} + 20\cdot\mathbb{I}_{\text{legume\_rot}} + 15\cdot\mathbb{I}_{\text{pulse\_crop}},\ 30,\ 95)$.<br> Tiers: $\ge 80$ `HIGH_RESILIENCE`, $\ge 60$ `MODERATE_RESILIENCE`, $\ge 40$ `VULNERABLE`, $<40$ `HIGHLY_VULNERABLE`. | `farm_resilience.py` (`calculate_farm_resilience`) | Conceptual multi-pillar framework inspired by **FAO SHARP** & **Cabell & Oelofse (2012)** (*Ecology & Society*) — explicitly branded `prototype` awaiting multi-year ARS validation |

---

### 4.7 Data Confidence & Data Quality (`confidence_engine.py`)

| # | Formula Name | Exact Equations & Constants | Code Location | Literature / Reference |
| :-: | :--- | :--- | :--- | :--- |
| **25** | **5-Dimension Data Confidence Score** | $$\text{Conf} = \text{clip}\!\Big(0.30\,C_{\text{comp}} + 0.20\,C_{\text{fresh}} + 0.20\,C_{\text{geo}} + 0.15\,C_{\text{model}} + 0.15\,C_{\text{rules}},\ 0.05,\ 0.99\Big)$$ <br> - **$C_{\text{comp}}$**: Present fraction of 12 core keys (`N, P, K, pH, EC, OC, temperature, humidity, rainfall, season, state, district`).<br>- **$C_{\text{fresh}}$**: $\le 1\text{d} \to 1.0$; $\le 30\text{d} \to 0.90$; $\le 180\text{d} \to 0.75$; $\le 365\text{d} \to 0.60$; $>365\text{d} \to 0.40$; `None` $\to 0.70$.<br>- **$C_{\text{geo}}$**: `PARCEL`/`GPS` `1.0`, `VILLAGE` `0.90`, `SUB_DISTRICT` `0.80`, `DISTRICT` `0.70`, `STATE` `0.45`, `NATIONAL` `0.30`.<br> Levels: $\ge 0.75$ `HIGH`, $\ge 0.50$ `MEDIUM`, $\ge 0.30$ `LOW`, $<0.30$ `INSUFFICIENT`. | `confidence_engine.py` (`compute_confidence`) | Multi-dimensional Data Uncertainty & Provenance Accounting |
| **26** | **Independent Data Quality Index (DQI)** | $$Q_{\text{comp}} = 0.50\,\frac{n_{\text{soil}}}{6} + 0.30\,\frac{n_{\text{weather}}}{3} + 0.20\,\frac{n_{\text{farm}}}{5}$$ $$\text{DQI} = 0.35\,Q_{\text{comp}} + 0.25\,Q_{\text{fresh}} + 0.20\,Q_{\text{geo}} + 0.20\,Q_{\text{source}}$$ <br> ($Q_{\text{fresh}} \in \{0.90\text{ live}, 0.55\text{ climatology}\}$; $Q_{\text{source}} \in \{0.85\text{ lab/sensor}, 0.50\text{ default}\}$; $\ge 0.70$ `HIGH`, $\ge 0.45$ `MEDIUM`). | `confidence_engine.py` (`assess_data_quality`) | Orthogonal Data Quality Dimension Modeling |

---

### 4.8 Geospatial, Satellite Remote Sensing & Computer Vision (`geo_service.py`, `satellite_service.py`, `ml/vision/`, `vision_model.py`)

| # | Formula Name | Exact Equations & Constants | Code Location | Literature / Reference |
| :-: | :--- | :--- | :--- | :--- |
| **27** | **Nearest District Coordinate Distance** | $$d = \sqrt{(\text{lat} - \text{lat}_i)^2 + (\text{lon} - \text{lon}_i)^2}$$ (Euclidean planar approximation across regional district centroids). | `geo_service.py` (`find_nearest_district`) | Planar coordinate proximity over WGS84 (`EPSG:4326`) district centroids |
| **28** | **Multi-Spectral Vegetation & Moisture Indices** | $$\text{NDVI} = \frac{\text{NIR} - \text{Red}}{\text{NIR} + \text{Red}} = \frac{B08 - B04}{B08 + B04}$$ $$\text{NDMI} / \text{NDWI} = \frac{\text{NIR} - \text{SWIR}}{\text{NIR} + \text{SWIR}} = \frac{B08 - B11}{B08 + B11}$$ $$\text{EVI} = 2.5 \times \frac{B08 - B04}{B08 + 6\,B04 - 7.5\,B02 + 1}$$ $$\text{SAVI} = \frac{B08 - B04}{B08 + B04 + L}(1 + L),\quad L = 0.5$$ | `satellite_service.py`, `docs/SATELLITE_INTELLIGENCE_ARCHITECTURE.md` | **Rouse et al. (1974)** (NDVI); **Gao (1996)** *Remote Sens. Environ.* (NDWI/NDMI); **Huete et al. (2002)** (EVI); **Huete (1988)** (SAVI); **ESA Sentinel-2 L2A MSI Handbook** |
| **29** | **AgriScan Image Quality Blur Check (2D Laplacian)** | Downsampled grayscale ($256\times 256$): $$\nabla^2 I(x,y) = I(x,y-1) + I(x,y+1) + I(x-1,y) + I(x+1,y) - 4I(x,y)$$ Flagged `POSSIBLE_BLUR` if $\text{Var}(\nabla^2 I) < 18$; `POOR_EXPOSURE` if $\mu_I < 28$ or $> 230$; `LOW_RESOLUTION` if $\min(W, H) < 160$. | `vision_model.py` (`image_quality`) | **Pech-Pacheco et al. (2000)** Variance of Laplacian focus measure |
| **30** | **AgriScan Inverse-Square-Root Class Weighting** | $$w_c = \frac{1}{\sqrt{N_c}}$$ Prevents majority classes from dominating cross-entropy loss while avoiding extreme upweighting noise. | `ml/vision/train.py` | Balanced class-frequency weighting in imbalanced visual classification |
| **31** | **ImageNet Channel Normalization & Temperature-Scaled Softmax** | $$\tilde{x}_{c} = \frac{x_c / 255 - \mu_c}{\sigma_c}, \quad \mu=(0.485, 0.456, 0.406),\ \sigma=(0.229, 0.224, 0.225)$$ $$\hat{p}_k = \frac{\exp(z_k / T)}{\sum_j \exp(z_j / T)}, \quad T \in [0.05, 20.0]\text{ fitted via L-BFGS}$$ | `ml/vision/train.py`, `vision_model.py` | **Guo et al. (2017)** *On Calibration of Modern Neural Networks* (ICML); **Howard et al. (2019)** (MobileNetV3); **Tan & Le (2019)** (EfficientNet) |
| **32** | **Expected Calibration Error (ECE)** | $$\text{ECE} = \sum_{b=1}^{15} \frac{|B_b|}{n}\,\left|\text{acc}(B_b) - \text{conf}(B_b)\right|$$ Computed over $15$ quantile-ordered confidence chunks on validation/test logits. | `ml/vision/train.py` (`metrics`) | **Naeini et al. (2015)** / **Guo et al. (2017)** |

---

### 4.9 Farm Economics (`routes_farmer_economics.py`)

| # | Formula Name | Exact Equations | Code Location |
| :-: | :--- | :--- | :--- |
| **33** | **AgriLedger Seasonal P&L** | $$\text{Net Profit} = \sum \text{Sales} - \sum \text{Expenses}, \quad \text{Margin}\% = \frac{\text{Net Profit}}{\text{Total Revenue}} \times 100$$ $$\text{Cost per Hectare} = \frac{\text{Total Expenses}}{2.4\text{ ha}}$$ *(Normalized to $2.4\text{ ha}$ default plot reference in `get_farm_pnl`).* | `routes_farmer_economics.py` (`get_farm_pnl`) |

---

## 5. Complete Literature & Technical Standards Bibliography

### Agronomic, Soil & Hydrological References
1. **Department of Agriculture & Farmers Welfare (DAC&FW), Ministry of Agriculture, Govt. of India.** (2015). *Soil Health Card (SHC) Scheme — Testing Protocols & Rating Grids for 12 Soil Parameters*. [https://soilhealth.dac.gov.in/](https://soilhealth.dac.gov.in/)
2. **Subbiah, B. V., & Asija, G. L.** (1956). A rapid procedure for the estimation of available nitrogen in soils. *Current Science*, 25(8), 259–260. *(Alkaline permanganate N method).*
3. **Olsen, S. R., Cole, C. V., Watanabe, F. S., & Dean, L. A.** (1954). *Estimation of available phosphorus in soils by extraction with sodium bicarbonate*. USDA Circular 939; & **Bray, R. H., & Kurtz, L. T.** (1945). *Soil Science*, 59(1), 39–46.
4. **Hanway, J. J., & Heidel, H.** (1952). Soil analysis methods as used in Iowa State College Soil Testing Laboratory. *Iowa Agriculture*, 57, 1–31. *(Neutral 1N $\text{NH}_4\text{OAc}$ extractable K).*
5. **Walkley, A., & Black, I. A.** (1934). An examination of the Degtjareff method for determining soil organic matter, and a proposed modification of the chromic acid titration method. *Soil Science*, 37(1), 29–38.
6. **Van Bemmelen, J. M.** (1890). Über die Bestimmung des Wassers, des Humus, des Schwefels, der in den colloïdalen Silikaten gebundenen Kieselsäure, des Mangans u. s. w. im Ackerboden. *Die Landwirthschaftlichen Versuchs-Stationen*, 37, 279–290. *(1.724 SOM/OC conversion factor).*
7. **Lindsay, W. L., & Norvell, W. A.** (1978). Development of a DTPA soil test for zinc, iron, manganese, and copper. *Soil Science Society of America Journal*, 42(3), 421–428.
8. **Indian Council of Agricultural Research (ICAR) — Inst. of Soil Science (IISS), NBSS&LUP, CICR, IIPR, CRIDA & VNMKV.** *Soil Testing in India Manual (2017)*, *Handbook of Agriculture*, & *Crop Production Guidelines (2015–2023)*. [https://nbsslup.icar.gov.in/](https://nbsslup.icar.gov.in/) · [https://kvk.icar.gov.in/](https://kvk.icar.gov.in/)
9. **Central Soil Salinity Research Institute (CSSRI), Karnal.** *Diagnosis and Management of Saline and Alkali Soils*. *(Thresholds: $\text{EC}_e > 2.0\text{ dS/m}$, $\text{pH} > 8.5$).*
10. **Allen, R. G., Pereira, L. S., Raes, D., & Smith, M.** (1998). *Crop evapotranspiration — Guidelines for computing crop water requirements* (FAO Irrigation and Drainage Paper No. 56, Table 22 MAD factors). Food and Agriculture Organization of the United Nations. [https://www.fao.org/4/x0490e/x0490e00.htm](https://www.fao.org/4/x0490e/x0490e00.htm)
11. **Food and Agriculture Organization (FAO).** *EcoCrop Database & Framework for Land Evaluation (Soils Bulletin 32)*. [https://www.fao.org/land-water/databases-and-software/crop-information/en/](https://www.fao.org/land-water/databases-and-software/crop-information/en/)
12. **ICRISAT.** *District Level Database (DLD / VDSA)*. [https://data.icrisat.org/district-level-data/](https://data.icrisat.org/district-level-data/) · **GoI OGD Portal:** [https://www.data.gov.in/sector/agriculture](https://www.data.gov.in/sector/agriculture)
13. **Richards, L. A. (Ed.).** (1954). *Diagnosis and Improvement of Saline and Alkali Soils* (USDA Agriculture Handbook No. 60).
14. **ISO Standards:** **ISO 10390** (Soil Quality — Determination of pH in $\text{H}_2\text{O}$, $\text{CaCl}_2$, $\text{KCl}$), **ISO 11265** (Specific Electrical Conductivity), **ISO/IEC 17025** (Testing and Calibration Laboratories).
15. **Cabell, J. F., & Oelofse, M.** (2012). An indicator framework for assessing agroecosystem resilience. *Ecology and Society*, 17(1), 18. *(Conceptual inspiration for Farm Resilience Index prototype).*
16. **University of Minnesota Extension & University of Delaware Cooperative Extension.** *Early Blight, Late Blight, and Northern Corn Leaf Blight Extension Management Guides* (`crop_health_references.py`).

### Machine Learning, Computer Vision & Remote Sensing References
17. **Breiman, L.** (2001). Random Forests. *Machine Learning*, 45(1), 5–32.
18. **Howard, A., et al.** (2019). Searching for MobileNetV3. *Proceedings of the IEEE/CVF International Conference on Computer Vision (ICCV)*, 1314–1324.
19. **Tan, M., & Le, Q. V.** (2019). EfficientNet: Rethinking model scaling for convolutional neural networks. *International Conference on Machine Learning (ICML)*, 6105–6114.
20. **Guo, C., Pleiss, G., Sun, Y., & Weinberger, K. Q.** (2017). On calibration of modern neural networks. *International Conference on Machine Learning (ICML)*, 1321–1330. *(Temperature scaling & ECE).*
21. **Pech-Pacheco, J. L., et al.** (2000). Diatom autofocusing in brightfield microscopy: a comparative study. *ICPR*. *(Variance of Laplacian blur detection).*
22. **Mohanty, S. P., Hughes, D. P., & Salathé, M.** (2016). Using deep learning for image-based plant disease detection. *Frontiers in Plant Science*, 7, 1419 (`mohanty/PlantVillage`).
23. **Singh, D., et al.** (2020). PlantDoc: A dataset for visual plant disease detection. *Proceedings of the 7th ACM IKDD CoDS and 25th COMAD*, 249–253 (`geraldmc/plantdoc-full`).
24. **Rouse, J. W., Haas, R. H., Schell, J. A., & Deering, D. W.** (1974). Monitoring vegetation systems in the Great Plains with ERTS. *NASA Special Publication*, 351, 309 (NDVI).
25. **Gao, B. C.** (1996). NDWI — A normalized difference water index for remote sensing of vegetation liquid water from space. *Remote Sensing of Environment*, 58(3), 257–266.
26. **Huete, A., Didan, K., Miura, T., Rodriguez, E. P., Gao, X., & Ferreira, L. G.** (2002). Overview of the radiometric and biophysical performance of the MODIS vegetation indices. *Remote Sensing of Environment*, 83(1–2), 195–213 (EVI) & **Huete, A. R.** (1988), *Remote Sens. Environ.*, 25(3), 295–309 (SAVI).
27. **Open-Meteo Weather API.** *Open-Source Weather Forecast API (NOAA/ECMWF Blend)*. [https://open-meteo.com/en/docs](https://open-meteo.com/en/docs)

### Embedded Hardware & Communication Protocol References
28. **Topp, G. C., Davis, J. L., & Annan, A. P.** (1980). Electromagnetic determination of soil water content: Measurements in coaxial transmission lines. *Water Resources Research*, 16(3), 574–582.
29. **Texas Instruments.** *ADS111x Ultra-Small, Low-Power, I2C-Compatible, 860-SPS, 16-Bit ADCs* (SBAS444D).
30. **Analog Devices / Maxim Integrated.** *DS18B20 Programmable Resolution 1-Wire Digital Thermometer Datasheet* & *MAX3485 3.3V-Powered, 10Mbps Half-Duplex RS-485 Transceiver Datasheet*.
31. **Espressif Systems.** *ESP32 Technical Reference Manual & ESP32-WROOM-32 Datasheet*.
32. **NXP Semiconductors.** *UM10204 I2C-bus Specification and User Manual (Rev. 7)*.
33. **Modbus Organization.** *Modbus over Serial Line Specification and Implementation Guide V1.02*.
