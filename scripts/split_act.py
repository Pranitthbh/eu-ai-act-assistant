"""Split the saved EUR-Lex page into one record per article and annex.

Run: python scripts/split_act.py
Reads data/act.html, writes data/act.json.
"""
import json
import re
from pathlib import Path

from bs4 import BeautifulSoup

DATA = Path(__file__).resolve().parent.parent / "data"
CELEX = "02024R1689-20260727"
SOURCE_URL = "https://eur-lex.europa.eu/eli/reg/2024/1689/2026-07-27/eng"
AMENDING_ACT = "32026R1744"


def clean(text):
    return re.sub(r"\s+", " ", text).strip()


def body_text(node):
    """Text of one article or annex, one paragraph or list point per line."""
    for tag in node.select(".modref, .title-article-norm, .eli-title, .title-annex-1, .title-annex-2"):
        tag.decompose()
    for tag in node.find_all(["p", "div", "tr"]):
        if "inline-element" not in tag.get("class", []):
            tag.insert_before("\x00")
            tag.insert_after("\x00")
    lines = [clean(line) for line in node.get_text().split("\x00")]
    joined = []
    for line in filter(None, lines):
        # "(a)", "1." or a dash sits in its own column: put it back with its text.
        if joined and re.fullmatch(r"\(?\w{1,5}[.)]|[—–-]", joined[-1]):
            joined[-1] += " " + line
        else:
            joined.append(line)
    return "\n".join(joined)


def split(html):
    soup = BeautifulSoup(html, "lxml")
    # The markers in the page say which act wrote the text that follows them.
    origin, changed = "", set()
    for tag in soup.find_all(True):
        if tag.name == "a" and tag.find_parent(class_="modref") and tag.get("title"):
            origin = tag["title"]
            unit = tag.find_parent(id=re.compile(r"^(art_\w+|anx_\w+)$"))
            if unit and AMENDING_ACT in origin:
                changed.add(unit["id"])
        elif re.fullmatch(r"art_\w+|anx_\w+", tag.get("id", "")) and AMENDING_ACT in origin:
            changed.add(tag["id"])

    records = []
    for node in soup.find_all("div", id=re.compile(r"^(art_\w+|anx_\w+)$")):
        is_article = node["id"].startswith("art_")
        if is_article:
            label, title = node.select_one(".title-article-norm"), node.select_one(".stitle-article-norm")
        else:
            # Annex X has its title in a second "title-annex-1" line. Annex XIV has no title line.
            label, *extra = node.select(".title-annex-1")
            title = node.select_one(".title-annex-2") or (extra[0] if extra else None)
        records.append({
            "id": node["id"],
            "label": clean(label.get_text()).replace("ANNEX", "Annex"),
            "title": clean(title.get_text()).rstrip("'") if title else "",
            "changed_2026": node["id"] in changed,
            "text": body_text(node),
        })
    return records


if __name__ == "__main__":
    records = split((DATA / "act.html").read_text(encoding="utf-8"))
    act = {"celex": CELEX, "version_date": "2026-07-27", "source_url": SOURCE_URL, "records": records}
    (DATA / "act.json").write_text(json.dumps(act, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(records)} records saved")
