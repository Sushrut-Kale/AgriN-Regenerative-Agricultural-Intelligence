# 🛡️ Farm Resilience Index Specification — Prototype

> **Module:** `backend/app/services/farm_resilience.py` (`calculate_farm_resilience`)  
> **Route:** `POST /api/resilience/score`  
> **Classification:** `AgriN Farm Resilience Index — prototype`  
> **Status:** `IMPLEMENTED` & Verified  
> **See Also:** [Complete Technical & Scientific Reference](COMPLETE_TECHNICAL_AND_SCIENTIFIC_REFERENCE.md#46-farm-resilience-index-farm_resiliencepy)

---

## 1. Prototype Framing & Scientific Honesty

The **AgriN Farm Resilience Index — prototype** is an auditable, multi-factorial decision-support index evaluating how well a farm parcel buffers climate, water, and nutrient shocks. It is strictly decoupled from `Data Confidence` (`confidence_engine.py`) so incomplete records lower confidence rather than falsely depicting healthy soil as fragile (or vice versa).

> [!IMPORTANT]
> This index is explicitly labeled a **prototype decision-support framework** inspired by agroecosystem resilience indicators (Cabell & Oelofse, 2012; FAO SHARP), awaiting multi-year empirical validation across Agricultural Research Stations (ARS).

---

## 2. Exact Mathematical Breakdown (Verified Against `farm_resilience.py`)

$$\text{Resilience Score} = \text{round}\!\Big(0.25\,C_{\text{soil}} + 0.25\,C_{\text{water}} + 0.20\,C_{\text{climate}} + 0.15\,C_{\text{diversity}} + 0.15\,C_{\text{suitability}},\ 1\Big)$$

| Component ($C_i$) | Exact Weight ($w_i$) | Scoring Formula / Deterministic Rules in Code |
| :--- | :---: | :--- |
| **Soil Health ($C_{\text{soil}}$)** | **$0.25$** | Taken directly from `assess_soil_health()["score"]` (`10.0`–`99.0`, defaulting to `50.0` if absent). Evaluates NPK balance, pH, EC salinity, Organic Carbon, and constraint deductions. |
| **Water Context ($C_{\text{water}}$)** | **$0.25$** | Assured irrigation (`yes`/`assured`/`drip`/`canal`/`sprinkler`/`tube_well`) $\to 85.0$; partial/protective $\to 65.0$; rainfed ($\ge 1000\text{ mm} \to 75.0$; $\ge 600\text{ mm} \to 60.0$; $<600\text{ mm} \to 40.0$; unspecified $\to 50.0$). |
| **Climate Context ($C_{\text{climate}}$)** | **$0.20$** | $C_{\text{climate}} = \text{clip}(90.0 - \text{penalties},\ 20.0,\ 95.0)$, where penalties add $+25.0$ ($T > 40^\circ\text{C}$), $+20.0$ ($T < 10^\circ\text{C}$), $+15.0$ ($\text{RH} > 85\%$), $+15.0$ ($\text{RH} < 30\%$). |
| **Crop Diversity ($C_{\text{diversity}}$)** | **$0.15$** | $C_{\text{diversity}} = \text{clip}(50.0 + 25.0\,\mathbb{I}_{\text{intercrop}} + 20.0\,\mathbb{I}_{\text{legume\_rotation}} + 15.0\,\mathbb{I}_{\text{pulse\_crop}},\ 30.0,\ 95.0)$. |
| **Crop Suitability ($C_{\text{suitability}}$)** | **$0.15$** | $\text{clip}(\text{crop\_suitability\_score},\ 10.0,\ 100.0)$, defaulting to neutral `70.0` when crop score is omitted. |

### Resilience Tier Classification
- **`HIGH_RESILIENCE`**: $\text{score} \ge 80.0$
- **`MODERATE_RESILIENCE`**: $60.0 \le \text{score} < 80.0$
- **`VULNERABLE`**: $40.0 \le \text{score} < 60.0$
- **`HIGHLY_VULNERABLE`**: $\text{score} < 40.0$

*(Strengths highlight components $\ge 75.0$; Vulnerabilities flag components $< 60.0$.)*

---

## 3. Data Contract & Transparent Output

```json
{
  "index_name": "AgriN Farm Resilience Index — prototype",
  "score": 74.2,
  "resilience_tier": "MODERATE_RESILIENCE",
  "confidence": 0.88,
  "confidence_level": "HIGH",
  "components": {
    "soil_health": 82.0,
    "water_context": 75.0,
    "climate_context": 70.0,
    "crop_diversity": 65.0,
    "crop_suitability": 74.0
  },
  "weights": {
    "soil_health": 0.25,
    "water_context": 0.25,
    "climate_context": 0.20,
    "crop_diversity": 0.15,
    "crop_suitability": 0.15
  },
  "agricultural_resilience": { "score": 74.2, "strengths": ["Soil Health", "Water Context"], "vulnerabilities": [] },
  "data_confidence": { "score": 0.88, "confidence_level": "HIGH", "missing_fields": [] }
}
```

---

## 4. Literature & Verification

- **Conceptual Reference:** Cabell, J. F., & Oelofse, M. (2012). An indicator framework for assessing agroecosystem resilience. *Ecology and Society*, 17(1), 18; FAO *SHARP* (Self-evaluation and Holistic Assessment of climate Resilience of farmers and Pastoralists).
- **Automated Verification:** `tests/test_track4_evolution.py::test_farm_resilience_index_breakdown` and `tests/test_e2e_intelligence.py` verify the weighted sum `0.25/0.25/0.20/0.15/0.15`, sub-assessments, and orthogonal separation from Data Confidence.
