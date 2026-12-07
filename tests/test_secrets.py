"""Secrets must reach the agent as password store references, never in clear text."""

import sys
import types
from pathlib import Path

import pytest

from conftest import REPO_ROOT, _load_module_from_path

CALL_PATH = REPO_ROOT / "cmk_addons_plugins/arista_cv/server_side_calls/special_agent_arista_cv.py"


class Secret:
    def __init__(self, id, format="%s", pass_safely=True):
        self.id, self.format, self.pass_safely = id, format, pass_safely


class _Record:
    def __init__(self, **kwargs):
        self.__dict__.update(kwargs)


@pytest.fixture
def server_call(monkeypatch):
    api = types.ModuleType("cmk.server_side_calls.v1")
    api.Secret = Secret
    api.HostConfig = api.SpecialAgentCommand = api.SpecialAgentConfig = _Record
    api.noop_parser = lambda params: params
    monkeypatch.setitem(sys.modules, "cmk.server_side_calls.v1", api)
    return _load_module_from_path("arista_cv_call", CALL_PATH)


@pytest.fixture
def password_store(monkeypatch):
    store = types.ModuleType("cmk.utils.password_store")

    def lookup(path, key):
        if (path, key) != (Path("/site/store"), "uuid1"):
            raise ValueError(f"Password '{key}' not found in {path}")
        return "s3cret"

    store.lookup = lookup
    utils = types.ModuleType("cmk.utils")
    utils.password_store = store
    for name, module in (("cmk.utils", utils), ("cmk.utils.password_store", store)):
        monkeypatch.setitem(sys.modules, name, module)


def _on_prem(cred_type, cred_params):
    return {"deployment": ("on_prem", {"hostname": "cvp", "credentials": (cred_type, cred_params)})}


@pytest.mark.parametrize(
    "key,flag,params",
    [
        ("password", "--password-ref", lambda s: _on_prem("password", {"username": "u", "password": s})),
        ("token", "--token-ref", lambda s: _on_prem("token", {"token": s})),
        ("cvaas", "--token-ref", lambda s: {"deployment": ("cvaas", {"endpoint": "e", "token": s})}),
    ],
)
def test_secret_is_passed_as_a_reference(server_call, key, flag, params):
    secret = Secret(1)
    config = server_call.special_agent_arista_cv
    command = next(config.commands_function(config.parameter_parser(params(secret)), None))
    passed = command.command_arguments[command.command_arguments.index(flag) + 1]
    assert passed is secret and passed.pass_safely


@pytest.mark.parametrize(
    "argv,attribute",
    [
        (["--username", "u", "--password-ref", "uuid1:/site/store"], "password"),
        (["--token-ref", "uuid1:/site/store"], "token"),
    ],
)
def test_agent_resolves_references(agent, password_store, monkeypatch, argv, attribute):
    monkeypatch.setattr(sys, "argv", ["agent", "--hostname", "cvp", *argv])
    assert getattr(agent.parse_args(), attribute) == "s3cret"


@pytest.mark.parametrize("reference", ["no-separator", "unknown:/site/store"])
def test_agent_rejects_bad_references_without_a_traceback(
    agent, password_store, monkeypatch, capsys, reference
):
    monkeypatch.setattr(sys, "argv", ["agent", "--hostname", "cvp", "--token-ref", reference])
    with pytest.raises(SystemExit):
        agent.parse_args()
    assert "cannot read the secret" in capsys.readouterr().err
