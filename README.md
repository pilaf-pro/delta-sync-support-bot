# Delta Sync Support Bot

Automated Markdown scraper and Gemini delta-sync pipeline for support docs.

## Setup & Local Run

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.sample .env
python3 main.py
python3 test_assistant.py "How do I add a YouTube video?"
```

## Environment Variables

### App / Fly.io Machine Secrets & Vars

- `GEMINI_API_KEY`: Required Gemini API key (do not commit or print in demos).
- `STORE_NAME`: Target File Search Store resource name (e.g., `fileSearchStores/optibotminiclone-4v6gp6to1zvr`).
- `ARTICLE_LIMIT`: _(Planned)_ Optional batch-size override; currently hardcoded to `40`.

### GitHub Actions Secrets

- `FLY_API_TOKEN`: Token used by `.github/workflows/daily-sync.yml` to trigger `fly machine start d8de064b726228 --app delta-bot-sync-9f2` and read logs.

## Chunking & Delta-Sync

- Normalized Markdown with `Article URL` metadata.
- SHA-256 delta tracking in `data/state.json` (`added`, `updated`, `skipped`).
- Approx chunking ~1,500 chars/chunk for logging.

## Docker (Single Run, Exit 0)

```bash
docker build -t delta-bot .
set -a && source .env && set +a
docker run --rm \
  -e GEMINI_API_KEY="$GEMINI_API_KEY" \
  -e STORE_NAME="$STORE_NAME" \
  delta-bot
```

## Daily Job, Schedule & Logs

- Deployment target: Fly.io Machine (`delta-bot-sync-9f2`, `d8de064b726228`, `sin`, `shared-cpu-1x:256MB`, `--restart no`, exit 0).
- Automation / Scheduler: Triggered daily via GitHub Actions (`.github/workflows/daily-sync.yml`, `schedule` cron `"0 0 * * *"` + `workflow_dispatch`), which installs `flyctl` and calls `fly machine start d8de064b726228 --app delta-bot-sync-9f2`. The machine exits back to `stopped` after syncing, avoiding a 24/7 always-on VM or extra Machine quota slots (org cap: 3 Machines).
- Log artifacts: Each workflow run fetches Fly logs (`--no-tail`) and uploads `daily-sync-log` (`logs/sync.log`) as a GitHub Actions artifact.
- Code update reminder: `fly machine start` runs the image already on `d8de064b726228`—redeploy/update the Machine before relying on the scheduled trigger after editing `main.py` or `Dockerfile`.
- Latest verified run: 40 articles scraped, `added: 0`, `updated: 0`, `skipped: 40`, `store_name: fileSearchStores/optibotminiclone-4v6gp6to1zvr`.
- Machines & Logs: [https://fly.io/apps/delta-bot-sync-9f2/machines/](https://fly.io/apps/delta-bot-sync-9f2/machines/) (org login required).
- Note: Ephemeral RAG verification logs (`test_assistant.py`) are captured from CLI output (`assets/demo2.png`) because `--rm` machines are removed after exit.

```bash
fly logs --app delta-bot-sync-9f2
fly machine run . --app delta-bot-sync-9f2 --region sin --rm \
  --entrypoint python3 -- test_assistant.py "How do I add a YouTube video?"
fly machine list --app delta-bot-sync-9f2
```

## Screenshots

- Local / RAG output:
  ![Demo](assets/demo.png)
- Fly.io CLI logs (`main.py` & ephemeral `test_assistant.py`):
  ![Fly.io Logs](assets/demo2.png)

## Configuration & Future Improvements

- **Article batch limit:** Currently hardcoded to `40` in `main.py` (`scrape_to_files(limit=40)`) and defaulted to `40` in `scraper.py` (`fetch_articles` / `scrape_to_files`) for predictable demo and review runs.
- **Planned env support:** Future iterations can expose `ARTICLE_LIMIT` (defaulting to `40`) via environment variables so batch size can be adjusted per run without rebuilding the Docker image. Avoid introducing duplicate limit variables (such as `SCRAPER_LIMIT`) to prevent conflicting overrides.
