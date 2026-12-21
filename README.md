# Delta Sync Support Bot

Automated Markdown scraper and Gemini File Search delta-sync pipeline for OptiSigns support docs.

## Setup & Local Run

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.sample .env
python3 main.py
python3 test_assistant.py "How do I add a YouTube video?"
```

## Environment Variables

- `GEMINI_API_KEY`: Gemini API key (do not commit or print).
- `STORE_NAME`: Target File Search Store (e.g., `fileSearchStores/optibotminiclone-4v6gp6to1zvr`).
- `FLY_API_TOKEN`: GitHub Actions secret for `.github/workflows/daily-sync.yml`.

## Chunking & API Sync

- Normalized Markdown with `Article URL` metadata; SHA-256 delta tracking in `data/state.json` (`added`, `updated`, `skipped`).
- Programmatic upload via Gemini File Search Store API; logs `total_files`, `embedded_this_run`, and approximate chunks (`~1,500` chars/chunk).

## Docker & Fly.io

```bash
docker build -t delta-bot .
set -a && source .env && set +a
docker run --rm -e GEMINI_API_KEY="$GEMINI_API_KEY" -e STORE_NAME="$STORE_NAME" delta-bot
fly logs --app delta-bot-sync-9f2
fly machine run . --app delta-bot-sync-9f2 --region sin --rm \
  --entrypoint python3 -- test_assistant.py "How do I add a YouTube video?"
fly machine list --app delta-bot-sync-9f2
```

## Daily Job & Logs

- **Logs:** [Daily Delta Sync Workflow](https://github.com/pilaf-pro/delta-sync-support-bot/actions/workflows/daily-sync.yml) (artifact: `daily-sync-log`, `logs/sync.log`).
- **Schedule:** `.github/workflows/daily-sync.yml` (`0 0 * * *` + `workflow_dispatch`) starts Fly Machine `d8de064b726228` (`delta-bot-sync-9f2`, `sin`), syncs up to 40 articles per run (`added: 0`, `updated: 0`, `skipped: 40`), then stops. Manual redeploy required after editing `main.py` or `Dockerfile` (workflow only starts existing image).
- **Dashboard (org login required):** [Fly.io Machines](https://fly.io/apps/delta-bot-sync-9f2/machines/).

## Screenshots

- Assistant answer & citations: ![Demo](assets/demo.png)
- CLI / Fly.io verification logs: ![Fly.io Logs](assets/demo2.png)
