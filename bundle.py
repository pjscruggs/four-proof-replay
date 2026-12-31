"""Build and validate an offline evidence ZIP from a reviewed list of local files."""

from hashlib import sha256
from pathlib import Path
from urllib.parse import unquote
from zipfile import ZIP_DEFLATED, ZipFile
import re

from bs4 import BeautifulSoup

from common import OUT, ROOT, license_text

FILES = OUT / "bundle-files.txt"
"""Replay files and supporting evidence, listed relative to the workspace root."""

HEADER = (
    "Open four-proof-replay/index.html after extraction. The Markdown edition is "
    "four-proof-replay/REPORT.md.\nThe other folders contain selected earlier evidence. "
    "Full replay requires the original corpus. See four-proof-replay/README.md.\n"
    "For the replay software, see four-proof-replay/LICENSE and four-proof-replay/NOTICE.\n"
    "Source licenses and credits are in four-proof-replay/THIRD_PARTY_NOTICES.txt.\n"
)
"""Instructions shown alongside the extracted report and supporting directories."""


def inputs() -> dict[str, Path]:
    """Resolve only reviewed inputs and reject links, cache entries and duplicate names."""
    files = {}
    for name in FILES.read_text("utf8").splitlines():
        path = ROOT / name
        if path.resolve() != path or not path.is_relative_to(ROOT) or not path.is_file():
            raise ValueError(f"Invalid bundle path {name}")
        if "cache" in path.parts or name in files:
            raise ValueError(f"Unexpected bundle entry {name}")
        files[name] = path
    return files


def check_link(source: Path, url: str, names) -> None:
    """Require a local reference to resolve to a packaged file or directory."""
    if url.startswith(("https://", "http://", "#")):
        return
    dest = (source.parent / unquote(url.split("#")[0])).resolve()
    key = dest.relative_to(ROOT).as_posix()
    if key not in names and not any(name.startswith(key + "/") for name in names):
        raise ValueError(f"Missing evidence {key} linked from {source.name}")


def check_markdown(files: dict[str, Path]) -> None:
    """Validate links in replay documentation without following them into private folders."""
    for source in files.values():
        if source.is_relative_to(OUT) and source.suffix == ".md":
            for link in re.findall(r"\]\(([^)]+)\)", source.read_text("utf8")):
                check_link(source, link, files)


def verify(archive: ZipFile, files: dict[str, Path]) -> None:
    """Check the ZIP member set, every file digest and the offline report's local links."""
    if archive.testzip() or set(archive.namelist()) != {*files, "START.txt", "SHA256SUMS.txt"}:
        raise ValueError("Invalid ZIP contents")
    for row in archive.read("SHA256SUMS.txt").decode().splitlines():
        digest, name = row.split("  ", 1)
        if sha256(archive.read(name)).hexdigest() != digest:
            raise ValueError(f"Invalid checksum for {name}")
    page = OUT / "index.html"
    doc = BeautifulSoup(archive.read(page.relative_to(ROOT).as_posix()), "html.parser")
    credits = doc.select_one("#licenses pre")
    if not credits or credits.get_text() != license_text():
        raise ValueError("Rebuild the report with render.py before bundling")
    for link in doc.select("a[href]"):
        check_link(page, link["href"], files)


def bundle(destination: Path) -> None:
    """Create a new evidence archive, refusing to replace an earlier bundle."""
    files = inputs()
    check_markdown(files)
    manifest = []
    with ZipFile(destination, "x", compression=ZIP_DEFLATED, compresslevel=7) as archive:
        archive.writestr("START.txt", HEADER)
        for name, path in files.items():
            content = path.read_bytes()
            manifest.append(f"{sha256(content).hexdigest()}  {name}")
            archive.writestr(name, content)
        archive.writestr("SHA256SUMS.txt", "\n".join(manifest) + "\n")
    with ZipFile(destination) as archive:
        verify(archive, files)
    print("PASS", len(files), "files with checksums. ZIP bytes", destination.stat().st_size)


if __name__ == "__main__":
    bundle(ROOT / "four-proof-replay-evidence.zip")
