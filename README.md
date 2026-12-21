# Shelf: case study starter repo

Start with the brief you were sent: it explains the tasks and how to submit. This repo holds everything the brief refers to.

| Folder or file | What's in it |
| --- | --- |
| `app/` | Shelf, a small Python (FastAPI) bookmarks API that stores data in SQLite, with tests |
| `web/` | A static front end that calls the API |
| `inherited/` | The previous deployment setup, for you to review (Part 3) |
| `seat/automation/` | EBS exports for Option A of Part 4 |
| `seat/findings/` | Security findings for Option B of Part 4 |
| `NOTES.md`, `REVIEW.md`, `TRIAGE.md` | Templates for your write-ups |


## Run it on your laptop

1. Start the API: see `app/README.md`.
2. In another terminal, serve the front end:

   ```sh
   cd web
   python3 -m http.server 5500
   ```

3. Open http://localhost:5500 and save a link.


## Running with Docker

From the repository root, start the complete application:

```sh
docker compose up --build
```

- Frontend: http://localhost:5500
- API: http://localhost:8000
- API health check: http://localhost:8000/health

The frontend is served by nginx and proxies `/api` requests to the API container.
Stop the application with 2 options:
`docker compose down`; the named `shelf-data` volume preserves SQLite data.
`docker compose down -v`: deleting the SQLite data.


## Where your work goes

Put your Dockerfile, compose file, `.github/workflows/` and Terraform wherever you think best, and say why in `NOTES.md`.
