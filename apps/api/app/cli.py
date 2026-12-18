import argparse
import json
import sys
from collections.abc import Callable
from pathlib import Path

from app.core.config import Settings
from app.core.container import Container, build_container
from app.core.security import normalize_email
from app.jobs import JOBS, JobName, JobRefusedError
from app.main import app as api
from app.modules.auth import service as auth
from app.modules.content import service as content

JOB_HELP: dict[JobName, str] = {
    "drain-outbox": "send pending email",
    "cleanup": "delete expired auth rows and old email",
    "purge": "send deletion reminders, delete due accounts",
    "remind": "email tonight's reminders (run every 15 minutes)",
}
OPENAPI_PATH = Path(__file__).resolve().parents[1] / "openapi.json"


def seed(container: Container, args: argparse.Namespace) -> object:
    with container.session_factory() as db:
        return content.seed(db, args.dir or container.settings.content_dir, container.clock.now())


def export_openapi(_: Container, args: argparse.Namespace) -> object:
    schema = api.openapi()
    args.out.write_text(
        json.dumps(schema, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return {"written": str(args.out)}


def _job(name: JobName) -> Callable[[Container, argparse.Namespace], object]:
    def run(container: Container, _: argparse.Namespace) -> object:
        try:
            return JOBS[name](container)
        except JobRefusedError as refused:
            raise SystemExit(str(refused)) from None

    return run


def allowlist_add(container: Container, args: argparse.Namespace) -> object:
    with container.session_factory() as db:
        auth.allow(db, normalize_email(args.email), container.clock.now())
    return {"allowlisted": 1}


Command = Callable[[Container, argparse.Namespace], object]


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(prog="python -m app.cli")
    commands = root.add_subparsers(required=True)
    seed_cmd = commands.add_parser("seed", help="load the content pack (idempotent)")
    seed_cmd.add_argument("--dir", type=Path, help="defaults to CONTENT_DIR")
    seed_cmd.set_defaults(run=seed)
    openapi_cmd = commands.add_parser("export-openapi", help="write openapi.json")
    openapi_cmd.add_argument("--out", type=Path, default=OPENAPI_PATH)
    openapi_cmd.set_defaults(run=export_openapi)
    for name, help_text in JOB_HELP.items():
        commands.add_parser(name, help=help_text).set_defaults(run=_job(name))
    allowlist = commands.add_parser("allowlist", help="manage invited emails").add_subparsers(required=True)
    allowlist_cmd = allowlist.add_parser("add", help="invite an email")
    allowlist_cmd.add_argument("email")
    allowlist_cmd.set_defaults(run=allowlist_add)
    return root


def main(argv: list[str] | None = None) -> None:
    args = parser().parse_args(argv)
    run: Command = args.run
    container = build_container(Settings().for_jobs())
    try:
        result = run(container, args)
        sys.stdout.write(f"{json.dumps(result, sort_keys=True)}\n")
    finally:
        container.close()
    if isinstance(result, dict) and result.get("failed"):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
