# Paths and dates that all data scripts share
import os
from datetime import date
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# The data stays outside the repository because the texts can contain personal data
DATA_DIR = Path(os.environ.get("KOELN_DATA_DIR", Path.home() / "koeln-sags-uns"))
RAW_DIR = DATA_DIR / "raw"
POSITION_DIR = DATA_DIR / "positions"
# The borders of the districts and the river for the map of the demo
BORDER_DIR = POSITION_DIR.with_name("borders")
DATASET_DIR = DATA_DIR / "dataset"
MORE_RAW_DIR = DATA_DIR / "raw_more"
LAST_RAW_DIR = DATA_DIR / "raw_last"
LABEL_DIR = DATA_DIR / "labels"
CATEGORY_MODEL_FILE = DATA_DIR / "models" / "category.joblib"
# The better model for the app and the online demo, before it becomes the small file demo/model.json
DEMO_MODEL_FILE = DATA_DIR / "models" / "demo.joblib"
# Training reports with danger labels from a language model. In LABEL_DIR, only the labels of the 204 test reports are written by hand
DANGER_LABEL_FILE = DATA_DIR / "danger_reports.jsonl"

# Name, first day, last day, and which days to download (11 means every 11th day)
# Tuning and test cover fewer months, so they use more days per month
# 11, 5 and 8 are not multiples of 7, so every weekday is included
PERIODS = [
    ("train", date(2024, 1, 1), date(2025, 12, 31), 11),
    ("tune", date(2026, 1, 1), date(2026, 3, 31), 5),
    ("test", date(2026, 4, 1), date(2026, 9, 30), 8),
]
# The demo came later. Its model learns from all days, and its final test uses new months that nothing else has used
# Each period has its own folder and file, so the three periods above never change
MORE_PERIODS = [
    ("train_more", date(2024, 1, 1), date(2025, 12, 31), 1),
    ("tune_more", date(2026, 1, 1), date(2026, 3, 31), 1),
    ("new_test", date(2026, 10, 1), date(2026, 12, 20), 3),
]
# The last test for the second version of the demo: all days since April 2026 that nothing has used before
LAST_PERIODS = [("last_test", date(2026, 4, 1), date(2026, 12, 20), 1)]
# The finished topic model also learns from the tuning reports
LEARNING_SETS = ["train", "train_more", "tune", "tune_more"]

# The prompt for the test set. It had the best macro F1 on the tuning reports (0.539)
FINAL_PROMPT = "examples"
