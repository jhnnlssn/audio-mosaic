import io
import numpy as np
import soundfile as sf

from audio_analyzer import extract_features, load_audio, SAMPLE_RATE


class SnippetLibrary:

    def __init__(self):
        self.features = []
        self.snippets = []
        self.audio_segments = []
        self.locations = []

    def add_audio_bytes(self, audio_bytes, source_name="unknown"):
        audio, sr = sf.read(io.BytesIO(audio_bytes))

        if audio.ndim > 1:
            audio = audio.mean(axis=1)

        buffer = io.BytesIO()
        sf.write(buffer, audio, sr, format="WAV")
        buffer.seek(0)

        import tempfile

        with tempfile.NamedTemporaryFile(suffix=".wav") as temp:
            temp.write(buffer.read())
            temp.flush()
            audio = load_audio(temp.name)

        features = extract_features(audio)

        segment_id = len(self.audio_segments)
        self.audio_segments.append(audio)

        frame_step = 4 * 512

        for i, feature in enumerate(features):
            self.features.append(feature)
            self.snippets.append(source_name)
            self.locations.append({
                "segment_id": segment_id,
                "start": i * frame_step
            })
