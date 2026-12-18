"""Settings for Shelf, read from the environment."""

import os

HOST = os.environ.get("SHELF_HOST", "127.0.0.1")
PORT = int(os.environ.get("SHELF_PORT", "8080"))

# Where the SQLite database lives. Relative paths are resolved from the
# directory Shelf is started in.
DATA_DIR = os.environ.get("SHELF_DATA_DIR", "data")

# Origins allowed to call the API from a browser (comma-separated).
CORS_ORIGINS = [
    origin.strip()
    for origin in os.environ.get(
        "SHELF_CORS_ORIGINS", "http://localhost:5500,http://127.0.0.1:5500"
    ).split(",")
    if origin.strip()
]
