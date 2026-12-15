import requests

from fastapi import UploadFile, File
from mosaic_engine import reconstruct_mosaic
from snippet_library import SnippetLibrary
from pathlib import Path
from fastapi import FastAPI, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response, FileResponse

from discovery.internet_archive import (
    search_videos,
    inspect_item
)

from audio_extractor import extract_audio
from audio_analyzer import load_audio, extract_features
from snippet_library import SnippetLibrary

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
        raise HTTPException(status_code=422, detail=str(error))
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

@app.post("/api/test-analyze/{identifier}")
def test_analyze(identifier: str):
    try:
        audio = extract_audio(identifier)

        library = SnippetLibrary()
        library.add_audio_bytes(
            audio,
            source_name=identifier
        )

        return {
            "status": "success",
            "source": identifier,
            "features_analysed": len(library.features),
            "audio_duration": sum(
                len(segment) / 22050
                for segment in library.audio_segments
            )
        }

    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error))

    except Exception as error:
        raise HTTPException(status_code=500, detail=str(error))

@app.post("/api/mosaic/{identifier}")
async def create_mosaic(
    identifier: str,
    file: UploadFile = File(...)
):
    try:
        source_audio = extract_audio(identifier)

        library = SnippetLibrary()
        library.add_audio_bytes(
            source_audio,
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

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )
