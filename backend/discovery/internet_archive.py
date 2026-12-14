import requests

SEARCH_URL = "https://archive.org/advancedsearch.php"


def search_videos(query: str, rows: int = 20):
    params = {
        "q": f"({query}) AND mediatype:movies",
        "fl[]": [
            "identifier",
            "title",
            "creator",
            "date",
            "description",
        ],
        "rows": min(rows, 50),
        "page": 1,
        "output": "json",
    }

    response = requests.get(
        SEARCH_URL,
        params=params,
        timeout=30,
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
        }
        for item in results
    ]
