import requests

from fastapi import FastAPI, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from discovery.internet_archive import (
    search_videos,
    inspect_item
)

app = FastAPI(title="Audio Mosaic API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {
        "application": "Audio Mosaic",
        "status": "running"
    }


@app.get("/api/discover")
def discover(
    query: str = Query(min_length=2),
    rows: int = Query(default=20, ge=1, le=50)
):
    try:
        videos = search_videos(query, rows)
        return {
            "query": query,
            "count": len(videos),
            "results": videos
        }
    except Exception:
        raise HTTPException(
            status_code=502,
            detail="Video archive search failed"
        )


@app.get("/api/inspect/{identifier}")
def inspect(identifier: str):
    try:
        return inspect_item(identifier)
    except requests.RequestException:
        raise HTTPException(
            status_code=502,
            detail="Could not retrieve archive metadata"
        )
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Could not inspect archive item"
        )
