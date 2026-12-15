# 📊 AgriN — Formal Data Confidence, Quality & Provenance Framework

> **Module:** `backend/app/services/confidence_engine.py` (`compute_confidence`, `assess_data_quality`)  
> **Document Version:** 2.0.0  
> **Status:** Active Standard across all AgriN Intelligence, IoT & Vision endpoints  
> **See Also:** [Complete Technical & Scientific Reference](COMPLETE_TECHNICAL_AND_SCIENTIFIC_REFERENCE.md#47-data-confidence--data-quality-confidence_enginepy)

---

## 1. Motivation & Non-Fabrication Principle

In agricultural AI, presenting statistical probabilities without input uncertainty is unsafe: a crop probability derived when pH, organic carbon, and rainfall are missing represents high epistemic uncertainty, not high agronomic certainty.

AgriN enforces two strict invariants:
1. **Deterministic Confidence Accounting**: Every confidence score is computed deterministically from input completeness, observation age, spatial resolution, model score, and rule coverage — never randomized or hardcoded.
2. **Orthogonal Separation**: **Data Confidence** (`confidence_engine.py`) and **Agricultural Resilience** (`farm_resilience.py`) are computed and surfaced independently so missing lab measurements never mimic poor soil fertility.

---

## 2. Mathematical Formulations (`confidence_engine.py`)

### 2.1 Five-Dimension Data Confidence Score (`compute_confidence`)

$$\text{Confidence} = \text{clip}\!\Big(0.30\,C_{\text{comp}} + 0.20\,C_{\text{fresh}} + 0.20\,C_{\text{geo}} + 0.15\,C_{\text{model}} + 0.15\,C_{\text{rules}},\ 0.05,\ 0.99\Big)$$

| Dimension | Weight | Exact Scoring Rule in `confidence_engine.py` |
| :--- | :---: | :--- |
| **Completeness ($C_{\text{comp}}$)** | `0.30` | Fraction present across 12 core keys: `N`, `P`, `K`, `pH`/`ph`, `EC`/`ec`, `OC`/`organic_carbon`, `temperature`, `humidity`, `rainfall`, `season`, `state`, `district`. |
| **Freshness ($C_{\text{fresh}}$)** | `0.20` | $\le 1\text{d} \to 1.00$ (`REAL_TIME_TODAY`); $\le 30\text{d} \to 0.90$ (`RECENT_MONTH`); $\le 180\text{d} \to 0.75$ (`CURRENT_SEASON`); $\le 365\text{d} \to 0.60$ (`ANNUAL_PAST`); $>365\text{d} \to 0.40$ (`HISTORICAL_STALE`); omitted timestamp $\to 0.70$ (`SESSION_ASSUMED`). |
| **Geographic Precision ($C_{\text{geo}}$)** | `0.20` | `PARCEL`/`GPS`: `1.00` · `VILLAGE`: `0.90` · `SUB_DISTRICT`: `0.80` · `DISTRICT`: `0.70` · `STATE`: `0.45` · `NATIONAL`: `0.30` (default fallback: `0.65`). |
| **Model Confidence ($C_{\text{model}}$)** | `0.15` | Clamped top predicted probability $\text{clip}(p_{\text{ML}}, 0.0, 1.0)$, or `0.50` neutral baseline when ML is not invoked. |
| **Rule Coverage ($C_{\text{rules}}$)** | `0.15` | $\text{clip}(n_{\text{rules\_evaluated}} / n_{\text{rules\_applicable}}, 0.0, 1.0)$, or `0.50` if $n_{\text{rules\_applicable}} = 0$. |

- **Categorical Confidence Levels:**
  - `HIGH`: $\ge 0.75$
  - `MEDIUM`: $0.50 \le \text{score} < 0.75$
  - `LOW`: $0.30 \le \text{score} < 0.50$
  - `INSUFFICIENT`: $< 0.30$

---

### 2.2 Independent Data Quality Index (`assess_data_quality`)

Separately evaluates input provenance and completeness without using ML prediction probabilities:

$$Q_{\text{comp}} = 0.50\,\frac{n_{\text{soil}}}{6} + 0.30\,\frac{n_{\text{weather}}}{3} + 0.20\,\frac{n_{\text{farm}}}{5}$$
$$\text{Data Quality Score} = 0.35\,Q_{\text{comp}} + 0.25\,Q_{\text{fresh}} + 0.20\,Q_{\text{geo}} + 0.20\,Q_{\text{source}}$$

Where:
- **$Q_{\text{fresh}}$**: `0.90` if live weather API telemetry (`is_live_data=True`), `0.55` if climatological normal fallback.
- **$Q_{\text{geo}}$**: `PARCEL`: `1.00`, `VILLAGE`: `0.85`, `SUB_DISTRICT`: `0.75`, `DISTRICT`: `0.60`, `STATE`: `0.35`.
- **$Q_{\text{source}}$**: `0.85` when laboratory/sensor soil readings are supplied, `0.50` when baseline benchmarks are used.
- **Ratings:** `HIGH` ($\ge 0.70$), `MEDIUM` ($\ge 0.45$), `LOW` ($< 0.45$).

---

## 3. Canonical Data Provenance Tags (`DataSource`)

Used across IoT telemetry (`iot_schemas.py`), intelligence bridge (`telemetry_to_intelligence.py`), and field workspace (`routes_fields_v3.py`):

| Provenance Tag | Meaning & Example |
| :--- | :--- |
| **`SENSOR_MEASURED`** | Direct physical hardware sensor observation (e.g., ADS1115 moisture/pH/EC, DS18B20 temperature). |
| **`EXTERNAL_OBSERVED`** | External NWP or EO provider observation (e.g., Open-Meteo `current` / `daily` precipitation, Sentinel-2 L2A). |
| **`FARMER_ENTERED`** | Manual laboratory Soil Health Card values, irrigation logs, or field organic carbon events entered by the user. |
| **`CALCULATED`** | Deterministically derived agronomic output (e.g., FAO-56 `ETc`, net irrigation mm, FRI prototype score). |
| **`SYNTHETIC`** | Wokwi virtual ESP32 testbench or Faker + ICAR generated stress-test telemetry (never merged with real data). |
| **`UNAVAILABLE`** | Uninstalled sensor (e.g., absent RS485 NPK probe) or unlinked STAC feed — returned as explicit `null`/`UNAVAILABLE`, never fabricated as `0.0`. |

---

## 4. Standard Confidence & Missing-Data Payload

```json
{
  "confidence_score": 0.85,
  "confidence_level": "HIGH",
  "factors": {
    "completeness": 0.92,
    "freshness": 1.00,
    "geographic_precision": 0.70,
    "model_confidence": 0.84,
    "rule_coverage": 1.00
  },
  "metadata": {
    "resolution": "DISTRICT",
    "freshness_label": "REAL_TIME_TODAY",
    "missing_core_fields": ["EC"],
    "formula": "0.30*Completeness + 0.20*Freshness + 0.20*GeoPrecision + 0.15*ModelConf + 0.15*RuleCoverage"
  }
}
```
