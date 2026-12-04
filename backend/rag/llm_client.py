
import httpx


OLLAMA_BASE_URL = "http://127.0.0.1:11434"
OLLAMA_MODEL = "qwen2.5-coder:3b"


async def generate_response(
    prompt: str,
    system_prompt: str | None = None,
    temperature: float = 0.2,
    num_predict: int = 1024,
) -> str:
    """
    Generate a response using a locally running Ollama model.
    """

    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("Prompt cannot be empty")

    if not 0 <= temperature <= 2:
        raise ValueError("Temperature must be between 0 and 2")

    if num_predict <= 0:
        raise ValueError("num_predict must be positive")

    payload = {
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": temperature,
            "num_predict": num_predict,
            "num_ctx": 8192,
        },
    }

    if system_prompt:
        payload["system"] = system_prompt

    try:
        async with httpx.AsyncClient(timeout=180.0) as client:
            response = await client.post(
                f"{OLLAMA_BASE_URL}/api/generate",
                json=payload,
            )

            response.raise_for_status()

            data = response.json()

            generated_text = data.get("response", "").strip()

            if not generated_text:
                raise RuntimeError("Ollama returned an empty response")

            return generated_text

    except httpx.TimeoutException as exc:
        raise RuntimeError("Ollama request timed out") from exc

    except httpx.HTTPStatusError as exc:
        raise RuntimeError(
            f"Ollama returned HTTP {exc.response.status_code}"
        ) from exc

    except httpx.RequestError as exc:
        raise RuntimeError(
            f"Could not connect to Ollama: {exc}"
        ) from exc
