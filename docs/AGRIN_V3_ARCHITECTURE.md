# AgriN 3.0 architecture

AgriScan, AgriSense Live and the field workspace run inside the existing React/Vite application. They share the FastAPI process and SQLAlchemy database with the crop recommendation, farm history and BRICS features. The scikit-learn crop suitability model and the two leaf image classifiers take different inputs and serve different decisions.

```mermaid
flowchart LR
  Camera[Camera or gallery] --> Scan[AgriScan]
  Scan -->|Captured photo| Vision[FastAPI vision routes]
  Vision --> ONNX[ONNX Runtime]
  Vision -->|User saves metadata| Storage[(SQLite or PostgreSQL)]
  ESP[Wokwi or physical ESP32] -->|Authenticated telemetry| IoT[FastAPI IoT routes]
  IoT --> Storage
  Storage -->|SSE and polling| Monitor[AgriSense Live]
  Storage --> Field[Field workspace]
  Weather[Open-Meteo] --> Irrigation[Field water balance]
  Field --> Irrigation
```

## Provenance and access

Device writes and reads require the registered device token. Registration of a device attached to a protected field also requires that field's key. The field key grants access to one field and its scan records. Each browser can save the field key locally. Existing global farm and analytics endpoints retain their legacy access model and require a wider identity migration before a private multitenant deployment.

Wokwi devices emit `SYNTHETIC` readings. The field timeline labels them as simulation and irrigation uses eligible physical measurements. The scenario controls stay in the browser. User-entered field events, including organic carbon and irrigation logs, carry `FARMER_ENTERED` provenance.

Uploaded leaf images are processed in memory for online screening. Saving an observation records screening metadata. A user who explicitly queues a photo stores it in this browser's IndexedDB until it can be screened. The AgriScan service worker caches versioned app assets. A user can explicitly download a checksum-verified crop model and the WASM runtime for local identification. Disease screening uses the server. Private API responses and farm records bypass the service worker cache.

## Water and regenerative advice

The field workspace combines saved scans, device readings, recorded practices and soil history. Its irrigation view checks for valid physical soil moisture and uses the field's crop, growth stage, soil texture, area and irrigation method. The user supplies a stage-specific crop coefficient, effective rain fraction and application efficiency. The API uses Open-Meteo reference evapotranspiration and rainfall to calculate forecast water balance. The interface exposes sources, inputs and missing evidence.
