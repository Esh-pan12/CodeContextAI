import asyncio
from pathlib import Path

from backend.documentation.project_summary import generate_project_summary


async def main():
    result = await generate_project_summary(
        repository_id=4,
        repository_name="CodeContext AI"
    )

    output_dir = Path("backend/documentation/generated")
    output_dir.mkdir(parents=True, exist_ok=True)

    output_file = output_dir / "Project Overview.md"
    output_file.write_text(result["content"], encoding="utf-8")

    print("Documentation generated successfully!")
    print(f"Saved to: {output_file}")
    print(f"Included files: {result['included_files']}")
    print(f"Included chunks: {result['included_chunks']}")


asyncio.run(main())
