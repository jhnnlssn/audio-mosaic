python

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware

from discovery.internet_archive import search_videos

app = FastAPI(title="Audio Mosaic API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict before production
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {
        "application": "Audio Mosaic",
        "status": "running",
    }


@app.get("/api/discover")
def discover(
    query: str = Query(min_length=2),
    rows: int = Query(default=20, ge=1, le=50),
):
    try:
        videos = search_videos(query, rows)
        return {
            "query": query,
            "count": len(videos),
            "results": videos,
        }
    except Exception as error:
        return {"error": str(error)}
