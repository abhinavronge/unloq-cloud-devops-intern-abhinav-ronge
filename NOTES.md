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

## How I used AI tools

Which tools, what you asked them for, and what they got wrong or you rejected.

## What I'd do next with more time

## Time spent
