# Compare predicted categories with the categories of the city
from sklearn.metrics import accuracy_score, precision_recall_fscore_support

from city_reports.categories import MERGED_CATEGORIES


def score_categories(correct: list[str], predicted: list[str]) -> dict:
    categories = list(MERGED_CATEGORIES)
    # zero_division=0: a category that is never predicted gets 0 points, not an error
    precision, recall, f1, count = precision_recall_fscore_support(
        correct, predicted, labels=categories, average=None, zero_division=0
    )
    return {
        "reports": len(correct),
        "accuracy": round(float(accuracy_score(correct, predicted)), 3),
        # Macro F1 is the simple average, so rare and common categories count the same
        "macro_f1": round(float(f1.mean()), 3),
        "categories": {
            category: {
                "reports": int(count[i]),
                "precision": round(float(precision[i]), 3),
                "recall": round(float(recall[i]), 3),
                "f1": round(float(f1[i]), 3),
            }
            for i, category in enumerate(categories)
        },
    }
