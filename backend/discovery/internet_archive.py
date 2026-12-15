
import re
import requests

SEARCH_URL = "https://archive.org/advancedsearch.php"
METADATA_URL = "https://archive.org/metadata"

VIDEO_EXTENSIONS = (
    ".mp4", ".m4v", ".mkv", ".webm",
    ".mov", ".avi", ".ogv", ".mpeg", ".mpg"
)

MAX_VIDEO_SIZE = 100 * 1024 * 1024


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
        if item.get("identifier")
    ]


def inspect_item(identifier: str):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", identifier):
        raise ValueError("Invalid archive identifier")

    response = requests.get(
        f"{METADATA_URL}/{identifier}",
        timeout=30
    )
    response.raise_for_status()

    data = response.json()
    metadata = data.get("metadata", {})

    candidates = []

    for file in data.get("files", []):
        name = file.get("name", "")
        size = file.get("size")

        if (
            name.lower().endswith(VIDEO_EXTENSIONS)
            and str(size).isdigit()
            and 0 < int(size) <= MAX_VIDEO_SIZE
        ):
            candidates.append({
                "name": name,
                "size": int(size),
                "format": file.get("format"),
            })

    candidates.sort(key=lambda f: f["size"])

    return {
        "identifier": identifier,
        "title": metadata.get("title"),
        "license": metadata.get("licenseurl"),
        "video_files": candidates,
        "suitable": bool(candidates),
    }


def find_suitable_videos(query: str, limit: int = 10):
    results = search_videos(query, rows=50)

    suitable = []
    skipped = []

    for item in results:
        try:
            inspected = inspect_item(item["identifier"])

            if inspected["suitable"]:
                suitable.append({
                    **item,
                    "video_file": inspected["video_files"][0]
                })
            else:
                skipped.append({
                    "identifier": item["identifier"],
                    "reason": "No suitable small video"
                })

        except requests.RequestException:
            skipped.append({
                "identifier": item["identifier"],
                "reason": "Metadata unavailable"
            })

        if len(suitable) >= limit:
            break

    return {
        "query": query,
        "found": len(suitable),
        "skipped": len(skipped),
        "videos": suitable,
        "skipped_items": skipped,
    }
