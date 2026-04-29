from pathlib import Path
from typing import List, Dict, Union

from backend_forge.utils.template import (
    EntityField,
    EntitySpec,
    EndpointSpec,
    ResourceSpec,
    scan_python_file,
    SQL_INJECTION_PATTERNS,
    SECURITY_HEADERS,
    RESERVED_CHECK_FUNCTIONS,
)


class SecurityReview:
    """Static analysis security review for backend code."""

    def __init__(self, project_root: Union[str, Path]):
        self.root = Path(project_root)
        self.findings: List[Dict] = []

    def run(self) -> List[Dict]:
        self.findings.clear()
        for py_file in self.root.rglob("*.py"):
            self.findings.extend(scan_python_file(py_file))
        return self.findings

    def report(self) -> str:
        if not self.findings:
            return "No security issues found."
        lines = []
        lines.append(f"Found {len(self.findings)} potential issue(s):")
        for i, f in enumerate(self.findings, 1):
            sev = f["severity"].upper()
            lines.append(f"  [{i}] {sev} | line {f['line']}: {f['issue']}")
        return "\n".join(lines)


def check_endpoint_security(source: str) -> List[Dict]:
    issues = []
    for pattern in SQL_INJECTION_PATTERNS:
        for match in pattern.finditer(source):
            issues.append(
                {
                    "line": source[: match.start()].count("\n") + 1,
                    "severity": "high",
                    "issue": f"Potential SQL injection pattern: '{match.group()[:60]}...'",
                }
            )
    for lang, keywords in RESERVED_CHECK_FUNCTIONS.items():
        for kw in keywords:
            if kw in source:
                idx = source.index(kw)
                line_no = source[:idx].count("\n") + 1
                issues.append(
                    {
                        "line": line_no,
                        "severity": "medium",
                        "issue": f"Dangerous {lang} call detected: '{kw}'",
                    }
                )
    return issues


def generate_security_middleware_code() -> str:
    return '''# middleware/security.py
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Content-Security-Policy": "default-src 'self'",
    "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
    "X-XSS-Protection": "1; mode=block",
}

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response: Response = await call_next(request)
        for header, value in SECURITY_HEADERS.items():
            response.headers.setdefault(header, value)
        return response
'''
