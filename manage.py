"""Project commands.

python manage.py new-module invoices            # full structure, like modules/orders
python manage.py new-module tags --minimal      # routes, schemas, service, repository, model
python manage.py gen-schemas invoices           # Pydantic schemas from the SQLAlchemy models
"""

import importlib
import inspect
import re
import shutil
import subprocess
from pathlib import Path
from typing import Annotated, Any

import typer
from sqlalchemy import inspect as sa_inspect

ROOT = Path(__file__).parent
TEMPLATES = ROOT / "templates"
MODULES = ROOT / "modules"
NAME_RE = re.compile(r"^[a-z][a-z0-9_]*$")

app = typer.Typer(no_args_is_help=True, add_completion=False)


def _singular(word: str) -> str:
    if word.endswith("ies"):
        return word[:-3] + "y"
    if word.endswith("ses"):
        return word[:-2]
    return word[:-1] if word.endswith("s") and not word.endswith("ss") else word


def _pascal(snake: str) -> str:
    return "".join(part.capitalize() for part in snake.split("_"))


@app.command("new-module")
def new_module(
    name: Annotated[str, typer.Argument(help="snake_case, usually plural: invoices, stock_items")],
    *,
    entity: Annotated[str | None, typer.Option(help="Class name; default from name")] = None,
    minimal: Annotated[bool, typer.Option(help="Only routes, schemas, service, model")] = False,
) -> None:
    """Make modules/<name>/ from templates/."""
    if not NAME_RE.match(name):
        raise typer.BadParameter("use snake_case: letters, digits and _ (Python cannot import -)")
    target = MODULES / name
    if target.exists():
        raise typer.BadParameter(f"{target} already exists")
    entity_snake = _singular(name)
    values = {
        "{{module}}": name,
        "{{entity}}": entity_snake,
        "{{Entity}}": entity or _pascal(entity_snake),
    }

    def render(text: str) -> str:
        for key, value in values.items():
            text = text.replace(key, value)
        return text

    source = TEMPLATES / ("module_minimal" if minimal else "module_full")
    for path in sorted(source.rglob("*")):
        if path.is_dir() or "__pycache__" in path.parts:
            continue
        out = target / render(str(path.relative_to(source)))
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(render(path.read_text(encoding="utf-8")), encoding="utf-8")

    _tidy(target)
    typer.echo(f"Created {target.relative_to(ROOT)}/")
    typer.echo("Next:")
    typer.echo(f'  1. Add "{name}" to INSTALLED_MODULES (.env or core/config.py)')
    typer.echo(f"  2. Add modules.{name} to the independence contract in .importlinter")
    typer.echo(f'  3. alembic revision --autogenerate -m "add {name}" && alembic upgrade head')


def _tidy(path: Path) -> None:
    """Sort imports and wrap long lines with ruff, if it is installed."""
    ruff = shutil.which("ruff")
    if ruff:
        subprocess.run([ruff, "check", "--fix", "-q", "--select", "I", str(path)], check=False)
        subprocess.run([ruff, "format", "-q", str(path)], check=False)


# ───────────── gen-schemas ─────────────

SKIP_IN_INPUT = {"id", "tenant_id", "created_at", "updated_at", "extra"}
SKIP_IN_OUTPUT = {"tenant_id", "extra"}


def _type_name(column: Any) -> tuple[str, set[str]]:
    """Python type of a column for a schema, and the imports it needs."""
    from core.base.helpers import MoneyType

    if isinstance(column.type, MoneyType):
        return "Poisha", {"from core.base.helpers import Poisha"}
    try:
        py = column.type.python_type
    except NotImplementedError:
        return "Any", {"from typing import Any"}
    imports = {
        "UUID": "import uuid",
        "datetime": "from datetime import datetime",
        "date": "from datetime import date",
        "Decimal": "from decimal import Decimal",
    }
    name = {"UUID": "uuid.UUID"}.get(py.__name__, py.__name__)
    return name, ({imports[py.__name__]} if py.__name__ in imports else set())


def _schemas_for(model: type) -> tuple[str, set[str]]:
    columns: list[Any] = list(sa_inspect(model).columns)
    imports: set[str] = set()
    create, update, public = [], [], []
    for col in columns:
        type_name, needs = _type_name(col)
        imports |= needs
        has_default = col.default is not None or col.server_default is not None or col.nullable
        if col.key not in SKIP_IN_INPUT:
            optional = f"{type_name} | None = None" if has_default else type_name
            create.append(f"    {col.key}: {optional}")
            update.append(f"    {col.key}: {type_name} | None = None")
        if col.key not in SKIP_IN_OUTPUT:
            public.append(f"    {col.key}: {type_name}{' | None' if col.nullable else ''}")
    name = model.__name__
    code = (
        f"class {name}Create(BaseModel):\n" + ("\n".join(create) or "    pass") + "\n\n\n"
        f"class {name}Update(BaseModel):\n" + ("\n".join(update) or "    pass") + "\n\n\n"
        f"class {name}Public(BaseModel):\n    model_config = ConfigDict(from_attributes=True)\n\n"
        + "\n".join(public)
        + "\n"
    )
    return code, imports


def _merge(lines: Any) -> list[str]:
    """'from datetime import date' + 'from datetime import datetime' -> one line."""
    names: dict[str, set[str]] = {}
    for line in lines:
        module, name = line.removeprefix("from ").split(" import ")
        names.setdefault(module, set()).add(name)
    return [f"from {m} import {', '.join(sorted(n))}" for m, n in sorted(names.items())]


@app.command("gen-schemas")
def gen_schemas(
    name: Annotated[str, typer.Argument(help="Module name, e.g. orders")],
    *,
    write: Annotated[bool, typer.Option(help="Write contracts/schemas.py if missing")] = False,
    force: Annotated[bool, typer.Option(help="With --write: overwrite the file")] = False,
) -> None:
    """Create / Update / Public Pydantic schemas from a module's SQLAlchemy models.
    A starting point to edit by hand, not something generated at run time."""
    from core.base.model import BaseEntity

    models_module = importlib.import_module(f"modules.{name}.domain.models")
    models = [
        obj
        for _, obj in inspect.getmembers(models_module, inspect.isclass)
        if issubclass(obj, BaseEntity) and obj.__module__ == models_module.__name__
    ]
    if not models:
        raise typer.BadParameter(f"no tables in modules/{name}/domain/models.py")
    parts, imports = [], {"from pydantic import BaseModel, ConfigDict"}
    for model in models:
        code, needs = _schemas_for(model)
        parts.append(code)
        imports |= needs
    first_party = _merge(i for i in imports if i.startswith("from core"))
    std = sorted(i for i in imports if i.startswith("import ")) + _merge(
        i for i in imports if i.startswith("from ") and not i.startswith(("from core", "from pyd"))
    )
    header = '"""Made by `python manage.py gen-schemas`. Edit freely."""\n\n'
    text = header + "\n".join(std) + "\n\nfrom pydantic import BaseModel, ConfigDict\n\n"
    text += ("\n".join(first_party) + "\n\n" if first_party else "") + "\n"
    text += "\n\n".join(parts).rstrip() + "\n"
    target = MODULES / name / "contracts" / "schemas.py"
    if not write:
        typer.echo(text, nl=False)
        return
    if target.exists() and not force:
        raise typer.BadParameter(f"{target} exists; use --force to overwrite")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    _tidy(target)
    typer.echo(f"Wrote {target.relative_to(ROOT)}")


@app.command("remove-module", hidden=True)
def remove_module(name: str) -> None:
    """Delete modules/<name>/ (used when trying out new-module)."""
    shutil.rmtree(MODULES / name)


if __name__ == "__main__":
    app()
