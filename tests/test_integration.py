"""Integration tests — require a live SSH server.

In CI the sshd service container provides the credentials via env vars:
    SSH_HOST=127.0.0.1  SSH_PORT=2222  SSH_USER=test  SSH_PASSWORD=secret

Locally the tests are skipped when those env vars are not set.
"""
import pytest
from starlette.testclient import TestClient

from tests.conftest import requires_ssh, SSH_HOST, SSH_PORT, SSH_USER, SSH_PASSWORD
from ssh_mcp_http.server import run_ssh, wrap_sudo, app


@pytest.fixture(scope="module")
def client():
    """Single TestClient shared across all HTTP tests in this module.

    The MCP session_manager can only start once per instance, so we start it
    here and reuse it for every test rather than creating a new TestClient
    per test.
    """
    # FastMCP defaults to host="127.0.0.1" and auto-enables DNS-rebinding
    # protection, which requires the Host header to match "127.0.0.1:*".
    # Starlette's TestClient defaults to base_url="http://testserver", which
    # would be rejected with 421.  Overriding base_url here makes the client
    # send "Host: 127.0.0.1:8000", which satisfies the wildcard rule.
    with TestClient(app, base_url="http://127.0.0.1:8000", raise_server_exceptions=True) as c:
        yield c


# ---------------------------------------------------------------------------
# Direct run_ssh() tests
# ---------------------------------------------------------------------------

@requires_ssh
def test_ssh_exec_echo():
    out = run_ssh(SSH_HOST, SSH_PORT, SSH_USER, "echo hello", password=SSH_PASSWORD)
    assert "hello" in out


@requires_ssh
def test_ssh_exec_returns_stdout():
    out = run_ssh(SSH_HOST, SSH_PORT, SSH_USER, "echo line1 && echo line2", password=SSH_PASSWORD)
    assert "line1" in out
    assert "line2" in out


@requires_ssh
def test_ssh_exec_pwd():
    out = run_ssh(SSH_HOST, SSH_PORT, SSH_USER, "pwd", password=SSH_PASSWORD)
    assert out.strip().startswith("/")


@requires_ssh
def test_ssh_exec_stderr_raises():
    with pytest.raises(RuntimeError, match="Command failed"):
        # ls on a non-existent path writes to stderr
        run_ssh(SSH_HOST, SSH_PORT, SSH_USER, "ls /nonexistent_path_xyz_404", password=SSH_PASSWORD)


@requires_ssh
def test_ssh_exec_wrong_password_raises():
    with pytest.raises(Exception):
        run_ssh(SSH_HOST, SSH_PORT, SSH_USER, "echo hi", password="wrong_password_xyz")


@requires_ssh
def test_ssh_sudo_exec_passwordless():
    # The CI sshd container sets SUDO_ACCESS=true (passwordless sudo)
    cmd = wrap_sudo("whoami")
    out = run_ssh(SSH_HOST, SSH_PORT, SSH_USER, cmd, password=SSH_PASSWORD)
    assert "root" in out


@requires_ssh
def test_ssh_exec_env_variable():
    out = run_ssh(SSH_HOST, SSH_PORT, SSH_USER, "echo $HOME", password=SSH_PASSWORD)
    assert out.strip() != ""


# ---------------------------------------------------------------------------
# HTTP /health endpoint
# ---------------------------------------------------------------------------

def test_health_endpoint(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["service"] == "ssh-mcp-http"
    assert "version" in body


# ---------------------------------------------------------------------------
# MCP tools/list via HTTP
# ---------------------------------------------------------------------------

def test_mcp_tools_list(client):
    resp = client.post(
        "/mcp",
        json={"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}},
        headers={"Accept": "application/json, text/event-stream"},
    )
    assert resp.status_code == 200
    text = resp.text
    assert "ssh_exec" in text
    assert "ssh_sudo_exec" in text
