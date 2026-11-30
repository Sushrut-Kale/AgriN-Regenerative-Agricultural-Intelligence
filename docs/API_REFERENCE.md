# AgriN 3.0 API reference

The FastAPI server publishes the full request and response schemas on `/docs` and `/openapi.json`. Application routes below are relative to the backend's `/api` base.

| Method and path | Purpose | Access |
| --- | --- | --- |
| GET `/health/live`, `/health/ready`, `/system/health` | Process health and database readiness | Public |
| POST `/devices/register` | Device ID and one-time plaintext token. Use `hardware_profile: WOKWI_SIMULATION` for Wokwi. | Field key for a protected field |
| POST `/devices/{device_id}/heartbeat` | Heartbeat and diagnostics | Device token |
| GET `/devices/{device_id}`, `/devices/{device_id}/health`, `/devices/{device_id}/sensors` | Registered device and sensor metadata | Device token |
| POST `/telemetry/ingest` | Validate, deduplicate and store a measurement array | Device token |
| GET `/telemetry/{device_id}/latest`, `/history`, `/summary`, `/stream` | Latest, paginated history, summary or SSE on the device route | Device token |
| GET `/farms/{farm_id}/devices?field_id=…` | Devices attached to the authorized field within the given farm | Field key |
| POST `/fields` | Create a field and return its one-time access key | Public creation |
| GET `/field-workspaces/{field_id}` | Field details, measurements, scans, events and regenerative guidance | Field key |
| POST `/field-workspaces/{field_id}/events` | Save a farmer-entered event | Field key |
| POST `/field-workspaces/{field_id}/irrigation` | Compute a field water balance from forecast and inputs | Field key |
| GET `/vision/models`, `/vision/supported-crops` | Loaded bundle versions and coverage | Public |
| GET `/vision/models/crop/offline` and `/vision/models/crop/offline/{checksum}` | Metadata and versioned ONNX download for optional browser crop identification | Public |
| POST `/vision/identify`, `/vision/analyze` | Crop or disease screening. Multipart `file`, optional `crop_hint` on analyze. | Public |
| POST `/vision/scans` | Screen and save metadata. Multipart `file`, `field_id` and optional UUID `request_id` for retries. | Field key |
| GET/DELETE `/vision/scans/{scan_id}` | Retrieve/delete a saved scan | Field key |
| POST `/vision/scans/{scan_id}/feedback` | Submit an assessment on the saved scan | Field key |
| GET `/vision/history/{farm_id}?field_id=…` | Recent scans in the authorized field | Field key |

Send credentials in `X-Device-Token` or `X-Field-Token`. Telemetry at most 24 hours old and at most 15 minutes ahead of server time is accepted. UTC-aware timestamps are recommended. Retries of a persisted device/timestamp/sequence return `DUPLICATE`.

Vision screening returns `ASSESSED`, `REVIEW_REQUIRED`, `UNSUPPORTED_CROP`, `INVALID_IMAGE`, `MODEL_NOT_DEPLOYED` or `PROVIDER_UNAVAILABLE`. Invalid image input uses HTTP 422. Unavailable models use HTTP 503. The existing multipart routes `/disease/diagnose` and `/crop-health/diagnose` continue to use the shared workflow and accept their previous form fields. Pilot model confidence describes the classification decision. Severity remains unknown.

SSE emits named `telemetry` events with an ID and the same record structure as the latest endpoint. Clients can use the authenticated latest and history routes when streaming is interrupted.
