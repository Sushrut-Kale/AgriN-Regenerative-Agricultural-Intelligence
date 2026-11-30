# AgriN deployment

## Local development

```sh
uv venv --python 3.12
source .venv/bin/activate
uv pip install -r requirements.txt
alembic upgrade head
uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload
```

Run `npm ci` and `npm run dev` in `frontend`. Vite proxies `/api` to port 8000. `AGRIN_API_PROXY_TARGET` can override the development and preview proxy.

For Compose, run `docker compose up --build` from the project root. SQLite is the default. For PostgreSQL use the `postgres` profile and set `DATABASE_URL=postgresql+psycopg://agrin:YOUR_PASSWORD@postgres:5432/agrin` with the matching `AGRIN_DB_PASSWORD`. Start PostgreSQL and wait for its health check before starting the backend with that URL.

## FastAPI

Set `DATABASE_URL` and run `alembic upgrade head` against the target database before starting API workers. Back up an existing database before upgrading. The baseline migration creates missing tables and adds missing columns and the unique telemetry deduplication index. Existing databases containing duplicate payload hashes need reconciliation before that index can be created.

Set `FRONTEND_URL` and `CORS_ORIGINS` to the HTTPS frontend origin. Use `/api/health/live` and `/api/health/ready` for monitoring. Use a host that supports long-lived SSE responses, or allow the monitor's polling to maintain updates.

Set `VISION_MODEL_DIR` to a mounted bundle root containing `crop/` and `disease/`. The local pilot bundles are for research and demonstration. The field results in the model card govern model promotion. An optional HTTPS external disease endpoint can be configured through `DISEASE_MODEL_ENDPOINT` and `DISEASE_MODEL_API_KEY`. Store provider, database and device secrets on the server or in their designated private configuration.

## Vercel

Set the project root to `frontend`. Configure `VITE_API_BASE_URL=https://YOUR_FASTAPI_HOST/api` before building. The bundled SPA rewrite excludes `/api`. After deployment verify `/crop-scanner` and `/devices` resolve directly and the browser receives JSON from the configured FastAPI host. Change camera permission settings on the HTTPS origin.

The existing production Vercel URL was checked with Chromium. It returned 404 for direct `/agrivision` and `/devices` navigation and for its relative satellite API request. Correcting the live deployment requires the FastAPI host and Vercel environment configuration.
