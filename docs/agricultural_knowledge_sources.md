# AgriN — Agricultural, Scientific & Engineering Knowledge Sources

> **Document Version:** 3.0  
> **Scope:** Complete literature, institutional standards, and empirical datasets underpinning AgriN agronomic rules, soil formulas, hydrology, machine learning, remote sensing, plant pathology, and IoT hardware design.  
> **See Also:** [Complete Technical & Scientific Reference](COMPLETE_TECHNICAL_AND_SCIENTIFIC_REFERENCE.md)

---

## 1. Agronomic, Soil & Hydrological Standards

1. **Government of India — Soil Health Card (SHC) Scheme (DAC&FW, 2015)**
   - **URL:** [https://soilhealth.dac.gov.in/](https://soilhealth.dac.gov.in/)
   - **Usage:** National 12-parameter laboratory testing standards and Low/Medium/High critical grids for `N, P, K, S, Zn, Fe, Cu, Mn, B, pH, EC, OC` (`knowledge/soil_health_standards.json`).
2. **Primary Soil Analytical Methods Literature**
   - **Nitrogen:** Subbiah, B. V., & Asija, G. L. (1956). Alkaline permanganate oxidizable N estimation. *Current Science*, 25(8), 259–260.
   - **Phosphorus:** Olsen, S. R., et al. (1954). *USDA Circular 939* (neutral/alkaline soils); Bray, R. H., & Kurtz, L. T. (1945). *Soil Science*, 59(1), 39–46 (acid soils).
   - **Potassium:** Hanway, J. J., & Heidel, H. (1952). Neutral 1N ammonium acetate extraction. *Iowa Agriculture*, 57, 1–31.
   - **Organic Carbon & SOM:** Walkley, A., & Black, I. A. (1934). Chromic acid titration method. *Soil Science*, 37(1), 29–38; Van Bemmelen, J. M. (1890), *Die Landwirthschaftlichen Versuchs-Stationen*, 37, 279–290 (`SOM = 1.724 × OC`).
   - **Micronutrients (Zn, Fe, Cu, Mn):** Lindsay, W. L., & Norvell, W. A. (1978). DTPA soil test. *Soil Science Society of America Journal*, 42(3), 421–428.
   - **Salinity & Soil Physics:** Richards, L. A. (Ed.) (1954), *USDA Agriculture Handbook No. 60*; Central Soil Salinity Research Institute (CSSRI) Karnal; ISO 10390 (Soil pH conversions for $\text{H}_2\text{O}$, $\text{CaCl}_2$, $\text{KCl}$); ISO 11265 (Specific EC at $25^\circ\text{C}$).
3. **ICAR Institutes & Agricultural Universities**
   - **ICAR-IISS** (Bhopal), **ICAR-NBSS&LUP** (Nagpur), **ICAR-CICR** (Nagpur), **ICAR-IIPR** (Kanpur), **ICAR-CRIDA** (Hyderabad), **VNMKV** (Parbhani): *Soil Testing in India Manual (2017)* (including $\rho_b = 1.35\text{ g/cm}^3, d = 20\text{ cm} \implies \times 2.70$ factor), 15 Agro-Climatic Zones, soil order taxonomies, and crop suitability bounds ([https://nbsslup.icar.gov.in/](https://nbsslup.icar.gov.in/), [https://kvk.icar.gov.in/](https://kvk.icar.gov.in/)).
4. **FAO Irrigation, Crop Ecology & Resilience Frameworks**
   - **Allen, R. G., Pereira, L. S., Raes, D., & Smith, M. (1998):** *FAO Irrigation and Drainage Paper No. 56* ([https://www.fao.org/4/x0490e/x0490e00.htm](https://www.fao.org/4/x0490e/x0490e00.htm)) — Penman-Monteith $\text{ET}_c = K_c \cdot \text{ET}_0$ and Table 22 Maximum Allowable Depletion (`MAD`) thresholds (`irrigation_intelligence.py`).
   - **FAO EcoCrop & Land Evaluation:** Soils Bulletin No. 32 (1976); [https://www.fao.org/land-water/databases-and-software/crop-information/en/](https://www.fao.org/land-water/databases-and-software/crop-information/en/).
   - **Agroecosystem Resilience:** Cabell, J. F., & Oelofse, M. (2012), *Ecology and Society*, 17(1), 18; FAO SHARP framework (`farm_resilience.py` prototype).
5. **Indian Meso-Level Datasets & Weather Feeds**
   - **ICRISAT District Level Database (DLD):** [https://data.icrisat.org/district-level-data/](https://data.icrisat.org/district-level-data/)
   - **Open Government Data Portal (OGD India):** [https://www.data.gov.in/sector/agriculture](https://www.data.gov.in/sector/agriculture)
   - **Open-Meteo NWP API:** [https://open-meteo.com/en/docs](https://open-meteo.com/en/docs) (NOAA/ECMWF blend for real-time weather and $\text{ET}_0$ forecasts).

---

## 2. Parameter Provenance & Soil Health Card Rating Scale (`knowledge/soil_health_standards.json`)

| Parameter | Unit | Low / Acidic | Medium / Optimal | High / Alkaline | Critical Limit | Analytical Method & Literature Ref |
|---|---|---|---|---|---|---|
| **N** | `kg/ha` | `< 280` | `280 – 560` | `> 560` | — | Alkaline $\text{KMnO}_4$ (Subbiah & Asija, 1956) |
| **P** | `kg/ha` | `< 10` | `10 – 25` | `> 25` | — | Olsen's P (Olsen et al., 1954) / Bray & Kurtz No. 1 (1945) |
| **K** | `kg/ha` | `< 108` | `108 – 280` | `> 280` | — | Neutral 1N $\text{NH}_4\text{OAc}$ (Hanway & Heidel, 1952) |
| **S** | `ppm` | `< 10.0` | `10.0 – 20.0` | `> 20.0` | `10.0 ppm` | $0.15\%\ \text{CaCl}_2$ Extractable (DAC&FW SHC) |
| **Zn** | `ppm` | `< 0.60` | `0.60 – 1.20` | `> 1.20` | `0.60 ppm` | DTPA Extractable (Lindsay & Norvell, 1978) |
| **Fe** | `ppm` | `< 4.50` | `4.50 – 9.00` | `> 9.00` | `4.50 ppm` | DTPA Extractable (Lindsay & Norvell, 1978) |
| **Cu** | `ppm` | `< 0.20` | `0.20 – 0.40` | `> 0.40` | `0.20 ppm` | DTPA Extractable (Lindsay & Norvell, 1978) |
| **Mn** | `ppm` | `< 2.00` | `2.00 – 4.00` | `> 4.00` | `2.00 ppm` | DTPA Extractable (Lindsay & Norvell, 1978) |
| **B** | `ppm` | `< 0.50` | `0.50 – 1.00` | `> 1.00` | `0.50 ppm` | Hot-Water Soluble (ICAR-IISS) |
| **OC** | `%` | `< 0.50` | `0.50 – 0.75` | `> 0.75` | `0.50 %` | Rapid Dichromate Oxidation (Walkley & Black, 1934) |
| **EC** | `dS/m` | `< 1.0` (Normal) | `1.0 – 2.0` | `> 2.0` (Saline) | `2.0 dS/m` | 1:2 Soil-Water Suspension at $25^\circ\text{C}$ (CSSRI Karnal) |
| **pH** | scale | `< 5.5` (Hazard), `5.5–6.5` | `6.5 – 7.5` (Optimal) | `7.5–8.5`, `> 8.5` (Sodic Hazard) | `<5.5 / >8.5` | 1:2.5 Soil-Water Glass Electrode (ISO 10390) |

---

## 3. Machine Learning, Vision, Remote Sensing & Extension Sources

- **Tabular ML:** Breiman, L. (2001). *Random Forests*. Machine Learning, 45(1), 5–32; `scikit-learn`.
- **Vision Backbones & Calibration:** Howard et al. (2019), *MobileNetV3* (`ICCV`); Tan & Le (2019), *EfficientNet* (`ICML`); Guo, Pleiss, Sun, & Weinberger (2017), *On Calibration of Modern Neural Networks* (`ICML` — Temperature Scaling & ECE); Pech-Pacheco et al. (2000) (Laplacian blur variance).
- **Plant Pathology Corpora & Extension Guides:** Mohanty et al. (2016), *PlantVillage* (`CC-BY-SA-3.0`); Singh et al. (2020), *PlantDoc*; University of Minnesota Extension (Early & Late Blight) & University of Delaware Extension (Northern Corn Leaf Blight) (`crop_health_references.py`).
- **Remote Sensing Spectral Equations:** Rouse et al. (1974) (NDVI); Gao (1996) (NDWI/NDMI); Huete et al. (2002) (EVI); Huete (1988) (SAVI); ESA Copernicus Sentinel-2 MSI Level-2A BOA specification.

---

## 4. Embedded Hardware & IoT Communication Specifications

- **Soil Dielectric Physics:** Topp, G. C., Davis, J. L., & Annan, A. P. (1980). *Water Resources Research*, 16(3), 574–582.
- **Electrochemical pH:** Nernst Equation ($-59.16\text{ mV/pH}$ at $298.15\text{ K}$) & IUPAC buffer standards (4.01, 7.00, 10.00).
- **Semiconductors & Buses:** Espressif ESP32 Technical Reference Manual; Texas Instruments ADS1115 Datasheet (`SBAS444D`); Maxim DS18B20 & MAX3485 Datasheets; NXP `UM10204` I2C-bus Specification; Modbus Organization *Modbus over Serial Line V1.02* (`CRC-16` `0xA001`).

---

## 5. Missing-Threshold Integrity Policy
If a crop parameter threshold cannot be verified against official agricultural literature, it is recorded as `null` / `UNKNOWN`, emits an `uncertain` factor status with zero fabricated threshold math, and reduces advisory confidence rather than inventing numbers.
