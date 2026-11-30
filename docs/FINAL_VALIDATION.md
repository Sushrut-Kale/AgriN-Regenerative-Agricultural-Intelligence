# AgriN 3.0 validation

Branch `feature/agrin-3-intelligence` was validated locally on 30 November 2026.

| Check | Command or scope | Result |
| --- | --- | --- |
| Backend baseline | `python -m pytest -q` | 176 passed, 4 failed. |
| Final SQLite suite | `DATABASE_URL=sqlite:////tmp/agrin-v3-final-latest.sqlite python -m pytest -q --disable-warnings` | 184 passed on a fresh SQLite database. Fixed all four baseline telemetry contract and lifecycle failures. |
| PostgreSQL | `alembic upgrade head` followed by the AgriN 3.0, firmware contract and lifecycle test files against temporary PostgreSQL 17.9 | Migration reached head. 9 tests passed. |
| Python lint | `ruff check --select E9,F63,F7,F82 backend ml tests` | Passed. |
| Frontend lint and units | `npm --prefix frontend run lint` and `npm --prefix frontend test` | ESLint passed. Vitest passed all 6 tests. |
| Frontend production build | `npm --prefix frontend run build` | Passed. Vite reports an initial JavaScript chunk larger than its default size threshold. WASM downloads only after model installation is requested. |
| Playwright with model artifacts | `AGRIN_TEST_WEBKIT=1 npm --prefix frontend run test:e2e` with the pilot API, preview URL and a held-out image configured | 6 passed across Android Chromium and iOS WebKit emulation. Real ONNX screening, field save, offline model download, offline WASM inference after reload, automatic queued upload, SSE and field events passed. |
| Playwright without model artifacts | Same command against a fresh API with default model paths | 6 passed across both emulations. Verified an explicit unavailable state and queue persistence. |
| Firmware | `uvx platformio run -d firmware/wokwi` and `uvx platformio run -d firmware` | Both ESP32 targets compiled successfully. |
| Database migration | `alembic upgrade head` and `alembic current` | SQLite and PostgreSQL reached `20261130_agrin_v3`. |
| CORS | OPTIONS to local FastAPI with the Vercel origin and `X-Field-Token` preflight request | HTTP 200 and the configured origin plus headers were returned. |
| Current Vercel site | Chromium direct navigation and network inspection | The landing page responded. Direct `/agrivision` and `/devices` and the relative satellite API request returned 404. The hosted deployment was outside the local validation. |

The two pilot models are available locally in `ml/vision/artifacts/pilot/`. Both have ONNX weights, checkpoint, class and preprocessing manifest, SHA-256 and measured evaluation report. A Grad-CAM overlay was generated from the disease checkpoint against a held-out PlantVillage leaf. The pilot evaluation reports and exact artifact manifests are linked from the [vision model card](VISION_MODEL_CARD.md).

## Remaining validation and deployment work

- Hosted Wokwi still uses its original monitor sketch. Running the revised firmware in the simulator requires the Wokwi gateway or licensed runner. Ingestion and downstream browser updates were exercised using a locally registered simulation device and an authenticated test packet.
- Publishing the frontend requires the actual FastAPI URL and Vercel configuration. Compose and GitHub Actions definitions were added. A Docker engine and deployment credentials were unavailable for executing those environments.
- Field accuracy and unknown-class rejection are inadequate for production diagnosis. Full-scale training, phone hardware checks, stronger open-set rejection, lesion localization and production model promotion remain open. Grad-CAM is available from the local command line. Browser inference uses WASM.
- Protected workspaces use per-field keys. Account-level ownership of legacy farm and analytics routes, farm-wide authorization, a dedicated sensor alert store and a database model registry remain open. The implementation stores scan feedback, field events and eligible irrigation recommendations.
