"""Compare the guide in a standalone note source with the fixed TheoryNoteSpec text.

This check covers the literal source interval. Inspect the rendered pages as well.
"""
from hashlib import sha256
from pathlib import Path
import re
import sys


def template(spec):
    parts = spec.split("## Fixed reading guide\n")
    if len(parts) != 2:
        raise ValueError("Expected one guide section in the specification")
    section = parts[1].split("\n## ", 1)[0]
    blocks = re.findall(r"^```latex\n(.*?)^```$", section, re.M | re.S)
    if len(blocks) != 1 or blocks[0].count(r"\section*{How to read this note}") != 1:
        raise ValueError("Expected one LaTeX block with the fixed guide")
    return blocks[0].strip("\n")


def check_guide(tex, spec):
    guide = template(spec)
    toc = r"\tableofcontents"
    sources = r"\section*{Sources of definitions}"
    if tex.count(toc) != 1 or tex.count(sources) > 1:
        raise ValueError("Ambiguous contents or sources boundary")
    if tex.count(r"\section*{How to read this note}") != 1 or tex.count(guide) != 1:
        raise ValueError("The fixed guide is missing, changed or duplicated")
    start = tex.index(toc) + len(toc)
    boundary = sources if sources in tex else (r"\MainStatements" if r"\MainStatements" in tex else r"\section{")
    stop = tex.find(boundary, start)
    if boundary == r"\MainStatements":
        # A proof can cite a book or paper even with no named definitions.
        first_book = tex.find(r"\Book{", start, stop)
        if first_book != -1:
            stop = first_book
    if stop <= start or tex[start:stop].strip("\n") != guide:
        raise ValueError("Unexpected position or extra material around the guide")
    return sha256(guide.encode("utf-8")).hexdigest()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("Usage: python check_reading_guide.py NOTE.tex [NOTE2.tex ...]")
    spec = Path(__file__).with_name("theory_note_spec.md").read_text(encoding="utf-8-sig")
    for file in sys.argv[1:]:
        try:
            digest = check_guide(Path(file).read_text(encoding="utf-8-sig"), spec)
        except (OSError, ValueError) as err:
            raise SystemExit(f"{file}: {err}") from err
        print(f"PASS {file} {digest}")
