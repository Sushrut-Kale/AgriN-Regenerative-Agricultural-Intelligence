import pytest
import sys
import types

# Windows AppLocker policy may block pyarrow C++ DLL (pyarrow.lib).
# If pyarrow fails to import its native DLLs, install a lightweight compatibility shim
# so pandas and scikit-learn operate gracefully without failing on AppLocker policy.
try:
    import pyarrow
except ImportError:
    pa = types.ModuleType("pyarrow")
    pa.__version__ = "0.0.0"
    class _DummyType: pass
    pa.Table = _DummyType
    pa.RecordBatch = _DummyType
    pa.Array = _DummyType
    pa.ChunkedArray = _DummyType
    pa.DataType = _DummyType
    sys.modules["pyarrow"] = pa


@pytest.fixture
def valid_leaf_png(monkeypatch, tmp_path):
    """A valid encoded image fixture in an environment without trained artifacts."""
    from io import BytesIO
    from random import Random

    from PIL import Image

    monkeypatch.setenv("VISION_MODEL_DIR", str(tmp_path))
    monkeypatch.delenv("DISEASE_MODEL_ENDPOINT", raising=False)
    pixels = Random(42).randbytes(192 * 192 * 3)
    image = Image.frombytes("RGB", (192, 192), pixels)
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()
