# Delta Sync Support Bot

Automated Markdown scraper and Gemini delta-sync pipeline for support docs.

## Setup & Local Run

python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.sample .env
python3 main.py
python3 test_assistant.py "How do I add a YouTube video?"

## Chunking & Delta-Sync

- Normalized Markdown with Article URL metadata.
- SHA-256 delta tracking in data/state.json (added, updated, skipped).
- Approx chunking ~1,500 chars/chunk for logging.

## Docker (Single Run, Exit 0)

docker build -t delta-bot .
set -a && source .env && set +a
docker run --rm \
 -e GEMINI_API_KEY="$GEMINI_API_KEY" \
 -e STORE_NAME="fileSearchStores/optibotminiclone-4v6gp6to1zvr" \
 delta-bot

## Daily Job & Logs

- Scheduled job: Fly.io Machine (`delta-bot-sync-9f2`, `d8de064b726228`, `sin`, daily, `--restart no`, exit 0).
- Latest verified run: 40 articles scraped, `skipped: 40`, `store_name: fileSearchStores/optibotminiclone-4v6gp6to1zvr`.
- Machines & Logs: https://fly.io/apps/delta-bot-sync-9f2/machines/
- Note: Ephemeral RAG verification logs (`test_assistant.py`) are captured from CLI output (`assets/demo2.png`) because `--rm` machines are removed after exit.

## Screenshots

- Local / RAG output:
  ![Demo](assets/demo.png)
- Fly.io CLI logs (`main.py` & ephemeral `test_assistant.py`):
  ![Fly.io Logs](assets/demo2.png)
