import re
import ast
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional, List, Dict


@dataclass
class EntityField:
    name: str
    type_: str
    nullable: bool = False
    default: Optional[str] = None
    max_length: Optional[int] = None


@dataclass
class EntitySpec:
    name: str
    table: str
    fields: List[EntityField] = field(default_factory=list)


@dataclass
class EndpointSpec:
    method: str
    path: str
    summary: str
    request_schema: Optional[str] = None
    response_schema: Optional[str] = None
    auth_required: bool = True


@dataclass
class ResourceSpec:
    name: str
    entity: EntitySpec
    endpoints: List[EndpointSpec] = field(default_factory=list)


PARAM_PATTERN = re.compile(r"\{(\w+)\}")

RESERVED_CHECK_FUNCTIONS = {
    "python": ["eval", "exec", "compile", "__import__", "open"],
    "sql": ["DROP TABLE", "DELETE FROM", "TRUNCATE", "xp_cmdshell"],
    "os": ["rm -rf", "sudo ", "chmod 777", "/dev/null"],
}

SECURITY_HEADERS = [
    ("X-Content-Type-Options", "nosniff"),
    ("X-Frame-Options", "DENY"),
    ("Content-Security-Policy", "default-src 'self'"),
    ("Strict-Transport-Security", "max-age=31536000; includeSubDomains"),
    ("X-XSS-Protection", "1; mode=block"),
]

SQL_INJECTION_PATTERNS = [
    re.compile(p, re.IGNORECASE)
    for p in [
        r"execute\s*\(\s*f['\"]",
        r"\.execute\s*\(\s*['\"].*%",
        r"cursor\.execute\s*\(\s*['\"].*\+",
        r"f['\"]\s*.*\b(SELECT|INSERT|UPDATE|DELETE|DROP)\b",
    ]
]


def pascal_case(snake: str) -> str:
    return "".join(w.capitalize() for w in snake.split("_"))


def snake_case(camel: str) -> str:
    return re.sub(r"(?<!^)(?=[A-Z])", "_", camel).lower()


def pluralize(name: str) -> str:
    if name.endswith("s"):
        return name + "es"
    if name.endswith("y") and name[-2] not in "aeiou":
        return name[:-1] + "ies"
    return name + "s"


def extract_path_params(path: str) -> List[str]:
    return PARAM_PATTERN.findall(path)


def scan_python_file(path: Path) -> List[Dict]:
    issues = []
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                if (
                    isinstance(node.func, ast.Attribute)
                    and node.func.attr == "execute"
                ):
                    if node.args:
                        first = node.args[0]
                        if isinstance(first, ast.JoinedStr):
                            issues.append(
                                {
                                    "line": node.lineno,
                                    "severity": "high",
                                    "issue": "f-string used in SQL execute — SQL injection risk",
                                }
                            )
    except SyntaxError:
        pass
    return issues
