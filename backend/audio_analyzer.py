import numpy as np
import soundfile as sf
from scipy.signal import stft, resample_poly


SAMPLE_RATE = 22050
SNIPPET_DURATION = 0.2


def load_audio(path):
    audio, sr = sf.read(path)

    if audio.ndim > 1:
        audio = audio.mean(axis=1)

    if sr != SAMPLE_RATE:
        from math import gcd
        divisor = gcd(sr, SAMPLE_RATE)
        audio = resample_poly(
            audio,
            SAMPLE_RATE // divisor,
            sr // divisor
        )

    return audio.astype(np.float32)


def analyse_audio(audio):
    frequencies, times, spectrum = stft(
        audio,
        fs=SAMPLE_RATE,
        nperseg=2048,
        noverlap=1536
    )

    magnitude = np.abs(spectrum)

    return {
        "frequencies": frequencies,
        "times": times,
        "spectrum": magnitude
    }


def extract_features(audio):
    analysis = analyse_audio(audio)
    spectrum = analysis["spectrum"]

    features = []

    for start in range(0, len(analysis["times"]), 4):
        frame = spectrum[:, start:start + 4]

        if frame.size == 0:
            continue

        feature = np.mean(frame, axis=1)
        feature = feature / (np.linalg.norm(feature) + 1e-8)

        features.append(feature)

    return np.array(features)
