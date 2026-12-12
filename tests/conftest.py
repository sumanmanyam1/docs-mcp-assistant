import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pytest

# Never load the developer's real app/agent/.env.local during tests: it may hold a Cognito
# login or a model id, and the offline suite must not reach AWS.
os.environ["ASSISTANT_ENV_FILE"] = ""

SERVER_DIR = Path(__file__).resolve().parent.parent / "app" / "server"


@pytest.fixture(scope="session")
def server_url():
    """Start the real MCP server over HTTP on a free port, as it runs locally and in the container."""
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    env = {**os.environ, "PORT": str(port), "HOST": "127.0.0.1"}
    proc = subprocess.Popen([sys.executable, "app.py"], cwd=SERVER_DIR, env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    url = f"http://127.0.0.1:{port}/mcp"
    try:
        for _ in range(100):
            try:
                httpx.post(url, json={}, timeout=1)
                break
            except httpx.TransportError:
                time.sleep(0.1)
        else:
            raise RuntimeError("MCP server did not start")
        yield url
    finally:
        proc.terminate()
        proc.wait(timeout=10)
