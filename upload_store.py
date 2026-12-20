import hashlib
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from google import genai

ARTICLES_DIR = Path("data/articles")
STATE_FILE = Path("data/state.json")
DEFAULT_MODEL = "gemini-3.5-flash-lite"


def approx_chunks(text: str, chunk_chars: int = 1500) -> int:
    return max(1, (len(text) + chunk_chars - 1) // chunk_chars)


def load_state() -> dict:
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return {"store_name": None, "articles": {}}


def save_state(state: dict) -> None:
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")


def get_client() -> genai.Client:
    load_dotenv()
    api_key = os.getenv("API_KEY") or os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("Missing API_KEY or GEMINI_API_KEY")
    return genai.Client(api_key=api_key)


def ensure_store(client: genai.Client, state: dict) -> str:
    env_store = os.getenv("STORE_NAME")
    if env_store:
        state["store_name"] = env_store
        return env_store
    if state.get("store_name"):
        return state["store_name"]

    store = client.file_search_stores.create(config={"display_name": "optibot-mini-clone"})
    state["store_name"] = store.name
    return store.name


def sync_articles_to_gemini(client: genai.Client, state: dict) -> dict:
    files = sorted(ARTICLES_DIR.glob("*.md"))
    if not files:
        raise RuntimeError("No .md files in data/articles")

    use_file_search_store = hasattr(client, "file_search_stores")
    store_name = ensure_store(client, state) if use_file_search_store else None

    counts = {"added": 0, "updated": 0, "skipped": 0, "chunks_approx": 0}
    articles_state = state.setdefault("articles", {})

    for path in files:
        key = path.stem
        content = path.read_text(encoding="utf-8")
        digest = hashlib.sha256(content.encode("utf-8")).hexdigest()
        prev = articles_state.get(key)

        if prev and prev.get("hash") == digest:
            counts["skipped"] += 1
            continue

        if use_file_search_store and store_name:
            op = client.file_search_stores.upload_to_file_search_store(
                file=str(path),
                file_search_store_name=store_name,
                config={
                    "display_name": path.name,
                    "mime_type": "text/markdown",
                },
            )
            remote_ref = getattr(op, "name", path.name)
        else:
            uploaded = client.files.upload(
                file=str(path),
                config={"mime_type": "text/markdown"},
            )
            remote_ref = uploaded.name

        if prev:
            counts["updated"] += 1
        else:
            counts["added"] += 1

        counts["chunks_approx"] += approx_chunks(content)
        articles_state[key] = {
            "hash": digest,
            "path": str(path),
            "remote_ref": remote_ref,
        }

    save_state(state)
    return {
        "store_name": store_name,
        "total_files": len(files),
        "embedded_this_run": counts["added"] + counts["updated"],
        **counts,
    }


if __name__ == "__main__":
    try:
        client = get_client()
        state = load_state()
        summary = sync_articles_to_gemini(client, state)
        print(json.dumps(summary, indent=2, ensure_ascii=False))
    except Exception as exc:
        print(f"UPLOAD_ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
