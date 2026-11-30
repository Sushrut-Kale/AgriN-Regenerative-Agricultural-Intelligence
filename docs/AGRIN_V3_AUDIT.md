# AgriN 3.0 repository audit

The local React/Vite application already has crop and soil workflows, an AgriVision page, a device registration and monitor, field and dashboard views, and Recharts reports. FastAPI already provides recommendation, weather, farm history, regenerative, BRICS adapter, device, and telemetry endpoints. The Random Forest pipeline is independent of leaf-image inference.

| Existing surface | Baseline finding |
| --- | --- |
| `/agrivision`, `/api/disease/diagnose`, `/api/crop-health/diagnose` | The local provider detects a file but does not run it. The external provider is a stub. Several image tests check only a file signature. |
| `/devices`, `/devices/register`, `/api/devices/*`, `/api/telemetry/*` | Write routes expect `X-Device-Token`. Four tests use obsolete or missing credentials. Device and telemetry reads lack authorization. |
| `/api/fields/{farm_id}`, `/api/farms/{farm_id}/history` | Existing field and farm history data can support a field workspace. The application has no farmer identity or ownership middleware. |
| Production | The Vercel landing page returned HTTP 200. The site returned a plain-text 404 at `/api/health`. Vite's localhost proxy only applies to development. |
| Persistence | The SQLAlchemy engine passes a SQLite connection argument to all drivers. |
| Local Wokwi firmware | The sketch omits telemetry timestamps, mixes provenance and approximates NPK without sensors. |
| Linked Wokwi project | The public project exposes its sketch, circuit and library list. The sketch is a standalone monitor. Moisture, pH, EC and DS18B20 use GPIO 34, 35, 32 and 4. Its OLED uses GPIO 21/22 and LEDs use GPIO 26/27. The repository circuit has a single GPIO 2 LED and lacks the OLED. |

Baseline on 30 November 2026 runs `.venv/bin/python -m pytest -q` (176 passed, 4 failed) and `npm run build` (passed with a bundle-size warning). The four failures are the firmware ingestion, duplicate, heartbeat and full lifecycle contract tests.
