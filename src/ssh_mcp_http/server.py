"""
SSH MCP HTTP Server — dynamic multi-host SSH execution via Model Context Protocol.

Unlike a single-host stdio server, this HTTP server accepts SSH connection
parameters (host, user, password / private_key) on every tool call, so a
single running container can reach any number of SSH hosts without restart.

Transport : Streamable HTTP  POST /mcp  — stateless, one MCP session per request.
Each tool call opens a fresh SSH connection, executes, and closes it.

Start:
    uvicorn ssh_mcp_http.server:app --host 0.0.0.0 --port 8080
    or:
    python -m ssh_mcp_http.server
"""

from __future__ import annotations

import base64
import io
import os
from contextlib import asynccontextmanager
from typing import Optional

import paramiko
import uvicorn
from mcp.server.fastmcp import FastMCP
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Mount, Route

VERSION = "1.0.0"
PORT = int(os.environ.get("PORT", "8080"))
SSH_TIMEOUT_S = float(os.environ.get("SSH_TIMEOUT_MS", "60000")) / 1000.0

# ---------------------------------------------------------------------------
# SSH helpers
# ---------------------------------------------------------------------------

def decode_private_key(raw: str) -> str:
    """Accept a raw PEM string or a base64-encoded PEM string, return raw PEM."""
    if raw.strip().startswith("-----"):
        return raw
    try:
        decoded = base64.b64decode(raw).decode("utf-8")
        if decoded.strip().startswith("-----"):
            return decoded
    except Exception:
        pass
    return raw


def parse_pkey(key_text: str) -> paramiko.PKey:
    """Try all paramiko key types until one parses successfully."""
    for cls in (
        paramiko.RSAKey,
        paramiko.ECDSAKey,
        paramiko.Ed25519Key,
    ):
        try:
            return cls.from_private_key(io.StringIO(key_text))
        except Exception:
            continue
    raise ValueError("Unrecognised private key format — not RSA, ECDSA, Ed25519, or DSS")


def wrap_sudo(command: str, sudo_password: Optional[str] = None) -> str:
    """Wrap *command* so it runs under sudo, optionally piping in a password."""
    escaped = command.replace("'", "'\\''")
    if not sudo_password:
        return f"sudo -n sh -c '{escaped}'"
    pwd_escaped = sudo_password.replace("'", "'\\''")
    return f"printf '%s\\n' '{pwd_escaped}' | sudo -p '' -S sh -c '{escaped}'"


def run_ssh(
    host: str,
    port: int,
    username: str,
    command: str,
    password: Optional[str] = None,
    private_key: Optional[str] = None,
    timeout: float = SSH_TIMEOUT_S,
) -> str:
    """Open a fresh SSH connection, run *command*, return stdout.

    Mirrors the TypeScript behaviour: raises RuntimeError when stderr is
    non-empty.  Always closes the connection when done.

    Args:
        host: SSH server hostname or IP address.
        port: SSH port.
        username: SSH login username.
        command: Shell command to execute.
        password: SSH password.  Provide either password or private_key.
        private_key: PEM-encoded SSH private key (raw text or base64-encoded).
        timeout: Seconds before the connection / command is aborted.

    Raises:
        ValueError: Neither password nor private_key was supplied.
        RuntimeError: The command produced output on stderr.
        paramiko.SSHException: SSH-level error (auth failure, etc.).
    """
    if not password and not private_key:
        raise ValueError("Either password or private_key must be provided")

    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

    connect_kwargs: dict = {
        "hostname": host,
        "port": port,
        "username": username,
        "timeout": timeout,
        "banner_timeout": timeout,
        "auth_timeout": timeout,
        "allow_agent": False,
        "look_for_keys": False,
    }

    if password:
        connect_kwargs["password"] = password
    else:
        key_text = decode_private_key(private_key)  # type: ignore[arg-type]
        connect_kwargs["pkey"] = parse_pkey(key_text)

    try:
        client.connect(**connect_kwargs)
        _stdin, stdout, stderr = client.exec_command(command, timeout=timeout)
        _stdin.close()
        out = stdout.read().decode()
        err = stderr.read().decode()
        code = stdout.channel.recv_exit_status()
        if err:
            raise RuntimeError(f"Command failed (exit {code}):\n{err}")
        return out
    finally:
        client.close()


# ---------------------------------------------------------------------------
# MCP server
# ---------------------------------------------------------------------------

mcp = FastMCP("SSH MCP HTTP Server", stateless_http=True)


@mcp.tool()
def ssh_exec(
    host: str,
    user: str,
    command: str,
    port: int = 22,
    password: Optional[str] = None,
    private_key: Optional[str] = None,
) -> str:
    """Execute a shell command on any remote SSH server.

    Dynamically connects to the specified host using password or SSH private
    key authentication.  A fresh connection is opened per call so each
    investigation can target a different machine.  Returns stdout; raises if
    stderr is non-empty.

    Args:
        host: SSH server hostname or IP address.
        user: SSH login username.
        command: Shell command to execute on the remote server.
        port: SSH port (default 22).
        password: SSH password.  Provide either password or private_key.
        private_key: PEM-encoded SSH private key (raw text or base64-encoded).
    """
    return run_ssh(host, port, user, command, password, private_key)


@mcp.tool()
def ssh_sudo_exec(
    host: str,
    user: str,
    command: str,
    port: int = 22,
    password: Optional[str] = None,
    private_key: Optional[str] = None,
    sudo_password: Optional[str] = None,
) -> str:
    """Execute a shell command with sudo on any remote SSH server.

    Dynamically connects using password or SSH private key authentication.
    A fresh connection is opened per call.  If sudo_password is omitted,
    passwordless sudo is assumed (uses sudo -n).

    Args:
        host: SSH server hostname or IP address.
        user: SSH login username.
        command: Shell command to execute as root.
        port: SSH port (default 22).
        password: SSH password.  Provide either password or private_key.
        private_key: PEM-encoded SSH private key (raw text or base64-encoded).
        sudo_password: Password for sudo.  Omit if passwordless sudo is configured.
    """
    wrapped = wrap_sudo(command, sudo_password)
    return run_ssh(host, port, user, wrapped, password, private_key)


# ---------------------------------------------------------------------------
# ASGI app  (Starlette + MCP mounted at /mcp)
# ---------------------------------------------------------------------------

async def _health(request: Request) -> JSONResponse:  # noqa: ARG001
    return JSONResponse({"status": "ok", "service": "ssh-mcp-http", "version": VERSION})


# Initialise the MCP sub-app once so the session_manager is created before
# the lifespan context accesses it.
_mcp_http_app = mcp.streamable_http_app()


@asynccontextmanager
async def _lifespan(app: Starlette):  # noqa: ARG001
    """Run the MCP session manager for the lifetime of the server."""
    async with mcp.session_manager.run():
        yield


app = Starlette(
    lifespan=_lifespan,
    routes=[
        Route("/health", _health),
        Mount("/", _mcp_http_app),
    ],
)


# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    uvicorn.run(app, host="0.0.0.0", port=PORT, log_level="info")


if __name__ == "__main__":
    main()
