import numpy as np
from audio_analyzer import extract_features, load_audio


class SnippetLibrary:

    def __init__(self):
        self.features = []
        self.snippets = []

    def add_audio(self, path, source_name="unknown"):
        audio = load_audio(path)
        features = extract_features(audio)

        for feature in features:
            self.features.append(feature)
            self.snippets.append(source_name)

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
