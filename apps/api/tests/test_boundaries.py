import tomllib
from pathlib import Path

import pytest

from tests.support import API_DIR

MODULES_DIR = API_DIR / "app" / "modules"
PUBLIC = frozenset({"__init__", "service", "schemas"})
ROOTS = ("app.main", "app.models")


def protected_contracts() -> dict[str, dict[str, list[str]]]:
    config = tomllib.loads((API_DIR / "pyproject.toml").read_text(encoding="utf-8"))
    contracts = config["tool"]["importlinter"]["contracts"]
    return {contract["name"]: contract for contract in contracts if contract["type"] == "protected"}


def module_names() -> list[str]:
    return sorted(path.name for path in MODULES_DIR.iterdir() if (path / "__init__.py").is_file())


def private_files(module: Path) -> set[str]:
    stems = {path.stem for path in module.glob("*.py")} - PUBLIC
    return {f"app.modules.{module.name}.{stem}" for stem in stems}


@pytest.mark.parametrize("name", module_names())
def test_every_module_is_reached_only_through_service_and_schemas(name: str) -> None:
    contract = protected_contracts().get(f"{name} is reached only through its service")

    assert contract is not None, f"add a protected import-linter contract for app.modules.{name}"
    assert set(contract["protected_modules"]) == private_files(MODULES_DIR / name)
    assert set(contract["allowed_importers"]) == {f"app.modules.{name}", *ROOTS}
