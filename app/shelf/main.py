"""Shelf: a small bookmarks API."""

from typing import Dict, List

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from . import __version__, config, db

app = FastAPI(title="Shelf", version=__version__)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


class LinkIn(BaseModel):
    url: str = Field(..., min_length=1, max_length=2048)
    title: str = Field("", max_length=200)


class Link(LinkIn):
    id: int
    created_at: str


@app.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok", "version": __version__}


@app.get("/api/links", response_model=List[Link])
def list_links() -> List[Dict]:
    return db.list_links()


@app.post("/api/links", response_model=Link, status_code=201)
def add_link(link: LinkIn) -> Dict:
    if not link.url.startswith(("http://", "https://")):
        raise HTTPException(status_code=422, detail="url must start with http:// or https://")
    return db.add_link(link.url, link.title.strip() or link.url)
