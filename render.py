"""Build a self-contained HTML report with searchable headings and folder comparisons."""

from html import escape
import json
from bs4 import BeautifulSoup
import markdown

from common import OUT, license_text, read

ASSETS = OUT / "report"
"""HTML fragments and client-side behavior embedded in the offline edition."""

CHAPTERS = (
    "Article",
    "Overlap",
    "Identifiers",
    "Credit",
    "Development",
    "Proof",
    "Externalization",
)
"""Navigation labels corresponding to the seven second-level headings in REPORT.md."""


def folder_data() -> list[list]:
    """Insert AbcAndZeta after its parent and order the numeric columns for the bar chart."""
    rows = list(read(OUT / "folders.tsv"))
    subset = next(r for r in read(OUT / "scope-joint.tsv") if r["scope"] == "AbcAndZeta")
    subset["scope"] = "↳ AbcAndZeta"
    parent = next(i for i, r in enumerate(rows) if r["scope"] == "GaussianModel")
    rows.insert(parent + 1, subset)
    columns = ("GLN_covered", "GRH", "Dec6", "AAC", "all_four")
    return [[r["scope"], int(r["nonblank"]), *(float(r[k]) for k in columns)] for r in rows]


def heading_data() -> list[list[str]]:
    """Project the five spellings, GLN location, block ID and contrast into search rows."""
    columns = ("A", "B", "C", "D", "GLN", "GLN_module", "GLN_line", "block", "contrast")
    return [[r[k] for k in columns] for r in read(OUT / "fixed-blocks.tsv")]


def article() -> BeautifulSoup:
    """Render Markdown, assign chapter anchors and place both interactive sections."""
    html = markdown.markdown((OUT / "REPORT.md").read_text("utf8"), extensions=["tables"])
    doc = BeautifulSoup(html, "html.parser")
    for i, heading in enumerate(doc.find_all("h2"), 1):
        heading["id"] = f"s{i}"
    for table in doc.select("table"):
        table.wrap(doc.new_tag("div", attrs={"class": "scroll", "tabindex": "0"}))
    doc.h1.insert_before(
        BeautifulSoup(
            '<div class="tag">LEAN &nbsp; / &nbsp; SOURCE STUDY &nbsp; &nbsp; 04</div>',
            "html.parser",
        )
    )
    byline = doc.h1.find_next("p")
    byline["class"] = "by"
    byline.find_next("p")["class"] = "lead"
    for anchor, name in (("s3", "folders.html"), ("s4", "names.html")):
        fragment = (ASSETS / name).read_text("utf8").strip()
        doc.find(id=anchor).insert_before(BeautifulSoup(fragment, "html.parser"))
    links = "".join(f'<a href="#s{i}">{name}</a>' for i, name in enumerate(CHAPTERS, 1))
    byline.insert_after(BeautifulSoup(f'<nav aria-label="Chapters">{links}</nav>', "html.parser"))
    return doc


def main() -> None:
    """Embed the tables as inert JSON and inline the report script so file URLs work offline."""
    data = json.dumps({"folders": folder_data(), "blocks": heading_data()}, ensure_ascii=False)
    data = data.replace("<", "\\u003c")
    header = (ASSETS / "header.html").read_text("utf8").rstrip()
    script = (ASSETS / "report.js").read_text("utf8")
    page = (
        f'{header}{article()}<details id="licenses" class="sm">'
        "<summary>Replay software license and source credits</summary>"
        f'<pre style="white-space:pre-wrap;overflow-wrap:anywhere">{escape(license_text())}</pre>'
        f'</details></main><script type="application/json" id="evidence">{data}</script>'
        f"<script>\n{script}</script></body></html>"
    )
    (OUT / "index.html").write_text(page, encoding="utf8", newline="\n")


if __name__ == "__main__":
    main()
