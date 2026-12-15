
import requests

SEARCH_URL = "https://archive.org/advancedsearch.php"
METADATA_URL = "https://archive.org/metadata"

VIDEO_EXTENSIONS = (
    ".mp4", ".m4v", ".mkv", ".webm",
    ".mov", ".avi", ".ogv", ".mpeg", ".mpg"
)

AUDIO_EXTENSIONS = (
    ".mp3", ".wav", ".flac", ".ogg",
    ".m4a", ".aac", ".opus"
)


def search_videos(query: str, rows: int = 20):
    params = {
        "q": f"({query}) AND mediatype:movies",
        "fl[]": [
            "identifier", "title", "creator",
            "date", "description"
        ],
        "rows": min(rows, 50),
        "page": 1,
        "output": "json",
    }

    response = requests.get(
        SEARCH_URL, params=params, timeout=30
    )
    response.raise_for_status()

    results = response.json()["response"]["docs"]

    return [
        {
            "identifier": item.get("identifier"),
            "title": item.get("title"),
            "creator": item.get("creator"),
            "date": item.get("date"),
            "description": item.get("description"),
            "archive_url": (
                f"https://archive.org/details/"
                f"{item.get('identifier')}"
            ),
            "thumbnail": (
                f"https://archive.org/services/img/"
                f"{item.get('identifier')}"
            ),
        }
        for item in results
    ]


def inspect_item(identifier: str):
    response = requests.get(
        f"{METADATA_URL}/{identifier}",
        timeout=30
    )
    response.raise_for_status()

    data = response.json()
    metadata = data.get("metadata", {})
    files = data.get("files", [])

    video_files = []
    audio_files = []

    for file in files:
        name = file.get("name", "").lower()

        if name.endswith(VIDEO_EXTENSIONS):
            video_files.append({
                "name": file.get("name"),
                "format": file.get("format"),
                "size": file.get("size"),
                "url": (
                    f"https://archive.org/download/"
                    f"{identifier}/{file.get('name')}"
                )
            })

        elif name.endswith(AUDIO_EXTENSIONS):
            audio_files.append({
                "name": file.get("name"),
                "format": file.get("format"),
                "size": file.get("size"),
            })

    return {
        "identifier": identifier,
        "title": metadata.get("title"),
        "license": metadata.get("licenseurl"),
        "rights": metadata.get("rights"),
        "archive_url": f"https://archive.org/details/{identifier}",
        "thumbnail": f"https://archive.org/services/img/{identifier}",
        "video_files": video_files,
        "audio_files": audio_files,
        "audio_status": "unverified",
        "note": (
            "Audio inside video files must be checked "
            "separately before confirming its presence."
        )
    }
