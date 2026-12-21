# Shelf

A small bookmarks API. It stores links in SQLite and has three endpoints:

| Method | Path | What it does |
| --- | --- | --- |
| `GET` | `/health` | Returns `{"status": "ok"}` and the version |
| `GET` | `/api/links` | Lists saved links, newest first |
| `POST` | `/api/links` | Saves a link: `{"url": "https://…", "title": "…"}` |

## Run it on your laptop

You need Python 3.9 or later.

```sh
cd app
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
./run-local.sh
```

Shelf is now on port 8000. Check it with `curl localhost:8000/health`.

To run the API and containerized frontend together, use Docker Compose from the repository root:

```sh
docker compose up --build
```

Open http://localhost:5500. The frontend container proxies `/api` requests to the API container.

## Run the tests

```sh
pip install -r requirements-dev.txt
pytest
```

## Settings

Shelf reads its settings from environment variables. See `shelf/config.py`.
