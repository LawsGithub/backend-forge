# Backend Forge

AI-assisted backend scaffolding and security review CLI for layered architecture. Generate production-ready CRUD modules with Controller → Service → Repository layering, then run automated security analysis on the output.

## Features

- **Scaffold** — Generate a full CRUD module (SQLAlchemy model, Pydantic schemas, Repository, Service, FastAPI routes) from a single command
- **Security Review** — Static analysis that detects SQL injection patterns, dangerous system calls, and missing security headers
- **Layered Architecture** — All generated code follows Controller → Service → Repository pattern out of the box
- **Pluggable** — Generators and reviewers can be extended with custom templates and rules

## Install

```bash
pip install git+https://github.com/redlaw1002/backend-forge.git
```

Or locally:

```bash
git clone https://github.com/redlaw1002/backend-forge.git
cd backend-forge
pip install -e .
```

## Usage

### Scaffold a CRUD module

```bash
backend-forge scaffold -n Order -f "product_id:int" -f "quantity:int" -f "status:str" -o ./output
```

This generates:

```
output/
├── models/order.py          # SQLAlchemy model
├── schemas/order.py         # Pydantic request/response schemas
├── repositories/order_repo.py  # Data access layer
├── services/order_service.py   # Business logic layer
└── api/order.py             # FastAPI router
```

### Run security review

```bash
backend-forge review ./src
```

Example output:

```
Found 2 potential issue(s):
  [1] HIGH  | line 42: f-string used in SQL execute — SQL injection risk
  [2] MEDIUM | line 87: Dangerous os call detected: 'rm -rf'
```

### Check a single file

```bash
backend-forge check-endpoint api/order.py
```

### Generate security middleware

```bash
backend-forge security-middleware
```

Prints a ready-to-use FastAPI security headers middleware.

## Requirements

- Python 3.10+
- FastAPI / SQLAlchemy (for generated code)
- Pydantic v2

## License

MIT
