# AgriN — Multi-Crop Suitability Model Card

> **Model Version:** `random_forest_v2` (`RandomForestClassifier`)  
> **Artifacts:** `models/crop_model_v1.joblib`, `models/scaler_v1.joblib`, `models/label_encoder_v1.joblib`, `models/model_metadata.json`  
> **Training Script:** `ml/train.py` · **Inference Wrapper:** `ml/predict.py`  
> **Vision Models:** See separate [AgriScan Vision Model Card](VISION_MODEL_CARD.md)  
> **See Also:** [Complete Technical & Scientific Reference](COMPLETE_TECHNICAL_AND_SCIENTIFIC_REFERENCE.md#44-machine-learning--hybrid-crop-suitability-ml-suitability_scorerpy)

---

## 1. Model Details & Intended Use

- **Algorithm:** `RandomForestClassifier(n_estimators=200, max_depth=20, min_samples_split=4, min_samples_leaf=2, random_state=42)` selected by highest Macro F1 across 4 benchmarked `scikit-learn` classifiers.
- **Intended Use:** Outputs calibrated multi-class crop probabilities across **23 crops**, blended (`50%` ML probability + `50%` ICAR deterministic rule score) and constrained by Hard Eligibility Gates (season, water, critical pH) inside `backend/app/services/suitability_scorer.py`.
- **Out of Scope / Not Intended For:**
  - Yield quantity guarantees or market price forecasting.
  - Standalone recommendations bypassing Hard Eligibility Gates or KVK extension validation.
  - Zero-shot prediction for cultivars outside the 23 trained classes (those rely on `knowledge/india/expanded_crop_catalogue.json` + agronomic rules).

---

## 2. Training Data, Features & Preprocessing

- **Dataset:** `data/processed/unified_crop_soil_dataset.csv` (`3,450` rows, `23` classes $\times 150$ samples/crop; `dataset_provenance.json` SHA-256 `20bb5e5f...`).
- **Train / Test Split:** Stratified `80%` train (`2,760` rows) / `20%` test (`690` rows), `seed=42`, plus 5-fold Cross-Validation on the training split.
- **15 Features (Exact Column Order):**  
  `N` (`kg/ha`), `P` (`kg/ha`), `K` (`kg/ha`), `S` (`ppm`), `Zn` (`ppm`), `Fe` (`ppm`), `Cu` (`ppm`), `Mn` (`ppm`), `B` (`ppm`), `ph` (scale), `EC` (`dS/m`), `OC` (`%`), `temperature` (`°C`), `humidity` (`%`), `rainfall` (`seasonal mm`).
- **Missing-Value Handling & Scaling:**
  - During training, `StandardScaler` ($z = (x - \mu)/\sigma$) is fitted strictly on `X_train` to prevent data leakage (used by Logistic Regression; tree ensembles consume raw SI features).
  - During inference (`ml/predict.py`), missing inputs fall back to `DEFAULT_MEDIANS` internally so `predict_proba` can run, while `suitability_scorer.py` applies a `3%` penalty per missing field and `confidence_engine.py` explicitly reports those parameters as `UNAVAILABLE` / uncertain.

---

## 3. Verified Benchmark Metrics (`models/model_metadata.json`, trained 2026-11-24)

| Model Architecture | Holdout Accuracy | Macro F1-Score | Weighted F1-Score | 5-Fold CV Mean Accuracy |
| :--- | :---: | :---: | :---: | :---: |
| **Random Forest (Selected Production)** | **`79.71%`** (`0.7971`) | **`0.7943`** | **`0.7943`** | **`0.7928 ± 0.0131`** |
| **Logistic Regression** | `78.70%` (`0.7870`) | `0.7852` | `0.7852` | `0.7877` |
| **HistGradientBoosting** | `78.55%` (`0.7855`) | `0.7831` | `0.7831` | `0.7783` |
| **Decision Tree** | `64.20%` (`0.6420`) | `0.6427` | `0.6427` | `0.6406` |

### Top Feature Importances (`models/feature_importance.json`)
`rainfall` (`0.1660`) > `K` (`0.1388`) > `N` (`0.1280`) > `humidity` (`0.1060`) > `temperature` (`0.0993`) > `P` (`0.0674`) > `ph` (`0.0470`) > `OC` (`0.0380`) > `Fe` (`0.0336`) > `EC` (`0.0323`) > `S` (`0.0302`) > `Zn` (`0.0294`) > `Cu` (`0.0281`) > `Mn` (`0.0281`) > `B` (`0.0277`).

---

## 4. Literature Basis & Limitations

1. **Statistical Basis:** Breiman, L. (2001). *Random Forests*. Machine Learning, 45(1), 5–32.
2. **Domain Distribution Limits:** Training data originates from literature-parameterized district/SHC distributions (`VERIFIED_MULTI_SOURCE_OPEN_DATA`), not multi-year randomized farm trials; microclimate topography and cultivar genetics are not modeled directly.
3. **Hybrid Guardrail Dependency:** Raw ML probabilities must never bypass `compute_suitability_score()` Hard Eligibility Gates (`0.15×` off-season, `0.25×` rainfed high-water deficit, `0.20×` critical pH breach).
