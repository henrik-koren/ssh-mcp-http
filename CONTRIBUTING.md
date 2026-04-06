# Contributing to ssh-mcp-http

Thank you for your interest in contributing to ssh-mcp-http! Your help is greatly appreciated. Please follow these guidelines to make the process smooth for everyone.

## How to Contribute

1. **Fork the repository** and create your branch from `main`.
2. **Clone your fork** to your local machine.
3. **Create a descriptive branch name** (e.g., `feature/add-key-auth` or `bugfix/fix-timeout`).
4. **Set up your development environment:**
   ```bash
   pip install -e ".[dev]"
   ```
5. **Make your changes** with clear, concise commits.
6. **Test your changes** to ensure nothing is broken (see [Testing](#testing) below).
7. **Push to your fork** and submit a Pull Request (PR) to the `main` branch.

## Development Environment

This project requires **Python 3.11+**.

```bash
# Clone your fork
git clone https://github.com/<your-username>/ssh-mcp-http.git
cd ssh-mcp-http

# Install the package and dev dependencies
pip install -e ".[dev]"
```

## Testing

Run the full test suite:

```bash
pytest tests/ -v
```

**Unit tests** (no SSH server needed — always run locally):

```bash
pytest tests/test_unit.py -v
```

**Integration tests** require a live SSH server.  Set these environment variables before running:

```bash
export SSH_HOST=127.0.0.1
export SSH_PORT=2222
export SSH_USER=myuser
export SSH_PASSWORD=mypassword

pytest tests/test_integration.py -v
```

You can spin up a local SSH container for testing:

```bash
docker run -d \
  -e USER_NAME=test -e PASSWORD_ACCESS=true -e USER_PASSWORD=secret -e SUDO_ACCESS=true \
  -p 2222:2222 lscr.io/linuxserver/openssh-server:latest

SSH_HOST=127.0.0.1 SSH_PORT=2222 SSH_USER=test SSH_PASSWORD=secret pytest tests/ -v
```

## Code Style

- Follow the existing code style and conventions (PEP 8).
- Write clear, descriptive commit messages focused on *why*, not just *what*.
- Add docstrings and comments where necessary for clarity.
- Type hints are required for all public functions.

## Issues and Bugs

- If you find a bug, please open an issue with detailed steps to reproduce it.
- If you want to work on an existing issue, comment on it to let others know.

## Feature Requests

- Open an issue to discuss new features before submitting a PR.
- Describe your proposed feature and its use case.

## Pull Requests

- Ensure your PR is up to date with the latest `main` branch.
- Reference related issues in your PR description (e.g., `Closes #12`).
- Be responsive to feedback and requested changes.
- Make sure all CI checks pass before requesting review.

## Code of Conduct

- Be respectful and inclusive in all interactions.

Thank you for helping make ssh-mcp-http better!
