import joblib

from city_reports.train_category_model import train_and_save


def test_saved_model_can_be_used(tmp_path):
    reports = [
        {"text": "Die Laterne ist dunkel", "category": "Straßenbeleuchtung"},
        {"text": "Die Laterne ist aus", "category": "Straßenbeleuchtung"},
        {"text": "Müll liegt auf dem Weg", "category": "Wilder Müll"},
        {"text": "Müll liegt im Park", "category": "Wilder Müll"},
    ]
    path = tmp_path / "models" / "category.joblib"
    train_and_save(reports, {"text_parts": "letters", "alpha": 0.1, "class_weight": "balanced"}, path)
    assert list(joblib.load(path).predict(["Laterne dunkel"])) == ["Straßenbeleuchtung"]
