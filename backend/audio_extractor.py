
import os
import re
import subprocess
import tempfile
import requests

import imageio_ffmpeg

from discovery.internet_archive import METADATA_URL

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

MAX_DOWNLOAD = 100 * 1024 * 1024
MAX_DURATION = 20


def extract_audio(identifier: str):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", identifier):
        raise ValueError("Invalid archive identifier")

    metadata_response = requests.get(
        f"{METADATA_URL}/{identifier}",
        timeout=30
    )
    metadata_response.raise_for_status()

    files = metadata_response.json().get("files", [])

    candidates = [
        f for f in files
        if f.get("name", "").lower().endswith(".mp4")
        and f.get("size", "").isdigit()
        and int(f["size"]) <= MAX_DOWNLOAD
    ]

    if not candidates:
        raise ValueError("No suitable small MP4 found")

    # Prefer the smallest available video.
    video = min(candidates, key=lambda f: int(f["size"]))

    video_url = (
        f"https://archive.org/download/{identifier}/"
        + requests.utils.quote(video["name"], safe="")
    )

    with tempfile.TemporaryDirectory() as temp_dir:
        input_path = os.path.join(temp_dir, "source.mp4")
        output_path = os.path.join(temp_dir, "sample.mp3")

        with requests.get(
            video_url,
            stream=True,
            timeout=(15, 60)
        ) as response:
            response.raise_for_status()

            downloaded = 0

            with open(input_path, "wb") as output:
                for chunk in response.iter_content(1024 * 1024):
                    if not chunk:
                        continue

                    downloaded += len(chunk)

                    if downloaded > MAX_DOWNLOAD:
                        raise ValueError("Video exceeds download limit")

                    output.write(chunk)

        command = [
            FFMPEG,
            "-y",
            "-i", input_path,
            "-vn",
            "-t", str(MAX_DURATION),
            "-ac", "2",
            "-ar", "44100",
            "-b:a", "128k",
            "-f", "mp3",
            output_path
        ]

        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=90
        )

        if result.returncode != 0:
            raise ValueError(
                "Could not extract audio. "
                "The video may have no audio stream."
            )

        with open(output_path, "rb") as audio_file:
            return audio_file.read()
