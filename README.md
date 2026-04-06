# ssh-mcp-http

[![CI](https://github.com/henrik-koren/ssh-mcp-http/actions/workflows/ci.yml/badge.svg)](https://github.com/henrik-koren/ssh-mcp-http/actions)
[![License](https://img.shields.io/github/license/henrik-koren/ssh-mcp-http)](./LICENSE)

**ssh-mcp-http** is a dynamic multi-host SSH [Model Context Protocol](https://modelcontextprotocol.io/) server over Streamable HTTP.

Unlike a single-host stdio server, it accepts SSH connection parameters on **every tool call**, so a single running container can reach any number of SSH hosts without restart.

## Quick Start

```bash
docker pull ghcr.io/henrik-koren/ssh-mcp-http:latest
docker run -d -p 8080:8080 ghcr.io/henrik-koren/ssh-mcp-http:latest

# Verify
curl http://localhost:8080/health
```

## Tools

| Tool | Description |
|------|-------------|
| `ssh_exec` | Execute a shell command on any SSH host |
| `ssh_sudo_exec` | Execute a shell command with `sudo` on any SSH host |

Both tools accept `host`, `port`, `user`, and either `password` or `private_key` (raw PEM or base64-encoded) per call.

## MCP Client Configuration

```json
{
  "mcpServers": {
    "ssh-mcp-http": {
      "transport": "http",
      "url": "http://localhost:8080/mcp"
    }
  }
}
```

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `PORT` | `8080` | HTTP listen port |
| `SSH_TIMEOUT_MS` | `60000` | SSH command timeout in milliseconds |

## Development

```bash
git clone https://github.com/henrik-koren/ssh-mcp-http.git
cd ssh-mcp-http
pip install -e ".[dev]"
pytest tests/test_unit.py -v
```

See [CONTRIBUTING.md](./CONTRIBUTING.md) for the full contribution guide.

## License

MIT
