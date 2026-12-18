import argparse
import json
import sys
from collections.abc import Callable
from pathlib import Path

from app.core.config import Settings
from app.core.container import Container, build_container
from app.core.security import normalize_email
from app.main import app as api
from app.modules.account import service as account
from app.modules.auth import service as auth
from app.modules.content import service as content
from app.modules.emails import service as emails
from app.modules.study import service as study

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


def _drain(container: Container) -> int:
    product = container.settings.product_name
    return emails.drain(container.session_factory, container.sender, container.clock, product)


def drain_outbox(container: Container, _: argparse.Namespace) -> object:
    return {"sent": _drain(container)}


def cleanup(container: Container, _: argparse.Namespace) -> object:
    with container.session_factory() as db:
        now = container.clock.now()
        result = {**auth.cleanup(db, now), **emails.cleanup(db, now)}
        db.commit()
        return result


def purge(container: Container, _: argparse.Namespace) -> dict[str, int]:
    with container.session_factory() as db:
        result = account.purge(db, container.settings.origin, container.clock.now())
        auth.forget(db, result.emails)
        emails.forget(db, result.emails)
        db.commit()
    return {"reminded": result.reminded, "purged": len(result.emails), "outbox_sent": _drain(container)}


def remind(container: Container, _: argparse.Namespace) -> dict[str, int]:
    settings = container.settings
    key = settings.reminder_link_key.get_secret_value()
    if not key:
        raise SystemExit("REMINDER_LINK_KEY is not set; reminders are off")
    with container.session_factory() as db:
        result = study.remind(db, settings.is_production, settings.origin, key, container.clock.now())
    return {
        "reminded": result.reminded,
        "skipped": result.skipped,
        "failed": result.failed,
        "outbox_sent": _drain(container),
    }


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
    commands.add_parser("drain-outbox", help="send pending email").set_defaults(run=drain_outbox)
    commands.add_parser("cleanup", help="delete expired auth rows and old email").set_defaults(run=cleanup)
    commands.add_parser("purge", help="send deletion reminders, delete due accounts").set_defaults(run=purge)
    commands.add_parser("remind", help="email tonight's reminders (run every 15 minutes)").set_defaults(
        run=remind
    )
    allowlist = commands.add_parser("allowlist", help="manage invited emails").add_subparsers(required=True)
    allowlist_cmd = allowlist.add_parser("add", help="invite an email")
    allowlist_cmd.add_argument("email")
    allowlist_cmd.set_defaults(run=allowlist_add)
    return root


def main(argv: list[str] | None = None) -> None:
    args = parser().parse_args(argv)
    run: Command = args.run
    container = build_container(Settings())
    try:
        result = run(container, args)
        sys.stdout.write(f"{json.dumps(result, sort_keys=True)}\n")
    finally:
        container.close()
    if isinstance(result, dict) and result.get("failed"):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
