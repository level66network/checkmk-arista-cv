"""Server-side call: translate ruleset parameters into agent_arista_cv CLI arguments."""

from collections.abc import Iterator

from cmk.server_side_calls.v1 import (
    HostConfig,
    SpecialAgentCommand,
    SpecialAgentConfig,
    noop_parser,
)


def _generate_arista_cv_commands(
    params: dict, host_config: HostConfig
) -> Iterator[SpecialAgentCommand]:
    # checkmk renders a Secret as "<id>:<password store file>", so the secret
    # itself never appears in the process list.
    deployment_type, deployment_params = params["deployment"]
    args: list = []

    if deployment_type == "cvaas":
        args += ["--hostname", deployment_params["endpoint"]]
        args += ["--token-ref", deployment_params["token"]]
        args.append("--cvaas")
    else:
        args += ["--hostname", deployment_params["hostname"]]
        cred_type, cred_params = deployment_params["credentials"]
        if cred_type == "token":
            args += ["--token-ref", cred_params["token"]]
        else:
            args += ["--username", cred_params["username"]]
            args += ["--password-ref", cred_params["password"]]
        if "port" in deployment_params:
            args += ["--port", str(deployment_params["port"])]
        if deployment_params.get("no_tls_verify"):
            args.append("--no-tls-verify")

    pb = params.get("piggyback", {})
    if pb.get("enabled"):
        args.append("--piggyback")
        args += ["--piggyback-name", pb.get("name", "hostname")]

    yield SpecialAgentCommand(command_arguments=args)


special_agent_arista_cv = SpecialAgentConfig(
    name="arista_cv",
    parameter_parser=noop_parser,
    commands_function=_generate_arista_cv_commands,
)
