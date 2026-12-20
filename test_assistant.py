import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types

STATE_FILE = Path("data/state.json")
DEFAULT_MODEL = "gemini-3.5-flash-lite"

SYSTEM_PROMPT = """You are OptiBot, the customer-support bot for OptiSigns.com.
Tone: helpful, factual, concise.
Only answer using the uploaded docs.
Max 5 bullet points; else link to the doc.
Cite up to 3 "Article URL:" lines per reply."""


def get_client() -> genai.Client:
    load_dotenv()
    api_key = os.getenv("API_KEY") or os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("Missing API_KEY or GEMINI_API_KEY")
    return genai.Client(api_key=api_key)


def normalize_file_uri(ref: str) -> str:
    ref = ref.strip()
    if ref.startswith("https://generativelanguage.googleapis.com/files/"):
        return ref
    if "/files/" in ref:
        file_id = ref.split("/files/", 1)[1].lstrip("/")
        return f"https://generativelanguage.googleapis.com/files/{file_id}"
    if ref.startswith("files/"):
        file_id = ref.split("/", 1)[1]
        return f"https://generativelanguage.googleapis.com/files/{file_id}"
    if ref.startswith("http://") or ref.startswith("https://"):
        return ref
    return f"https://generativelanguage.googleapis.com/files/{ref}"


def load_file_refs(client: genai.Client, limit: int = 40) -> list:
    if STATE_FILE.exists():
        state = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        parts = []
        for info in list(state.get("articles", {}).values())[:limit]:
            ref = info.get("remote_ref")
            if ref and ("files/" in ref or ref.startswith("http")):
                parts.append(
                    types.Part.from_uri(
                        file_uri=normalize_file_uri(ref),
                        mime_type="text/markdown",
                    )
                )
        if parts:
            return parts

    # Fallback: lấy trực tiếp danh sách file đã upload trên Gemini File API
    files = list(client.files.list())[:limit]
    return files


def ask_optibot(question: str, model: str = DEFAULT_MODEL) -> str:
    client = get_client()
    file_refs = load_file_refs(client)
    contents = [*file_refs, question]

    resp = client.models.generate_content(
        model=model,
        contents=contents,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            temperature=0.2,
        ),
    )
    return resp.text or ""


if __name__ == "__main__":
    question = " ".join(sys.argv[1:]).strip() or "How do I add a YouTube video?"
    try:
        answer = ask_optibot(question)
        print(answer)
    except Exception as exc:
        print(f"TEST_ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
