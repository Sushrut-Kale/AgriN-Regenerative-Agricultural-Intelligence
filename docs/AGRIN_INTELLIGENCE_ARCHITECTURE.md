# 🏛️ AgriN Intelligence Architecture Specification

> **Platform:** AgriN — Regenerative Agricultural Intelligence Network (powered by AgriSense IoT)  
> **Track:** SIH Track 4 & BRICS Agricultural Cooperation  
> **Current Status:** `IMPLEMENTED` & Verified (see [SYSTEM_STATUS.md](../SYSTEM_STATUS.md) & [Complete Reference](COMPLETE_TECHNICAL_AND_SCIENTIFIC_REFERENCE.md))

---

## 1. Architectural Vision & Decoupled Pipeline

The core intelligence layer (`backend/app/services/agrin_intelligence.py`) exposes two synchronized entry points sharing one canonical evaluation pipeline:
- `run_full_agricultural_intelligence(farm_data)` — Full-farm, SHC lab, What-If, and web assessment entrypoint.
- `run_intelligence_from_telemetry(device_id, field_id, telemetry_measurements, ...)` — Direct hardware/Wokwi IoT telemetry bridge enforcing `SENSOR_MEASURED` vs `SYNTHETIC` vs `UNAVAILABLE` provenance.

```text
                  AGRIN INTELLIGENCE ORCHESTRATOR
                                │
        ┌───────────────────────┼───────────────────────┐
        ↓                       ↓                       ↓
    LOCATION                  SOIL                   WEATHER
(GeoService: 36         (SoilIntelligence /       (Open-Meteo NWP
States/UTs, 186         12-Param GoI SHC &       with Climatology
Districts, 15 ACZs)     SC-001..006 Rules)       Benchmark Fallback)
        │                       │                       │
        └───────────────────────┼───────────────────────┘
                                ↓
                          CROP CONTEXT
                   (National Crop Calendar)
                                │
        ┌───────────────────────┼───────────────────────┐
        ↓                       ↓                       ↓
 CROP SUITABILITY       IRRIGATION ENGINE         CROP HEALTH /
(50% Random Forest     (FAO-56 TAW/MAD &        AGRISCAN VISION
 + 50% ICAR Rules       ETc Water Balance)     (ONNX MobileNetV3 /
 x Hard Gates)                                 EfficientNet-B0)
        │                       │                       │
        └───────────────────────┼───────────────────────┘
                                ↓
                      REGENERATIVE ADVISOR
              (8 Classes of Sustainable Practices)
                                ↓
                   FARM RESILIENCE PROTOTYPE
              (0.25 Soil, 0.25 Water, 0.20 Climate,
               0.15 Diversity, 0.15 Suitability)
                                ↓
                 DATA CONFIDENCE & QUALITY ENGINE
             (Orthogonal 5-Dim Conf + 4-Dim DQI)
                                ↓
                   DETERMINISTIC NLG EXPLAINER
              (Zero-LLM Grounded What / Why / Basis)
```

---

## 2. Implementation Status by Component

| Subsystem Component | Module Location | Implementation Status | Notes & Evidence |
| :--- | :--- | :---: | :--- |
| **Agricultural Orchestrator** | `backend/app/services/agrin_intelligence.py` | `IMPLEMENTED` | Unified pipeline + direct IoT telemetry orchestrator |
| **Telemetry Bridge** | `backend/app/services/telemetry_to_intelligence.py` | `IMPLEMENTED` | Enforces `UNAVAILABLE` for absent NPK, Open-Meteo weather & ACZ |
| **Soil Intelligence Module** | `backend/app/services/soil_intelligence.py` | `IMPLEMENTED` | 12-parameter SHC ratings & constraints `SC-001`..`SC-006` |
| **Crop Suitability Engine** | `backend/app/services/crop_prediction.py`, `suitability_scorer.py` | `IMPLEMENTED` | `50%` Random Forest (`79.71%` acc) + `50%` ICAR Rules + Hard Gates |
| **Irrigation Intelligence** | `backend/app/services/irrigation_intelligence.py` | `IMPLEMENTED` | FAO-56 TAW/MAD trigger & `ETc = Kc * ET0` field water balance |
| **Regenerative Advisor** | `backend/app/services/regenerative_advisor.py` | `IMPLEMENTED` | 8 sustainable practice classes; honest `insufficient_data` guard |
| **Farm Resilience Index** | `backend/app/services/farm_resilience.py` | `IMPLEMENTED` | Prototype 5-pillar index (`0.25/0.25/0.20/0.15/0.15`) |
| **AgriScan Leaf Vision** | `backend/app/services/disease_service.py`, `vision_model.py` | `IMPLEMENTED` (Pilot) | ONNX runtime + SHA-256 verification + `MODEL_NOT_DEPLOYED` guardrail |
| **Satellite Intelligence** | `backend/app/services/satellite_service.py` | `ARCHITECTURE READY` | NDVI/NDMI/EVI provider interface; explicit `NOT_CONNECTED` when unlinked |
| **Data Confidence & Quality** | `backend/app/services/confidence_engine.py` | `IMPLEMENTED` | 5-dim Confidence (`0.30/0.20/0.20/0.15/0.15`) & DQI (`0.35/0.25/0.20/0.20`) |
| **Interoperability & Units** | `backend/app/services/agri_interoperability.py`, `unit_normalizer.py` | `IMPLEMENTED` | Country-neutral ADE schema (`EPSG:4326`, SI units, Van Bemmelen, ISO 10390) |

---

## 3. Service Boundaries & References

For exact mathematical equations, variables, unit conversions, dataset inventories, and primary academic citations for every subsystem listed above, consult [COMPLETE_TECHNICAL_AND_SCIENTIFIC_REFERENCE.md](COMPLETE_TECHNICAL_AND_SCIENTIFIC_REFERENCE.md).
