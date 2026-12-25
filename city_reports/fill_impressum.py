# Write the address into the demo page before it is published
# Start: python -m city_reports.fill_impressum
# The address comes from a GitHub secret, so it is on the page but never in the Git history
import html
import os
from pathlib import Path

PAGE = Path("demo/legal.html")
PLACEHOLDER = "[IMPRESSUM]"


def fill_impressum(page: str, address: str) -> str:
    lines = [html.escape(line.strip()) for line in address.splitlines() if line.strip()]
    # Name, street, city and email
    if len(lines) < 4:
        raise SystemExit("The secret IMPRESSUM needs four lines: name, street, city, email")
    if PLACEHOLDER not in page:
        raise SystemExit(f"{PLACEHOLDER} is missing in {PAGE}")
    return page.replace(PLACEHOLDER, "<br>".join(lines))


if __name__ == "__main__":
    PAGE.write_text(fill_impressum(PAGE.read_text(encoding="utf-8"), os.environ.get("IMPRESSUM", "")), encoding="utf-8")
