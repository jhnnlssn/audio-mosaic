
import requests

from pathlib import Path
from typing import List

from fastapi import (
    FastAPI,
    Query,
    HTTPException,
    UploadFile,
    File
)

from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response, FileResponse

from discovery.internet_archive import (
    search_videos,
    inspect_item,
    find_suitable_videos
)

from audio_extractor import extract_audio
from snippet_library import SnippetLibrary
from mosaic_engine import reconstruct_mosaic


app = FastAPI(title="Audio Mosaic API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return FileResponse(
        Path(__file__).parent / "static" / "index.html"
    )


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


@app.get("/api/extract/{identifier}")
def extract(identifier: str):
    try:
        audio = extract_audio(identifier)

        return Response(
            content=audio,
            media_type="audio/mpeg",
            headers={
                "Content-Disposition":
                    f'attachment; filename="{identifier}.mp3"'
            }
        )

    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error)
        )

    except requests.RequestException:
        raise HTTPException(
            status_code=502,
            detail="Could not retrieve source video"
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Audio extraction failed"
        )


@app.get("/api/library/discover")
def discover_library(
    query: str = Query(min_length=2),
    limit: int = Query(default=10, ge=1, le=20)
):
    try:
        return find_suitable_videos(query, limit)

    except requests.RequestException:
        raise HTTPException(
            status_code=502,
            detail="Archive search failed"
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Library discovery failed"
        )


@app.post("/api/mosaic")
async def create_mosaic(
    identifiers: List[str] = Query(...),
    file: UploadFile = File(...)
):
    try:
        library = SnippetLibrary()

        for identifier in identifiers:
            audio = extract_audio(identifier)

            library.add_audio_bytes(
                audio,
                source_name=identifier
            )

        input_audio = await file.read()

        mosaic = reconstruct_mosaic(
            library,
            input_audio
        )

        return Response(
            content=mosaic,
            media_type="audio/wav",
            headers={
                "Content-Disposition":
                    'attachment; filename="audio-mosaic.wav"'
            }
        )

    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error)
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Mosaic generation failed"
        )
