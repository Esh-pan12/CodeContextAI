
from backend.documentation.api_documentation import (
    generate_api_documentation,
)


def main():
    result = generate_api_documentation(
        repository_id=4,
        repository_name="CodeContext AI",
    )

    print("\nDOCUMENT TYPE:")
    print(result["document_type"])

    print("\nAPI ROUTES:")
    print(result["included_routes"])

    print("\nSCHEMAS:")
    print(result["included_schemas"])

    print("\nDOCUMENT PREVIEW:")
    print(result["content"][:5000])

    with open(
        "API Documentation.md",
        "w",
        encoding="utf-8",
    ) as file:
        file.write(result["content"])

    print("\nAPI Documentation.md generated successfully.")


if __name__ == "__main__":
    main()
