
import asyncio

from backend.rag.rag_service import (
    retrieve_context,
    answer_repository_question,
)


async def main():

    question = "How does the system generate and store embeddings for repository code chunks?"

    result = await answer_repository_question(
        query=question,
        repository_id=4,
        n_results=10,
    )

    debug_retrieval = retrieve_context(
        query=question,
        repository_id=4,
        n_results=10,
    )

    print("\nDEBUG: RETRIEVAL QUALITY")

    for chunk in debug_retrieval["sources"]:
        print({
            "file": chunk["file_path"],
            "element": chunk["element_name"],
            "distance": chunk.get("distance"),
        })

    print("\nDEBUG: RETRIEVED CONTEXT")
    print(debug_retrieval["context"])

    print("\nQUESTION:")
    print(result["query"])

    print("\nGENERATED ANSWER:")
    print(result["answer"])

    print("\nRETRIEVED CHUNKS:")
    print(result["retrieved_chunks"])

    print("\nSTRUCTURED CLAIMS:")

    for index, claim in enumerate(result["claims"], start=1):
        print(f"\nClaim {index}:")
        print(claim["text"])

        print("Sources:")

        for source in claim["sources"]:
            print(
                f"- [SOURCE {source['source_id']}] "
                f"{source['file_path']} "
                f"(lines {source['start_line']}-{source['end_line']})"
            )

    print("\nSTRUCTURED VALIDATION:")
    print(result["structured_validation"])

    print("\nRETRY ATTEMPTED:")
    print(result["retry_attempted"])
    print("\nEVIDENCE FOUND:")
    print(result["evidence_found"])


if __name__ == "__main__":
    asyncio.run(main())
