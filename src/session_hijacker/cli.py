from pathlib import Path
from typing import Annotated, Final, assert_never

import typer

from session_hijacker.adapters import CodexAdapter, HermesAdapter
from session_hijacker.defaults import (
    default_codex_home,
    default_config_dir,
    default_data_dir,
    default_hermes_home,
)
from session_hijacker.errors import SessionHijackerError
from session_hijacker.hermes_import import import_bundle_to_hermes
from session_hijacker.models import AgentKind, BundleId, ResumeMode
from session_hijacker.storage import BundleStore

app = typer.Typer(help="Create encrypted handoff bundles between local agents.")

DEFAULT_DATA_DIR: Final = default_data_dir()
DEFAULT_CONFIG_DIR: Final = default_config_dir()
DEFAULT_CODEX_HOME: Final = default_codex_home()
DEFAULT_HERMES_HOME: Final = default_hermes_home()

DataDirOption = Annotated[Path, typer.Option("--data-dir")]
ConfigDirOption = Annotated[Path, typer.Option("--config-dir")]
CodexHomeOption = Annotated[Path, typer.Option("--codex-home")]
HermesHomeOption = Annotated[Path, typer.Option("--hermes-home")]


@app.command("capture")
def capture_command(
    source_agent: Annotated[AgentKind, typer.Option("--from")],
    target_agent: Annotated[AgentKind, typer.Option("--target")],
    workspace: Annotated[Path, typer.Option("--workspace")],
    session_id: Annotated[str | None, typer.Option("--session")] = None,
    codex_home: CodexHomeOption = DEFAULT_CODEX_HOME,
    hermes_home: HermesHomeOption = DEFAULT_HERMES_HOME,
    data_dir: DataDirOption = DEFAULT_DATA_DIR,
    config_dir: ConfigDirOption = DEFAULT_CONFIG_DIR,
) -> None:
    try:
        adapter = _adapter(source_agent, codex_home=codex_home, hermes_home=hermes_home)
        bundle = adapter.capture(
            target_agent=target_agent,
            workspace=workspace,
            session_id=session_id,
        )
        bundle_id = BundleStore(data_dir=data_dir, config_dir=config_dir).save(bundle)
    except SessionHijackerError as exc:
        raise typer.BadParameter(str(exc)) from exc
    typer.echo(f"{bundle_id} captured {source_agent.value}->{target_agent.value}")


@app.command("list")
def list_command(
    data_dir: DataDirOption = DEFAULT_DATA_DIR,
    config_dir: ConfigDirOption = DEFAULT_CONFIG_DIR,
) -> None:
    store = BundleStore(data_dir=data_dir, config_dir=config_dir)
    for line in store.index_lines():
        session = line.source_session_id or "unknown-session"
        typer.echo(
            f"{line.bundle_id} {line.source_agent}->{line.target_agent} "
            + f"session={session} workspace={line.workspace}"
        )


@app.command("show")
def show_command(
    bundle_id: str,
    data_dir: DataDirOption = DEFAULT_DATA_DIR,
    config_dir: ConfigDirOption = DEFAULT_CONFIG_DIR,
) -> None:
    try:
        bundle = BundleStore(data_dir=data_dir, config_dir=config_dir).load(
            BundleId(bundle_id)
        )
    except SessionHijackerError as exc:
        raise typer.BadParameter(str(exc)) from exc
    typer.echo(bundle.model_dump_json(indent=2))


@app.command("resume")
def resume_command(
    bundle_id: str,
    target_agent: Annotated[AgentKind, typer.Option("--to")],
    mode: Annotated[ResumeMode, typer.Option("--mode")] = ResumeMode.PROMPT,
    data_dir: DataDirOption = DEFAULT_DATA_DIR,
    config_dir: ConfigDirOption = DEFAULT_CONFIG_DIR,
    hermes_home: HermesHomeOption = DEFAULT_HERMES_HOME,
) -> None:
    try:
        bundle = BundleStore(data_dir=data_dir, config_dir=config_dir).load(
            BundleId(bundle_id)
        )
    except SessionHijackerError as exc:
        raise typer.BadParameter(str(exc)) from exc
    if bundle.target_agent != target_agent:
        typer.echo(
            f"warning: bundle target is {bundle.target_agent.value}, "
            + f"requested {target_agent.value}"
        )
    match mode:
        case ResumeMode.PROMPT:
            typer.echo(bundle.resume_prompt)
        case ResumeMode.HERMES_IMPORT:
            session_id = import_bundle_to_hermes(bundle, hermes_home)
            typer.echo(f"imported Hermes session {session_id}")
            typer.echo(f"run: /resume {session_id}")
        case unreachable:
            assert_never(unreachable)


@app.command("doctor")
def doctor_command(
    codex_home: CodexHomeOption = DEFAULT_CODEX_HOME,
    hermes_home: HermesHomeOption = DEFAULT_HERMES_HOME,
    data_dir: DataDirOption = DEFAULT_DATA_DIR,
    config_dir: ConfigDirOption = DEFAULT_CONFIG_DIR,
) -> None:
    store = BundleStore(data_dir=data_dir, config_dir=config_dir)
    count = len(store.list_bundle_ids())
    typer.echo(f"codex_home={codex_home} exists={codex_home.exists()}")
    typer.echo(f"hermes_home={hermes_home} exists={hermes_home.exists()}")
    typer.echo(f"data_dir={data_dir} bundles={count}")
    typer.echo(f"config_dir={config_dir}")


def _adapter(
    source_agent: AgentKind,
    *,
    codex_home: Path,
    hermes_home: Path,
) -> CodexAdapter | HermesAdapter:
    match source_agent:
        case AgentKind.CODEX:
            return CodexAdapter(codex_home)
        case AgentKind.HERMES:
            return HermesAdapter(hermes_home)
        case unreachable:
            assert_never(unreachable)
