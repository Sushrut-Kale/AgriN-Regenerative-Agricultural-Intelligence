from datetime import datetime, timedelta, timezone
from hashlib import sha256
from io import BytesIO
import json
from uuid import uuid4

import numpy as np
import onnx
from onnx import TensorProto, helper
from fastapi.testclient import TestClient

from backend.app.services.irrigation_intelligence import calculate_field_water_balance
from backend.app.database.db import init_db
from backend.app.main import app

client = TestClient(app)


def create_field(name):
    response = client.post("/api/fields", json={"name": name, "farm_id": name + "-farm"})
    assert response.status_code == 201
    return response.json()


def device(field, profile="WOKWI_SIMULATION"):
    response = client.post("/api/devices/register", headers={"X-Field-Token": field["field_token"]}, json={
        "name": profile, "farm_id": field["farm_id"], "field_id": field["field_id"], "hardware_profile": profile,
    })
    assert response.status_code == 201
    return response.json()


def test_timestamp_device_auth_and_simulation_isolation():
    init_db()
    field = create_field("auth")
    simulated = device(field)
    physical = device(field, "ESP32")
    now = datetime.now(timezone.utc)
    payload = {
        "farm_id": field["farm_id"], "device_id": simulated["device_id"], "timestamp": now.isoformat(),
        "measurements": [{
            "sensor_type": "SOIL_MOISTURE", "parameter_name": "soil_moisture",
            "data_source": "SYNTHETIC", "calibrated_value": 42,
        }],
    }
    headers = {"X-Device-Token": simulated["api_key"]}
    ingest = "/api/telemetry/ingest"
    assert client.post(ingest, json=payload).status_code == 401
    assert client.post(ingest, json=payload, headers={"X-Device-Token": physical["api_key"]}).status_code == 401
    assert client.post(ingest, json=payload | {"farm_id": "another"}, headers=headers).status_code == 403
    assert client.post(ingest, json=payload | {"timestamp": None}, headers=headers).status_code == 422
    expired = (now - timedelta(days=2)).isoformat()
    future = (now + timedelta(minutes=30)).isoformat()
    assert client.post(ingest, json=payload | {"timestamp": expired}, headers=headers).status_code == 422
    assert client.post(ingest, json=payload | {"timestamp": future}, headers=headers).status_code == 422
    reading = payload["measurements"][0]
    assert client.post(ingest, json=payload | {"measurements": [reading | {"calibrated_value": 300}]}, headers=headers).status_code == 422
    assert client.post(ingest, json=payload | {"measurements": [reading | {"data_source": "SENSOR_MEASURED"}]}, headers=headers).status_code == 422
    assert client.post(ingest, json=payload, headers=headers).status_code == 201
    assert client.post(ingest, json=payload, headers=headers).json()["duplicate"]
    latest = f"/api/telemetry/{simulated['device_id']}/latest"
    assert client.get(latest).status_code == 401
    assert client.get(latest, headers=headers).json()["measurements"][0]["data_source"] == "SYNTHETIC"
    workspace = f"/api/field-workspaces/{field['field_id']}"
    assert client.get(workspace).status_code == 401
    assert client.get(workspace, headers={"X-Field-Token": "wrong"}).status_code == 401
    field_headers = {"X-Field-Token": field["field_token"]}
    data = client.get(workspace, headers=field_headers).json()
    assert {record["kind"] for record in data["telemetry"]} == {"simulation"}
    assert data["evidence"]["soil_timestamp"] is None
    assert client.post(workspace + "/events", headers=field_headers, json={
        "kind": "soil_organic_carbon", "amount": 0.9,
    }).status_code == 201
    assert client.get(workspace, headers=field_headers).json()["evidence"]["soil_organic_carbon"]["amount"] == 0.9


def test_irrigation_uses_et0_effective_rain_and_application_efficiency():
    result = calculate_field_water_balance(
        moisture=20, soil_type="black", et0_mm=6, rainfall_mm=2, kc=1,
        effective_fraction=0.5, efficiency=0.8, hectares=2,
    )
    assert result["status"] == "IRRIGATION_MAY_BE_NEEDED"
    assert result["crop_evapotranspiration_mm"] == 6
    assert result["gross_application_mm"] == 6.25
    assert result["water_volume_liters"] == 125000


def install_onnx_fixture(root, threshold):
    """A test graph which actually computes input-dependent logits via ONNX Runtime."""
    folder = root / "disease"
    folder.mkdir(exist_ok=True)
    image = helper.make_tensor_value_info("image", TensorProto.FLOAT, [1, 3, 32, 32])
    output = helper.make_tensor_value_info("logits", TensorProto.FLOAT, [1, 3])
    weights = helper.make_tensor("weights", TensorProto.FLOAT, [3], [8, 8, 8])
    graph = helper.make_graph([
        helper.make_node("ReduceMean", ["image"], ["average"], axes=[2, 3], keepdims=0),
        helper.make_node("Mul", ["average", "weights"], ["logits"]),
    ], "test image channel classifier", [image], [output], initializer=[weights])
    model = helper.make_model(graph, opset_imports=[helper.make_opsetid("", 17)], ir_version=8)
    onnx.checker.check_model(model)
    artifact = model.SerializeToString()
    (folder / "model.onnx").write_bytes(artifact)
    (folder / "manifest.json").write_text(json.dumps({
        "task": "disease", "version": "test-graph", "input_size": 32,
        "labels": [
            {"crop": "tomato", "condition": "healthy"},
            {"crop": "tomato", "condition": "late blight"},
            {"crop": "unknown", "condition": "unknown"},
        ],
        "sha256": sha256(artifact).hexdigest(), "mean": [0, 0, 0], "std": [1, 1, 1],
        "threshold": threshold, "temperature": 1,
    }))


def test_real_onnx_execution_low_confidence_and_save(valid_leaf_png, tmp_path, monkeypatch):
    from PIL import Image

    root = tmp_path / "verified"
    root.mkdir()
    install_onnx_fixture(root, 0.72)
    monkeypatch.setenv("VISION_MODEL_DIR", str(root))
    noise = np.random.default_rng(1).integers(0, 35, (192, 192, 3), dtype=np.uint8)
    red = noise.copy()
    red[:, :, 0] += 215
    buffer = BytesIO()
    Image.fromarray(red).save(buffer, format="PNG")
    files = {"file": ("leaf.png", buffer.getvalue(), "image/png")}
    response = client.post("/api/vision/analyze", files=files)
    assert response.status_code == 200
    assert response.json()["condition"] == "healthy"
    assert response.json()["severity"] is None
    rejected = client.post("/api/vision/analyze", files={"file": ("noise.png", valid_leaf_png, "image/png")})
    assert rejected.json()["status"] == "REVIEW_REQUIRED"
    blue = noise.copy()
    blue[:, :, 2] += 215
    unknown = BytesIO()
    Image.fromarray(blue).save(unknown, format="PNG")
    assert client.post("/api/vision/analyze", files={"file": ("unknown.png", unknown.getvalue(), "image/png")}).json()["status"] == "UNSUPPORTED_CROP"

    init_db()
    field = create_field("scan")
    headers = {"X-Field-Token": field["field_token"]}
    form = {"field_id": field["field_id"], "request_id": str(uuid4())}
    saved = client.post("/api/vision/scans", files=files, data=form, headers=headers)
    repeat = client.post("/api/vision/scans", files=files, data=form, headers=headers)
    assert repeat.json()["scan_id"] == saved.json()["scan_id"]
    assert saved.status_code == 201
    uri = "/api/vision/scans/" + saved.json()["scan_id"]
    assert client.get(uri).status_code == 401
    assert client.get(uri, headers=headers).json()["result"]["model_version"] == "test-graph"
    assert client.post(uri + "/feedback", headers=headers, json={"assessment": "uncertain"}).status_code == 200
    assert client.delete(uri, headers=headers).status_code == 204
    assert client.get(uri, headers=headers).status_code == 404


def test_bad_upload_and_missing_artifact(valid_leaf_png):
    uri = "/api/vision/analyze"
    absent = client.post(uri, files={"file": ("leaf.png", valid_leaf_png, "image/png")})
    assert absent.status_code == 503
    assert absent.json()["status"] == "MODEL_NOT_DEPLOYED"
    broken = client.post(uri, files={"file": ("broken.png", b"\x89PNG\r\n\x1a\n" + b"0" * 1500, "image/png")})
    assert broken.status_code == 422
    assert broken.json()["status"] == "INVALID_IMAGE"
    unsupported = client.post(uri, files={"file": ("broken.gif", b"GIF89a" + b"0" * 1500, "image/gif")})
    assert unsupported.status_code == 422
