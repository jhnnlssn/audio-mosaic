import io
import numpy as np
import soundfile as sf

from audio_analyzer import extract_features, SAMPLE_RATE


def reconstruct_mosaic(library, input_audio_bytes):
    # Load input recording
    audio, sr = sf.read(io.BytesIO(input_audio_bytes))

    if audio.ndim > 1:
        audio = audio.mean(axis=1)

    if sr != SAMPLE_RATE:
        from scipy.signal import resample_poly
        from math import gcd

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

    # Match each input frame against source frames
    similarities = query_features @ library_features.T
    best_indices = np.argmax(similarities, axis=1)

    reconstructed = []

    for index in best_indices:
        segment_index = int(index) // len(
            extract_features(library.audio_segments[0])
        )

        segment = library.audio_segments[0]

        start = segment_index * int(0.2 * SAMPLE_RATE)
        end = start + int(0.2 * SAMPLE_RATE)

        snippet = segment[start:end]

        if len(snippet) < int(0.2 * SAMPLE_RATE):
            snippet = np.pad(
                snippet,
                (0, int(0.2 * SAMPLE_RATE) - len(snippet))
            )

        reconstructed.append(snippet)

    output = np.concatenate(reconstructed)

    buffer = io.BytesIO()
    sf.write(buffer, output, SAMPLE_RATE, format="WAV")

    return buffer.getvalue()
