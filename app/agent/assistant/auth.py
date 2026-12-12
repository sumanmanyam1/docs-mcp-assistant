"""Cognito login for the assistant (decisions.md D9: JWT bearer via Amazon Cognito).

The assistant logs in with USER_PASSWORD_AUTH and sends the access token as
`Authorization: Bearer <token>` to the MCP runtime. The token is reused until shortly
before it expires, then the assistant logs in again.

Settings come from the environment (`.env.local`, git-ignored), never from code:
    COGNITO_CLIENT_ID   app client id (create it without a client secret)
    COGNITO_USERNAME    the user's email or username
    COGNITO_PASSWORD    the user's password
    COGNITO_REGION      optional, defaults to AWS_REGION
"""

import os
import threading
import time
from typing import Any, Callable

REFRESH_MARGIN_S = 60
SETTINGS = ("COGNITO_CLIENT_ID", "COGNITO_USERNAME", "COGNITO_PASSWORD")


class AuthError(RuntimeError):
    """Login failed. The message never contains the password."""


class CognitoTokenProvider:
    def __init__(
        self,
        client_id: str,
        username: str,
        password: str,
        region: str | None,
        client: Any = None,
        clock: Callable[[], float] = time.monotonic,
    ):
        self._client_id = client_id
        self._username = username
        self._password = password
        self._region = region
        self._client = client
        self._clock = clock
        self._token: str | None = None
        self._expires_at = 0.0
        self._lock = threading.Lock()

    def _cognito(self) -> Any:
        if self._client is None:
            import boto3

            self._client = boto3.client("cognito-idp", region_name=self._region)
        return self._client

    def token(self) -> str:
        with self._lock:
            if self._token and self._clock() < self._expires_at - REFRESH_MARGIN_S:
                return self._token
            self._token, self._expires_at = self._login()
            return self._token

    def _login(self) -> tuple[str, float]:
        try:
            resp = self._cognito().initiate_auth(
                AuthFlow="USER_PASSWORD_AUTH",
                ClientId=self._client_id,
                AuthParameters={"USERNAME": self._username, "PASSWORD": self._password},
            )
        except Exception as exc:  # botocore ClientError and connection errors
            code = getattr(exc, "response", {}).get("Error", {}).get("Code") or type(exc).__name__
            raise AuthError(f"Cognito login failed for user '{self._username}': {code}") from None
        result = resp.get("AuthenticationResult")
        if not result:
            challenge = resp.get("ChallengeName", "unknown")
            raise AuthError(f"Cognito login needs an extra step ({challenge}); finish it once in the AWS console")
        return result["AccessToken"], self._clock() + int(result.get("ExpiresIn", 3600))


def provider_from_env(env: dict[str, str] | None = None) -> CognitoTokenProvider | None:
    """Provider from COGNITO_* settings; None if none are set; AuthError if only some are."""
    env = os.environ if env is None else env
    present = [name for name in SETTINGS if env.get(name)]
    if not present:
        return None
    missing = [name for name in SETTINGS if not env.get(name)]
    if missing:
        raise AuthError(f"Cognito settings incomplete, missing: {', '.join(missing)}")
    return CognitoTokenProvider(
        env["COGNITO_CLIENT_ID"],
        env["COGNITO_USERNAME"],
        env["COGNITO_PASSWORD"],
        env.get("COGNITO_REGION") or env.get("AWS_REGION"),
    )
