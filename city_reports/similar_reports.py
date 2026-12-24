# Find earlier reports that are similar to a new one
# The language model can use them as examples for the city's categories
from sklearn.feature_extraction.text import TfidfVectorizer

from city_reports.tfidf import TEXT_PARTS

SIMILAR_COUNT = 5
MAX_LETTERS = 200  # a long report would make the question much longer


class SimilarReports:
    # Use only training reports here. Tuning or test reports would give away the answer
    def __init__(self, reports: list[dict]):
        self.reports = reports
        self.vectorizer = TfidfVectorizer(sublinear_tf=True, **TEXT_PARTS["letters"])
        self.vectors = self.vectorizer.fit_transform([report["text"] for report in reports])

    def find(self, text: str) -> list[dict]:
        # The vectors have length 1, so this product is the cosine similarity
        similarity = (self.vectors @ self.vectorizer.transform([text]).T).toarray().ravel()
        best = similarity.argsort()[::-1][:SIMILAR_COUNT]
        return [self.reports[i] for i in best]

    # How similar is the most similar training report? 1 means the same text
    def highest_similarity(self, texts: list[str]) -> list[float]:
        vectors = self.vectorizer.transform(texts)
        # Small steps, because the full table would need a lot of memory
        return [
            float(value)
            for start in range(0, len(texts), 200)
            for value in (vectors[start : start + 200] @ self.vectors.T).toarray().max(axis=1)
        ]


# Put the similar reports before the new one
def add_similar_reports(text: str, similar: list[dict]) -> str:
    lines = [f"- {' '.join(report['text'].split())[:MAX_LETTERS]} => {report['category']}" for report in similar]
    return "Frühere Meldungen:\n" + "\n".join(lines) + f"\n\nMeldung: {text}"
