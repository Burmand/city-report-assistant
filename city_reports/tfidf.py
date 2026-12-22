# Find the best TF-IDF settings on the tuning period. The test period is not opened here
# Start: python -m city_reports.tfidf
from itertools import product
from pathlib import Path

import numpy as np
from joblib import Parallel, delayed
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline, make_pipeline

from city_reports.files import read_lines, write_json
from city_reports.scoring import score_categories
from city_reports.settings import DATASET_DIR

RESULT_FILE = Path("results/tfidf_tuning.json")

# "words" uses single words and pairs of words
# "letters" uses pieces of 2 to 5 letters, which helps with typing errors and long German words
TEXT_PARTS = {
    "words": {"analyzer": "word", "ngram_range": (1, 2)},
    "letters": {"analyzer": "char_wb", "ngram_range": (2, 5)},
}
# A smaller alpha lets the model follow the training data more closely
ALPHA_VALUES = [1, 0.1, 0.01]
# "balanced" gives reports of rare categories more weight
CLASS_WEIGHTS = [None, "balanced"]


def build_model(text_parts: str, alpha: float, class_weight: str | None) -> Pipeline:
    return make_pipeline(
        # min_df=2 ignores parts that occur in only one report
        TfidfVectorizer(sublinear_tf=True, min_df=2, dtype=np.float32, **TEXT_PARTS[text_parts]),
        # newton-cg was much faster than the default solver on this data
        LogisticRegression(alpha=alpha, class_weight=class_weight, solver="newton-cg", max_iter=1000),
    )


def try_settings(settings: dict, train: list[dict], tune: list[dict]) -> dict:
    model = build_model(**settings)
    model.fit([report["text"] for report in train], [report["category"] for report in train])
    predicted = model.predict([report["text"] for report in tune])
    scores = score_categories([report["category"] for report in tune], list(predicted))
    return {**settings, "macro_f1": scores["macro_f1"], "accuracy": scores["accuracy"]}


def main() -> None:
    train = read_lines(DATASET_DIR / "train.jsonl")
    tune = read_lines(DATASET_DIR / "tune.jsonl")
    all_settings = [
        {"text_parts": text_parts, "alpha": alpha, "class_weight": class_weight}
        for text_parts, alpha, class_weight in product(TEXT_PARTS, ALPHA_VALUES, CLASS_WEIGHTS)
    ]
    results = Parallel(n_jobs=2)(
        delayed(try_settings)(settings, train, tune) for settings in all_settings
    )
    # The best macro F1 wins. If it is equal, the higher accuracy decides
    results.sort(key=lambda result: (result["macro_f1"], result["accuracy"]), reverse=True)
    for result in results:
        print(result)
    write_json(RESULT_FILE, results)


if __name__ == "__main__":
    main()
