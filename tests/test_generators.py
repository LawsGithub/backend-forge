import tempfile
from pathlib import Path

from backend_forge.generators.model import (
    generate_model,
    generate_schemas,
    generate_repository,
    generate_service,
    generate_api_routes,
)
from backend_forge.utils.template import EntityField, EntitySpec, EndpointSpec, ResourceSpec
from backend_forge.reviewers.security import SecurityReview, check_endpoint_security


def make_sample_entity() -> EntitySpec:
    return EntitySpec(
        name="User",
        table="users",
        fields=[
            EntityField(name="username", type_="str", max_length=64),
            EntityField(name="email", type_="str", max_length=128),
            EntityField(name="is_active", type_="bool", default="True"),
        ],
    )


def make_sample_resource() -> ResourceSpec:
    return ResourceSpec(
        name="User",
        entity=make_sample_entity(),
        endpoints=[
            EndpointSpec("get", "", "List users"),
            EndpointSpec("get", "/{id}", "Get user by ID"),
            EndpointSpec("post", "", "Create user"),
            EndpointSpec("put", "/{id}", "Update user"),
            EndpointSpec("delete", "/{id}", "Delete user"),
        ],
    )


class TestModelGenerator:
    def test_generate_model_contains_tablename(self):
        output = generate_model(make_sample_entity())
        assert "__tablename__" in output
        assert '"users"' in output or "'users'" in output

    def test_generate_model_contains_fields(self):
        output = generate_model(make_sample_entity())
        assert "username" in output
        assert "email" in output
        assert "is_active" in output

    def test_generate_model_has_primary_key(self):
        output = generate_model(make_sample_entity())
        assert "primary_key=True" in output


class TestSchemaGenerator:
    def test_generate_schemas_produces_create_and_response(self):
        output = generate_schemas(make_sample_entity())
        assert "UserCreate" in output
        assert "UserResponse" in output

    def test_generate_schemas_has_pydantic_import(self):
        output = generate_schemas(make_sample_entity())
        assert "from pydantic import" in output


class TestRepositoryGenerator:
    def test_generate_repository_has_crud(self):
        output = generate_repository(make_sample_entity())
        assert "get_by_id" in output
        assert "get_all" in output
        assert "create" in output
        assert "update" in output
        assert "delete" in output


class TestServiceGenerator:
    def test_generate_service_has_crud(self):
        output = generate_service(make_sample_entity())
        assert "Service:" in output
        assert "Repository" in output


class TestAPIGenerator:
    def test_generate_api_routes_has_router(self):
        resource = make_sample_resource()
        output = generate_api_routes(resource)
        assert "APIRouter" in output
        assert "/users" in output

    def test_generate_api_routes_has_methods(self):
        resource = make_sample_resource()
        output = generate_api_routes(resource)
        assert ".get(" in output
        assert ".post(" in output
        assert ".put(" in output
        assert ".delete(" in output


class TestSecurityReview:
    def test_empty_project_no_findings(self):
        with tempfile.TemporaryDirectory() as d:
            review = SecurityReview(d)
            findings = review.run()
            assert findings == []

    def test_clean_project_no_findings(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "app.py").write_text("x = 1\nprint(x)\n", encoding="utf-8")
            review = SecurityReview(d)
            findings = review.run()
            assert findings == []

    def test_sql_injection_detected(self):
        source = 'cursor.execute(f"SELECT * FROM users WHERE id = {user_id}")'
        issues = check_endpoint_security(source)
        assert len(issues) > 0
        assert any("sql injection" in i["issue"].lower() for i in issues)

    def test_dangerous_call_detected(self):
        source = "os.system('rm -rf /')"
        issues = check_endpoint_security(source)
        assert len(issues) > 0
