import io
import numpy as np
import soundfile as sf

from scipy.signal import resample_poly
from math import gcd

from audio_analyzer import extract_features, SAMPLE_RATE


FRAME_STEP = 4 * 512


def reconstruct_mosaic(library, input_audio_bytes):

    audio, sr = sf.read(io.BytesIO(input_audio_bytes))

    if audio.ndim > 1:
        audio = audio.mean(axis=1)

    if sr != SAMPLE_RATE:
        divisor = gcd(sr, SAMPLE_RATE)
        audio = resample_poly(
            audio,
            SAMPLE_RATE // divisor,
            sr // divisor
        )

    query_features = extract_features(audio)

    if not library.features:
        raise ValueError("Snippet library is empty")

    library_features = np.asarray(library.features)

    similarities = query_features @ library_features.T
    best_indices = np.argmax(similarities, axis=1)

    reconstructed = []

    for index in best_indices:

        location = library.locations[int(index)]

        source = library.audio_segments[
            location["segment_id"]
        ]

        start = location["start"]
        end = start + FRAME_STEP

        snippet = source[start:end]

        if len(snippet) < FRAME_STEP:
            snippet = np.pad(
                snippet,
                (0, FRAME_STEP - len(snippet))
            )

        reconstructed.append(snippet)

    output = np.concatenate(reconstructed)

    buffer = io.BytesIO()

    sf.write(
        buffer,
        output,
        SAMPLE_RATE,
        format="WAV"
    )

    return buffer.getvalue()
