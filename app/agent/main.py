"""AgentCore entrypoint: the documentation assistant (HTTP protocol)."""

import os
from pathlib import Path
from typing import Any

from bedrock_agentcore.runtime import BedrockAgentCoreApp
from dotenv import load_dotenv

from assistant.agent import answer_question, build_mcp_client
from assistant.auth import provider_from_env
from model.load import load_model

DEFAULT_ENV_FILE = Path(__file__).with_name(".env.local")


def load_local_settings() -> bool:
    """Load .env.local next to this file (ASSISTANT_ENV_FILE overrides the path; empty disables).

    Variables already set in the environment win over the file. Returns True if a file was loaded.
    """
    path = os.environ.get("ASSISTANT_ENV_FILE", str(DEFAULT_ENV_FILE))
    if not path or not Path(path).is_file():
        return False
    return load_dotenv(path, override=False)


load_local_settings()

_provider = None


def _token() -> str | None:
    """DOCS_MCP_TOKEN if set, else a Cognito login if COGNITO_* is set, else no token (local)."""
    global _provider
    token = os.environ.get("DOCS_MCP_TOKEN")
    if token:
        return token
    if _provider is None:
        _provider = provider_from_env()
    return _provider.token() if _provider else None


def _mcp_client():
    url = os.environ.get("DOCS_MCP_URL")
    if not url:
        raise RuntimeError("DOCS_MCP_URL is not set")
    token = _token()
    return build_mcp_client(url, {"Authorization": f"Bearer {token}"} if token else None)


async def handle(payload: Any) -> dict[str, Any]:
    """Payload {"prompt": "<question>"} -> {answer, citations, status, usage, limits_hit}."""
    question = payload.get("prompt") if isinstance(payload, dict) else None
    return await answer_question(question, model=load_model(), mcp_client=_mcp_client())


def create_app() -> BedrockAgentCoreApp:
    app = BedrockAgentCoreApp()

    @app.entrypoint
    async def invoke(payload, context):
        return await handle(payload)

    return app


app = create_app()
if __name__ == "__main__":
    app.run()
