import sys
from pathlib import Path

import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from backend_forge.generators.model import (
    generate_model,
    generate_schemas,
    generate_repository,
    generate_service,
    generate_api_routes,
)
from backend_forge.reviewers.security import (
    SecurityReview,
    check_endpoint_security,
    generate_security_middleware_code,
)
from backend_forge.utils.template import EntityField, EntitySpec, EndpointSpec, ResourceSpec

console = Console()


@click.group()
@click.version_option()
def main():
    """Backend Forge — scaffolding and security review for layered backend architecture."""


@main.command()
@click.option("-n", "--name", required=True, help="Entity name (PascalCase)")
@click.option("-t", "--table", help="Table name (default: pluralized snake_case)")
@click.option(
    "-f",
    "--field",
    "fields",
    multiple=True,
    help="Fields in 'name:type' format (e.g. 'username:str' 'age:int')",
)
@click.option("-o", "--output", default=".", help="Output directory")
def scaffold(name: str, table, fields, output: str):
    """Generate a full CRUD module (model, schema, repo, service, api)."""
    if not fields:
        console.print("[red]At least one field is required.[/red]")
        sys.exit(1)

    entity_fields = []
    for f in fields:
        parts = f.split(":")
        field_name = parts[0]
        field_type = parts[1] if len(parts) > 1 else "str"
        entity_fields.append(EntityField(name=field_name, type_=field_type))

    entity = EntitySpec(
        name=name,
        table=table or _default_table(name),
        fields=entity_fields,
    )

    resource = ResourceSpec(
        name=name,
        entity=entity,
        endpoints=[
            EndpointSpec("get", "", f"List {name}s"),
            EndpointSpec("get", "/{id}", f"Get {name} by ID"),
            EndpointSpec("post", "", f"Create {name}"),
            EndpointSpec("put", "/{id}", f"Update {name}"),
            EndpointSpec("delete", "/{id}", f"Delete {name}"),
        ],
    )

    out_dir = Path(output)
    out_dir.mkdir(parents=True, exist_ok=True)

    files = {
        f"models/{_snake(name)}.py": generate_model(entity),
        f"schemas/{_snake(name)}.py": generate_schemas(entity),
        f"repositories/{_snake(name)}_repo.py": generate_repository(entity),
        f"services/{_snake(name)}_service.py": generate_service(entity),
        f"api/{_snake(name)}.py": generate_api_routes(resource),
    }

    for rel_path, content in files.items():
        full_path = out_dir / rel_path
        full_path.parent.mkdir(parents=True, exist_ok=True)
        full_path.write_text(content, encoding="utf-8")
        console.print(f"  [green][OK][/green] {full_path}")

    console.print(f"\n[bold green]Scaffolded '{name}' CRUD module.[/bold green]")


@main.command()
@click.argument("path", default=".")
def review(path: str):
    """Run security analysis on a Python project directory."""
    console.print(Panel.fit("[bold]Backend Forge — Security Review[/bold]"))
    reviewer = SecurityReview(path)
    findings = reviewer.run()

    if not findings:
        console.print("[green]No security issues found.[/green]")
        return

    table = Table(title="Security Findings")
    table.add_column("#", style="dim")
    table.add_column("Severity")
    table.add_column("Line")
    table.add_column("Issue")

    for i, f in enumerate(findings, 1):
        sev_color = "red" if f["severity"] == "high" else "yellow"
        table.add_row(str(i), f"[{sev_color}]{f['severity']}[/{sev_color}]", str(f["line"]), f["issue"])

    console.print(table)


@main.command()
def security_middleware():
    """Print a ready-to-use FastAPI security headers middleware."""
    console.print(Panel(generate_security_middleware_code(), title="security.py"))


@main.command()
@click.argument("source_file", type=click.Path(exists=True))
def check_endpoint(source_file: str):
    """Check a single Python file for endpoint-level security issues."""
    source = Path(source_file).read_text(encoding="utf-8")
    issues = check_endpoint_security(source)
    if not issues:
        console.print("[green]No issues detected.[/green]")
        return
    for f in issues:
        sev = f["severity"].upper()
        console.print(f"[red][{sev}][/red] line {f['line']}: {f['issue']}")


def _snake(name: str) -> str:
    import re
    return re.sub(r"(?<!^)(?=[A-Z])", "_", name).lower()


def _default_table(name: str) -> str:
    sn = _snake(name)
    if sn.endswith("s"):
        return sn + "es"
    if sn.endswith("y") and sn[-2] not in "aeiou":
        return sn[:-1] + "ies"
    return sn + "s"


if __name__ == "__main__":
    main()
