# Write the name and email into the demo page before it is published
# Start: python -m city_reports.fill_impressum
# They come from a GitHub secret, so they are on the page but not in the code
import html
import os
from pathlib import Path

PAGE = Path("demo/legal.html")
PLACEHOLDER = "[IMPRESSUM]"


def fill_impressum(page: str, contact: str) -> str:
    lines = [html.escape(line.strip()) for line in contact.splitlines() if line.strip()]
    # Name and email. More lines, such as a postal address, are possible
    if len(lines) < 2 or "@" not in lines[-1]:
        raise SystemExit("The secret IMPRESSUM needs at least two lines: name first, email last")
    if PLACEHOLDER not in page:
        raise SystemExit(f"{PLACEHOLDER} is missing in {PAGE}")
    return page.replace(PLACEHOLDER, "<br>".join(lines))


if __name__ == "__main__":
    PAGE.write_text(fill_impressum(PAGE.read_text(encoding="utf-8"), os.environ.get("IMPRESSUM", "")), encoding="utf-8")
