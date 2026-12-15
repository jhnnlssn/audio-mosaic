import io
import numpy as np
import soundfile as sf

from audio_analyzer import extract_features, load_audio


class SnippetLibrary:

    def __init__(self):
        self.features = []
        self.snippets = []
        self.audio_segments = []

    def add_audio_bytes(self, audio_bytes, source_name="unknown"):
        audio, sr = sf.read(io.BytesIO(audio_bytes))

        if audio.ndim > 1:
            audio = audio.mean(axis=1)

        # Save temporary WAV for the existing audio loader
        buffer = io.BytesIO()
        sf.write(buffer, audio, sr, format="WAV")
        buffer.seek(0)

        import tempfile
        with tempfile.NamedTemporaryFile(suffix=".wav") as temp:
            temp.write(buffer.read())
            temp.flush()

            normalized_audio = load_audio(temp.name)

        features = extract_features(normalized_audio)

        for i, feature in enumerate(features):
            self.features.append(feature)
            self.snippets.append(source_name)

        self.audio_segments.append(normalized_audio)

    def find_matches(self, query_features, limit=1):
        if not self.features:
            return []

        library = np.array(self.features)
        results = []

        for query in query_features:
            similarities = library @ query
            best_indices = np.argsort(similarities)[-limit:][::-1]

            results.append([
                {
                    "source": self.snippets[i],
                    "similarity": float(similarities[i]),
                    "index": int(i)
                }
                for i in best_indices
            ])

        return results
