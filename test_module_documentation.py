
from backend.documentation.module_documentation import (
    generate_module_documentation,
)


def main():
    result = generate_module_documentation(
        repository_id=4,
        repository_name="CodeContext AI",
    )

    print("\nDOCUMENT TYPE:")
    print(result["document_type"])

    print("\nMODULE COUNT:")
    print(result["module_count"])

    print("\nEXTRACTED ELEMENT COUNT:")
    print(result["element_count"])

    print("\nAPI ROUTE COUNT:")
    print(result["api_route_count"])

    print("\nDOCUMENT PREVIEW:")
    print(result["content"][:4000])

    with open(
        "Module Documentation.md",
        "w",
        encoding="utf-8",
    ) as file:
        file.write(result["content"])

    print("\nModule Documentation.md generated successfully.")


if __name__ == "__main__":
    main()
