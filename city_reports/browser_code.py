# Ask the JavaScript code of the online demo. The app and all measurements use it, so they always give the same answers
import json
import subprocess
from pathlib import Path

NODE_SCRIPT = Path(__file__).with_name("classify_in_node.mjs")
DEMO = Path(__file__).resolve().parent.parent / "demo"
MODEL_FILE = DEMO / "model.json"
DANGER_FILE = DEMO / "danger_model.json"
# The 18th answer of the topic model, for messages about noise, parked cars, lost cats and so on
NO_TOPIC = "Kein passendes Thema"


def classify_in_node(texts: list[str], model_file: Path = MODEL_FILE) -> list[dict]:
    answer = subprocess.run(
        ["node", str(NODE_SCRIPT), str(model_file), str(DANGER_FILE)],
        input=json.dumps(texts), capture_output=True, encoding="utf-8", check=True, timeout=100,
    )
    return json.loads(answer.stdout)
