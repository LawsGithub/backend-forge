from typing import Optional

from backend_forge.utils.template import EntitySpec, EndpointSpec, ResourceSpec, pascal_case, snake_case, pluralize


def generate_model(entity: EntitySpec) -> str:
    lines = []
    lines.append(f"# models/{snake_case(entity.name)}.py")
    lines.append("from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text")
    lines.append("from sqlalchemy.orm import declarative_base")
    lines.append("from datetime import datetime")
    lines.append("")
    lines.append("Base = declarative_base()")
    lines.append("")
    lines.append(f"class {entity.name}(Base):")
    lines.append(f'    __tablename__ = "{entity.table}"')
    lines.append("")
    lines.append("    id = Column(Integer, primary_key=True, index=True, autoincrement=True)")
    for f in entity.fields:
        col_type = _map_type(f.type_)
        col_kwargs = ""
        if not f.nullable:
            col_kwargs += ", nullable=False"
        if f.default:
            col_kwargs += f", default={f.default}"
        if f.max_length and "String" in col_type:
            col_kwargs += f", length={f.max_length}"
        lines.append(f"    {f.name} = Column({col_type}{col_kwargs})")
    lines.append("    created_at = Column(DateTime, default=datetime.utcnow)")
    lines.append("    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)")
    return "\n".join(lines)


def generate_schemas(entity: EntitySpec) -> str:
    name = entity.name
    lines = [f"# schemas/{snake_case(name)}.py"]
    lines.append("from pydantic import BaseModel, Field")
    lines.append("from typing import Optional")
    lines.append("from datetime import datetime")
    lines.append("")
    lines.append(f"class {name}Base(BaseModel):")
    for f in entity.fields:
        type_hint = _map_pydantic_type(f.type_, f.nullable)
        field_kwargs = []
        if f.max_length:
            field_kwargs.append(f"max_length={f.max_length}")
        field_str = f"    {f.name}: {type_hint}"
        if field_kwargs:
            field_str += " = Field(" + ", ".join(field_kwargs) + ")"
        elif f.default:
            field_str += f" = {f.default}"
        lines.append(field_str)
    lines.append("")
    lines.append(f"class {name}Create({name}Base):")
    lines.append("    pass")
    lines.append("")
    lines.append(f"class {name}Update(BaseModel):")
    for f in entity.fields:
        lines.append(f"    {f.name}: Optional[{_map_pydantic_type(f.type_, nullable=True)}] = None")
    lines.append("")
    lines.append(f"class {name}Response({name}Base):")
    lines.append("    id: int")
    lines.append("    created_at: datetime")
    lines.append("    updated_at: datetime")
    lines.append("")
    lines.append("    class Config:")
    lines.append("        from_attributes = True")
    return "\n".join(lines)


def generate_repository(entity: EntitySpec) -> str:
    name = entity.name
    sn = snake_case(name)
    lines = [f"# repositories/{sn}_repo.py"]
    lines.append("from sqlalchemy.orm import Session")
    lines.append(f"from models.{sn} import {name}")
    lines.append("")
    lines.append(f"class {name}Repository:")
    lines.append(f"    def __init__(self, db: Session):")
    lines.append(f"        self.db = db")
    lines.append("")
    lines.append(f"    def get_by_id(self, id: int) -> {name} | None:")
    lines.append(f"        return self.db.query({name}).filter({name}.id == id).first()")
    lines.append("")
    lines.append(f"    def get_all(self, skip: int = 0, limit: int = 100) -> list[{name}]:")
    lines.append(f"        return self.db.query({name}).offset(skip).limit(limit).all()")
    lines.append("")
    lines.append(f"    def create(self, obj: {name}) -> {name}:")
    lines.append(f"        self.db.add(obj)")
    lines.append(f"        self.db.commit()")
    lines.append(f"        self.db.refresh(obj)")
    lines.append(f"        return obj")
    lines.append("")
    lines.append(f"    def update(self, obj: {name}, updates: dict) -> {name}:")
    lines.append(f"        for key, value in updates.items():")
    lines.append(f"            if value is not None:")
    lines.append(f"                setattr(obj, key, value)")
    lines.append(f"        self.db.commit()")
    lines.append(f"        self.db.refresh(obj)")
    lines.append(f"        return obj")
    lines.append("")
    lines.append(f"    def delete(self, obj: {name}) -> None:")
    lines.append(f"        self.db.delete(obj)")
    lines.append(f"        self.db.commit()")
    return "\n".join(lines)


def generate_service(entity: EntitySpec) -> str:
    name = entity.name
    sn = snake_case(name)
    plur = pluralize(sn)
    lines = [f"# services/{sn}_service.py"]
    lines.append("from sqlalchemy.orm import Session")
    lines.append("from typing import Optional")
    lines.append(f"from models.{sn} import {name}")
    lines.append(f"from repositories.{sn}_repo import {name}Repository")
    lines.append(f"from schemas.{sn} import {name}Create, {name}Update, {name}Response")
    lines.append("")
    lines.append(f"class {name}Service:")
    lines.append(f"    def __init__(self, db: Session):")
    lines.append(f"        self.repo = {name}Repository(db)")
    lines.append("")
    lines.append(f"    def get_{sn}(self, id: int) -> Optional[{name}]:")
    lines.append(f"        return self.repo.get_by_id(id)")
    lines.append("")
    lines.append(f"    def list_{plur}(self, skip: int = 0, limit: int = 100) -> list[{name}]:")
    lines.append(f"        return self.repo.get_all(skip, limit)")
    lines.append("")
    lines.append(f"    def create_{sn}(self, data: {name}Create) -> {name}:")
    lines.append(f"        obj = {name}(**data.model_dump())")
    lines.append(f"        return self.repo.create(obj)")
    lines.append("")
    lines.append(f"    def update_{sn}(self, id: int, data: {name}Update) -> Optional[{name}]:")
    lines.append(f"        obj = self.repo.get_by_id(id)")
    lines.append(f"        if not obj:")
    lines.append(f"            return None")
    lines.append(f"        return self.repo.update(obj, data.model_dump(exclude_unset=True))")
    lines.append("")
    lines.append(f"    def delete_{sn}(self, id: int) -> bool:")
    lines.append(f"        obj = self.repo.get_by_id(id)")
    lines.append(f"        if not obj:")
    lines.append(f"            return False")
    lines.append(f"        self.repo.delete(obj)")
    lines.append(f"        return True")
    return "\n".join(lines)


def generate_api_routes(resource: ResourceSpec) -> str:
    name = resource.entity.name
    sn = snake_case(name)
    plur = pluralize(sn)
    lines = [f"# api/{sn}.py"]
    lines.append("from fastapi import APIRouter, Depends, HTTPException, status")
    lines.append("from sqlalchemy.orm import Session")
    lines.append(f"from schemas.{sn} import {name}Create, {name}Update, {name}Response")
    lines.append(f"from services.{sn}_service import {name}Service")
    lines.append("from core.deps import get_db, get_current_user")
    lines.append("")
    lines.append(f"router = APIRouter(prefix='/{plur}', tags=['{name}'])")
    lines.append("")
    for ep in resource.endpoints:
        lines.append("")
        lines.append(f"@router.{ep.method}('{ep.path}')")
        param_str = _build_params(ep)
        resp_model = f"{name}Response" if not ep.response_schema else ep.response_schema
        lines.append(f"def {ep.summary.lower().replace(' ', '_').replace('-', '_')}({param_str}) -> {resp_model}:")
        lines.append(f'    """{ep.summary}."""')
        if ep.method == "get":
            if "{" in ep.path:
                lines.append(f"    obj = service.get_{sn}(id)")
                lines.append(f"    if not obj:")
                lines.append(f"        raise HTTPException(status_code=404, detail='{name} not found')")
                lines.append(f"    return obj")
            else:
                lines.append(f"    return service.list_{plur}(skip, limit)")
        elif ep.method == "post":
            lines.append(f"    return service.create_{sn}(data)")
        elif ep.method == "put" or ep.method == "patch":
            lines.append(f"    obj = service.update_{sn}(id, data)")
            lines.append(f"    if not obj:")
            lines.append(f"        raise HTTPException(status_code=404, detail='{name} not found')")
            lines.append(f"    return obj")
        elif ep.method == "delete":
            lines.append(f"    success = service.delete_{sn}(id)")
            lines.append(f"    if not success:")
            lines.append(f"        raise HTTPException(status_code=404, detail='{name} not found')")
            lines.append(f"    return {{'detail': 'deleted'}}")
    return "\n".join(lines)


def _map_type(type_str: str) -> str:
    mapping = {"int": "Integer", "str": "String", "bool": "Boolean", "float": "Float", "text": "Text", "datetime": "DateTime"}
    return mapping.get(type_str.lower(), "String")


def _map_pydantic_type(type_str: str, nullable: bool) -> str:
    mapping = {"int": "int", "str": "str", "bool": "bool", "float": "float", "text": "str", "datetime": "datetime"}
    base = mapping.get(type_str.lower(), "str")
    if nullable:
        return f"Optional[{base}]"
    return base


def _build_params(ep: EndpointSpec) -> str:
    parts = ["service: {name}Service = Depends()", "db: Session = Depends(get_db)"]
    if ep.auth_required:
        parts.insert(0, "current_user = Depends(get_current_user)")
    if "{" in ep.path:
        for param in _extract_path_params(ep.path):
            parts.insert(0, f"{param}: int")
    if ep.method in ("get", "delete") and "{" not in ep.path:
        parts.append("skip: int = 0, limit: int = 100")
    if ep.method in ("post", "put", "patch") and ep.request_schema:
        parts.append(f"data: {ep.request_schema}")
    return ", ".join(parts)


def _extract_path_params(path: str) -> "list[str]":
    import re
    return re.findall(r"\{(\w+)\}", path)
