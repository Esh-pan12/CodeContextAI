
import asyncio

from backend.rag.llm_client import generate_response


async def main():
    response = await generate_response(
        prompt="Explain what a Python function is in 3 sentences."
    )

    print("\nOllama response:\n")
    print(response)


if __name__ == "__main__":
    asyncio.run(main())
