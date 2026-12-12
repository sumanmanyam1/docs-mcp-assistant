"""D9, R4.2: the assistant logs in to Cognito and sends the token as a bearer header (no AWS calls)."""

import os

import pytest

import main
from assistant import auth
from assistant.auth import AuthError, CognitoTokenProvider, provider_from_env

ENV = {"COGNITO_CLIENT_ID": "client-1", "COGNITO_USERNAME": "me@example.com", "COGNITO_PASSWORD": "s3cret-pw"}


class FakeCognito:
    def __init__(self, error_code=None, challenge=None):
        self.calls = []
        self.error_code = error_code
        self.challenge = challenge

    def initiate_auth(self, **kwargs):
        self.calls.append(kwargs)
        if self.error_code:
            exc = Exception("boom")
            exc.response = {"Error": {"Code": self.error_code, "Message": "password s3cret-pw wrong"}}
            raise exc
        if self.challenge:
            return {"ChallengeName": self.challenge}
        return {"AuthenticationResult": {"AccessToken": f"tok-{len(self.calls)}", "ExpiresIn": 3600}}


class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


def make(fake, clock=None):
    return CognitoTokenProvider("client-1", "me@example.com", "s3cret-pw", "us-east-1", client=fake,
                                clock=clock or Clock())


def test_login_uses_user_password_flow_and_returns_the_access_token():
    fake = FakeCognito()
    assert make(fake).token() == "tok-1"
    call = fake.calls[0]
    assert call["AuthFlow"] == "USER_PASSWORD_AUTH" and call["ClientId"] == "client-1"
    assert call["AuthParameters"] == {"USERNAME": "me@example.com", "PASSWORD": "s3cret-pw"}


def test_token_is_reused_until_near_expiry_then_renewed():
    fake, clock = FakeCognito(), Clock()
    provider = make(fake, clock)
    assert provider.token() == "tok-1"
    clock.now += 3600 - auth.REFRESH_MARGIN_S - 1
    assert provider.token() == "tok-1" and len(fake.calls) == 1
    clock.now += 2
    assert provider.token() == "tok-2" and len(fake.calls) == 2


def test_wrong_password_gives_a_clear_error_without_the_password():
    with pytest.raises(AuthError) as err:
        make(FakeCognito(error_code="NotAuthorizedException")).token()
    assert "NotAuthorizedException" in str(err.value)
    assert "s3cret-pw" not in str(err.value)
    assert err.value.__cause__ is None and err.value.__suppress_context__


def test_extra_login_step_is_reported():
    with pytest.raises(AuthError, match="NEW_PASSWORD_REQUIRED"):
        make(FakeCognito(challenge="NEW_PASSWORD_REQUIRED")).token()


def test_settings_from_env():
    assert provider_from_env({}) is None
    with pytest.raises(AuthError, match="COGNITO_PASSWORD"):
        provider_from_env({k: v for k, v in ENV.items() if k != "COGNITO_PASSWORD"})
    assert isinstance(provider_from_env({**ENV, "AWS_REGION": "us-east-1"}), CognitoTokenProvider)


@pytest.fixture
def captured(monkeypatch):
    seen = {}
    monkeypatch.setattr(main, "build_mcp_client", lambda url, headers=None: seen.update(url=url, headers=headers))
    monkeypatch.setattr(main, "_provider", None)
    monkeypatch.setenv("DOCS_MCP_URL", "https://example.invalid/mcp")
    for name in ("DOCS_MCP_TOKEN", *auth.SETTINGS):
        monkeypatch.delenv(name, raising=False)
    return seen


def test_no_settings_sends_no_token(captured):
    main._mcp_client()
    assert captured["headers"] is None


def test_cognito_token_is_sent_as_bearer_header(captured, monkeypatch):
    for k, v in ENV.items():
        monkeypatch.setenv(k, v)
    fake = FakeCognito()
    monkeypatch.setattr(main, "provider_from_env", lambda: make(fake))
    main._mcp_client()
    assert captured["headers"] == {"Authorization": "Bearer tok-1"}


def test_explicit_token_wins_over_cognito(captured, monkeypatch):
    monkeypatch.setenv("DOCS_MCP_TOKEN", "manual")
    monkeypatch.setattr(main, "provider_from_env", lambda: pytest.fail("Cognito must not be called"))
    main._mcp_client()
    assert captured["headers"] == {"Authorization": "Bearer manual"}


def test_env_file_is_loaded_without_overriding_the_shell(tmp_path, monkeypatch):
    env_file = tmp_path / ".env.local"
    env_file.write_text("# comment\nDOCS_TEST_FROM_FILE=file-value\nDOCS_TEST_BOTH=file-value\n")
    monkeypatch.setenv("ASSISTANT_ENV_FILE", str(env_file))
    monkeypatch.setenv("DOCS_TEST_BOTH", "shell-value")
    monkeypatch.delenv("DOCS_TEST_FROM_FILE", raising=False)
    assert main.load_local_settings() is True
    assert os.environ["DOCS_TEST_FROM_FILE"] == "file-value"
    assert os.environ["DOCS_TEST_BOTH"] == "shell-value"
    monkeypatch.delenv("DOCS_TEST_FROM_FILE")


def test_env_file_missing_or_disabled_is_a_no_op(tmp_path, monkeypatch):
    monkeypatch.setenv("ASSISTANT_ENV_FILE", str(tmp_path / "absent.env"))
    assert main.load_local_settings() is False
    monkeypatch.setenv("ASSISTANT_ENV_FILE", "")
    assert main.load_local_settings() is False


def test_default_env_file_sits_next_to_main():
    assert main.DEFAULT_ENV_FILE.name == ".env.local"
    assert main.DEFAULT_ENV_FILE.parent.name == "agent"
