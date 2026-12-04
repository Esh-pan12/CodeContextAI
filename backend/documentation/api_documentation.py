
import ast
from pathlib import Path

from backend.documentation.source_analyzer import analyze_repository


HTTP_METHODS = {"get", "post", "put", "patch", "delete"}


def get_source_text(node):
    """Convert an AST node into readable Python source."""
    try:
        return ast.unparse(node)
    except Exception:
        return "Not established"


def get_decorator_call(function_node, method):
    """Find the FastAPI route decorator for a specific HTTP method."""

    for decorator in function_node.decorator_list:
        if not isinstance(decorator, ast.Call):
            continue

        func = decorator.func

        if (
            isinstance(func, ast.Attribute)
            and func.attr.lower() == method.lower()
        ):
            return decorator

    return None


def get_keyword_value(decorator, keyword_name):
    """Extract a keyword argument from a decorator."""

    if decorator is None:
        return None

    for keyword in decorator.keywords:
        if keyword.arg == keyword_name:
            return get_source_text(keyword.value)

    return None


def extract_schema_models(schemas_path):
    """Extract Pydantic model fields from schemas.py."""

    if not schemas_path.exists():
        return {}

    tree = ast.parse(
        schemas_path.read_text(encoding="utf-8")
    )

    models = {}

    for node in tree.body:
        if not isinstance(node, ast.ClassDef):
            continue

        is_model = any(
            (
                isinstance(base, ast.Name)
                and base.id == "BaseModel"
            )
            or (
                isinstance(base, ast.Attribute)
                and base.attr == "BaseModel"
            )
            for base in node.bases
        )

        if not is_model:
            continue

        fields = []

        for statement in node.body:
            if isinstance(statement, ast.AnnAssign):
                if isinstance(statement.target, ast.Name):
                    field_name = statement.target.id
                    field_type = get_source_text(
                        statement.annotation
                    )

                    default = (
                        get_source_text(statement.value)
                        if statement.value is not None
                        else "Required"
                    )

                    fields.append({
                        "name": field_name,
                        "type": field_type,
                        "default": default,
                    })

            elif isinstance(statement, ast.Assign):
                for target in statement.targets:
                    if isinstance(target, ast.Name):
                        fields.append({
                            "name": target.id,
                            "type": "Not explicitly annotated",
                            "default": get_source_text(
                                statement.value
                            ),
                        })

        models[node.name] = fields

    return models


def extract_route_functions(main_path):
    """Extract FastAPI route handler details from main.py."""

    if not main_path.exists():
        raise FileNotFoundError(
            f"FastAPI source file not found: {main_path}"
        )

    source = main_path.read_text(encoding="utf-8")
    tree = ast.parse(source)

    route_functions = {}

    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue

        for decorator in node.decorator_list:
            if not isinstance(decorator, ast.Call):
                continue

            func = decorator.func

            if not isinstance(func, ast.Attribute):
                continue

            method = func.attr.lower()

            if method not in HTTP_METHODS:
                continue

            route_path = (
                get_source_text(decorator.args[0])
                if decorator.args
                else "Unknown path"
            )

            route_functions[node.name] = {
                "method": method.upper(),
                "path": route_path,
                "function": node,
                "response_model": get_keyword_value(
                    decorator, "response_model"
                ),
                "declared_status_code": get_keyword_value(
                    decorator, "status_code"
                ),
            }

    return route_functions


def extract_parameters(function_node, route_path, schema_models):
    """Classify handler parameters using their signatures."""

    path_names = {
        part.strip("{}")
        for part in route_path.split("/")
        if part.startswith("{") and part.endswith("}")
    }

    parameters = []

    for argument in function_node.args.args:
        name = argument.arg

        if name in {"self", "cls"}:
            continue

        annotation = (
            get_source_text(argument.annotation)
            if argument.annotation
            else "Not annotated"
        )

        default = None

        if argument in function_node.args.defaults:
            default = get_source_text(
                function_node.args.defaults[
                    function_node.args.defaults.index(argument)
                ]
            )

        # Align positional defaults with their arguments.
        all_args = function_node.args.args
        defaults = function_node.args.defaults
        default_start = len(all_args) - len(defaults)

        for index, current_arg in enumerate(all_args):
            if current_arg.arg == name and index >= default_start:
                default = get_source_text(
                    defaults[index - default_start]
                )
                break

        if name in path_names:
            location = "Path parameter"
        elif name.lower() in {"db", "current_user"} or (
            default and "Depends" in default
        ):
            location = "Dependency injection"
        elif annotation.split(".")[-1] in schema_models:
            location = "Request body"
        elif default and any(
            item in default
            for item in ("Query(", "Header(", "Cookie(", "Path(")
        ):
            location = "Declared FastAPI parameter"
        else:
            location = "Parameter (location inferred from signature)"

        parameters.append({
            "name": name,
            "type": annotation,
            "location": location,
            "default": default or "No default specified",
        })

    return parameters


def extract_http_exceptions(function_node):
    """Separate static and dynamic HTTPException status codes."""

    static_statuses = set()
    dynamic_statuses = set()

    for node in ast.walk(function_node):
        if not isinstance(node, ast.Call):
            continue

        func = node.func

        is_http_exception = (
            isinstance(func, ast.Name)
            and func.id == "HTTPException"
        ) or (
            isinstance(func, ast.Attribute)
            and func.attr == "HTTPException"
        )

        if not is_http_exception:
            continue

        for keyword in node.keywords:
            if keyword.arg == "status_code":
                value = keyword.value

                if isinstance(value, ast.Constant) and isinstance(value.value, int):
                    static_statuses.add(str(value.value))
                else:
                    dynamic_statuses.add(get_source_text(value))

    return {
        "static": sorted(static_statuses),
        "dynamic": sorted(dynamic_statuses),
    }

def generate_api_documentation(
    repository_id: str | int,
    repository_name: str,
) -> dict:
    """Generate API documentation from actual FastAPI source."""

    if repository_id is None:
        raise ValueError("Repository ID is required")

    if not repository_name or not repository_name.strip():
        raise ValueError("Repository name is required")

    # Step 1: Analyze indexed repository.
    analysis = analyze_repository(repository_id)

    routes = analysis.get("api_routes", [])

    if not routes:
        raise ValueError("No API routes found in the repository")

    # Step 2: Locate actual source files.
    project_root = Path(__file__).resolve().parents[2]

    main_path = project_root / "backend" / "main.py"
    schemas_path = project_root / "backend" / "schemas.py"

    route_functions = extract_route_functions(main_path)
    schema_models = extract_schema_models(schemas_path)

    # Step 3: Build Markdown documentation.
    lines = [
        "# API Documentation",
        "",
        f"**Project:** {repository_name}",
        "",
        "## 1. Introduction",
        "",
        (
            "This document describes the FastAPI endpoints identified "
            "in the repository's backend application."
        ),
        "",
        (
            "Endpoint methods, paths, handler names, parameters, "
            "response models and source references are extracted "
            "from the available backend source code."
        ),
        "",
        "## 2. API Summary",
        "",
        f"- **Total detected routes:** {len(routes)}",
        f"- **Pydantic models detected:** {len(schema_models)}",
        "",
        "## 3. API Endpoint Details",
        "",
    ]

    sorted_routes = sorted(
        routes,
        key=lambda route: (
            route.get("path", ""),
            route.get("method", ""),
        ),
    )

    for index, route in enumerate(sorted_routes, start=1):
        method = route.get("method", "UNKNOWN").upper()
        path = route.get("path", "Unknown path")
        function_name = route.get(
            "function_name", "Unknown handler"
        )

        handler = route_functions.get(function_name)

        lines.extend([
            f"### 3.{index} `{method} {path}`",
            "",
            f"- **HTTP Method:** {method}",
            f"- **Endpoint:** `{path}`",
            f"- **Handler:** `{function_name}`",
        ])

        if handler is None:
            lines.extend([
                "",
                "Handler implementation details could not be "
                "located in the current main.py source.",
                "",
            ])
            continue

        function_node = handler["function"]

        lines.append(
            f"- **Source lines:** "
            f"{function_node.lineno}-{function_node.end_lineno}"
        )

        response_model = handler["response_model"]

        if response_model:
            lines.append(
                f"- **Declared response model:** `{response_model}`"
            )
        else:
            lines.append(
                "- **Declared response model:** "
                "Not specified in the route decorator"
            )

        declared_status = handler["declared_status_code"]

        if declared_status:
            lines.append(
                f"- **Declared success status:** `{declared_status}`"
            )

        # Parameters.
        parameters = extract_parameters(
            function_node,
            path,
            schema_models,
        )

        lines.extend([
            "",
            "#### Parameters",
            "",
        ])

        if parameters:
            lines.extend([
                "| Name | Type | Location | Default |",
                "|---|---|---|---|",
            ])

            for parameter in parameters:
                lines.append(
                    f"| `{parameter['name']}` "
                    f"| `{parameter['type']}` "
                    f"| {parameter['location']} "
                    f"| `{parameter['default']}` |"
                )
        else:
            lines.append("No handler parameters detected.")

        # Request body model fields.
        request_models = [
            parameter["type"].split(".")[-1]
            for parameter in parameters
            if parameter["type"].split(".")[-1] in schema_models
        ]

        for model_name in request_models:
            lines.extend([
                "",
                f"#### Request Schema: `{model_name}`",
                "",
                "| Field | Type | Default / Requirement |",
                "|---|---|---|",
            ])

            for field in schema_models[model_name]:
                lines.append(
                    f"| `{field['name']}` "
                    f"| `{field['type']}` "
                    f"| `{field['default']}` |"
                )

        # Response model fields.
        if response_model:
            response_name = response_model.split(".")[-1]

            if response_name in schema_models:
                lines.extend([
                    "",
                    f"#### Response Schema: `{response_name}`",
                    "",
                    "| Field | Type | Default / Requirement |",
                    "|---|---|---|",
                    "",
                ])

                for field in schema_models[response_name]:
                    lines.append(
                        f"| `{field['name']}` "
                        f"| `{field['type']}` "
                        f"| `{field['default']}` |"
                    )

                # Explicit HTTP exceptions.
        exceptions = extract_http_exceptions(function_node)

        lines.extend([
            "",
            "#### Explicit HTTP Error Statuses",
            "",
        ])

        if exceptions["static"]:
            for status in exceptions["static"]:
                lines.append(f"- Static status code: `{status}`")
        else:
            lines.append("No static HTTP error status codes detected.")

        for expression in exceptions["dynamic"]:
            lines.append(
                f"- Dynamic status code expression: `{expression}`"
            )

        lines.append("")

    # Step 4: Document available schemas.
    lines.extend([
        "## 4. Available Request and Response Models",
        "",
    ])

    if schema_models:
        for model_name, fields in sorted(schema_models.items()):
            lines.extend([
                f"### {model_name}",
                "",
            ])

            if fields:
                lines.extend([
                    "| Field | Type | Default / Requirement |",
                    "|---|---|---|",
                ])

                for field in fields:
                    lines.append(
                        f"| `{field['name']}` "
                        f"| `{field['type']}` "
                        f"| `{field['default']}` |"
                    )
            else:
                lines.append("No fields detected.")

            lines.append("")
    else:
        lines.append(
            "No Pydantic BaseModel classes were detected in schemas.py."
        )
        lines.append("")

    # Step 5: Scope and limitations.
    lines.extend([
        "## 5. Documentation Scope and Limitations",
        "",
        "- Endpoint paths and methods are extracted from FastAPI decorators.",
        "- Handler parameters are extracted from Python function signatures.",
        "- Pydantic fields are extracted from schemas.py.",
        "- Explicit HTTPException status codes are listed where detected.",
        (
            "- This static analysis does not establish every possible "
            "runtime response or error condition."
        ),
        (
            "- Authentication and authorization requirements are not "
            "assumed unless explicitly established by the source."
        ),
        (
            "- Nested models, inherited fields, dynamically generated "
            "schemas and complex validation rules may require additional "
            "inspection."
        ),
        "",
        "---",
        "",
        "*Generated by CodeContext AI from the available repository source.*",
    ])

    content = "\n".join(lines)

    return {
        "repository_id": str(repository_id),
        "repository_name": repository_name,
        "document_type": "api_documentation",
        "content": content,
        "included_routes": len(routes),
        "included_schemas": len(schema_models),
    }
