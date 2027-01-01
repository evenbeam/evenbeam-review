"""A request over the limit gets a 422 before any work starts."""

import pytest
from fastapi.testclient import TestClient

from review_lab.api import app

LONG = "a" * 200_001


class TestRequestLimits:
    @pytest.mark.parametrize(
        ("path", "body"),
        [
            ("/review", {"code_snippet": LONG}),
            ("/review", {"code_snippet": "x = 1", "model": "m" * 301}),
        ],
    )
    def test_too_large_is_refused(self, path, body):
        assert TestClient(app).post(path, json=body).status_code == 422
