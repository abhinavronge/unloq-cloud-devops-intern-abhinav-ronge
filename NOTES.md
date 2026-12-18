# Notes

## Decisions and trade-offs

## Part 1 incident note

What you saw, how you found the cause, and how you fixed it.

### Initial application verification

- Set up an isolated Python 3.12.10 virtual environment using `venv`.
- Installed the application and development dependencies from the supplied requirements files.
- Ran the existing test suite: all 5 tests passed.
- Started the FastAPI application locally using Uvicorn on port 8000.
- Verified the `/health` endpoint returned HTTP 200 with status `ok`.
- Verified the POST and GET `/api/links` endpoints by creating and retrieving a bookmark.
- No changes were made to the original application code during baseline verification.


### Docker containerisation

- Created a Dockerfile using `python:3.12-slim` and installed the application dependencies.
- Configured the API to listen on `0.0.0.0:8000` so it is accessible outside the container.
- Ran the application as a non-root user.
- Used a Docker named volume mounted at `/data` to persist the SQLite database.
- Added a Docker health check using the application's `/health` endpoint.
- Used Docker Compose to simplify local build and execution.
- Added `.dockerignore` to exclude local development artifacts and tests from the build context.

**Validation:**
- Docker image built and container started successfully.
- Container reported healthy status.
- `/health` returned status `ok`, version `1.4.2`.
- POST `/api/links` returned `201 Created`; GET returned the created bookmark.
- Verified database persistence by running `docker compose down` followed by `docker compose up -d`; the previously created bookmark remained available.
## How I used AI tools

Which tools, what you asked them for, and what they got wrong or you rejected.

## What I'd do next with more time

## Time spent
