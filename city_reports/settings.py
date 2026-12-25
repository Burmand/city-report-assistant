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
LABEL_DIR = DATA_DIR / "labels"
CATEGORY_MODEL_FILE = DATA_DIR / "models" / "category.joblib"

# Name, first day, last day, and which days to download (11 means every 11th day)
# Tuning and test cover fewer months, so they use more days per month
# 11, 5 and 8 are not multiples of 7, so every weekday is included
PERIODS = [
    ("train", date(2024, 1, 1), date(2025, 12, 31), 11),
    ("tune", date(2026, 1, 1), date(2026, 3, 31), 5),
    ("test", date(2026, 4, 1), date(2026, 9, 30), 8),
]

# The prompt for the test set. It had the best macro F1 on the tuning reports (0.539)
FINAL_PROMPT = "examples"
