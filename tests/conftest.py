"""Shared pytest fixtures and markers."""
import os
import pytest

# ---------------------------------------------------------------------------
# SSH credentials  (set by CI service container; skipped locally if absent)
# ---------------------------------------------------------------------------

SSH_HOST = os.environ.get("SSH_HOST", "")
SSH_PORT = int(os.environ.get("SSH_PORT", "22"))
SSH_USER = os.environ.get("SSH_USER", "")
SSH_PASSWORD = os.environ.get("SSH_PASSWORD", "")

requires_ssh = pytest.mark.skipif(
    not (SSH_HOST and SSH_USER and SSH_PASSWORD),
    reason="SSH_HOST / SSH_USER / SSH_PASSWORD env vars not set",
)


@pytest.fixture
def ssh_creds() -> dict:
    """Return SSH connection params from environment variables."""
    return {
        "host": SSH_HOST,
        "port": SSH_PORT,
        "username": SSH_USER,
        "password": SSH_PASSWORD,
    }
