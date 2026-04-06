FROM python:3.12-slim

WORKDIR /app

# Install dependencies before copying source so this layer is cached
COPY pyproject.toml README.md ./
COPY src/ ./src/

RUN pip install --no-cache-dir .

# Port the HTTP MCP server listens on
EXPOSE 8080

# Health check — python is always available in this image
HEALTHCHECK --interval=15s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8080/health')" || exit 1

CMD ["python", "-m", "uvicorn", "ssh_mcp_http.server:app", \
     "--host", "0.0.0.0", "--port", "8080", "--log-level", "info"]
