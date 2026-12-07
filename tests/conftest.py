import sys
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parent.parent / "src"
sys.path.insert(0, str(SRC))

import mock_api  # noqa: E402


@pytest.fixture(scope="session")
def api_base():
    server = mock_api.start(port=0)
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()
