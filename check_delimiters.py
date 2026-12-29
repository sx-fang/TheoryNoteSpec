"""Check explicit delimiter sizes and locate formulas for visual review.

The standalone scan also works on custom notes. It reads literal source,
without expanding macros, measuring glyphs or certifying a document.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
import re


OPEN = {"(": ")", "[": "]", r"\{": r"\}"}
OPEN.update({r"\l" + name: r"\r" + name
             for name in ("brace", "angle", "floor", "ceil", "vert", "Vert")})
BARS = {"|": "vert", r"\vert": "vert", r"\|": "Vert", r"\Vert": "Vert"}
SIZES = ("", "big", "Big", "bigg", "Bigg")
MARK = r"(?:[][()|]|\\[{}|]|\\(?:[lr](?:brace|angle|floor|ceil|[vV]ert)|[vV]ert)(?![A-Za-z]))"
SIZED = re.compile(r"\\(?:(left|right|middle)|([bB]igg?)([lrm]?))\b\s*(" + MARK + r"|\.)")
TOKEN = re.compile(SIZED.pattern + "|" + MARK + r"|%[^\n]*|\\[A-Za-z]+|\\.|[{}]")
TALL = re.compile(r"\\(?:(?:d?frac|sum|prod|i{1,3}nt|binom|bigcup|bigcap)(?![A-Za-z])"
                  r"|lim(?:sup|inf)?(?=\s*_)|begin\{(?:[pb]matrix|cases)\})")
SHORT = re.compile(r"\s*(?:[a-zA-Z0-9]|\\[a-zA-Z]+)\s*")
BREAK = re.compile(r"\s*(?:\\\\|\\ClauseBreak\b)")


@dataclass(frozen=True)
class Finding:
    start: int
    end: int
    message: str
    error: bool = False


def findings(text):
    """Pair visible marks within TeX groups. Leave ambiguous bars to review."""
    stack = []
    # Distinct scopes at the same brace depth must never share a bar.
    bars = [{}]
    for token in TOKEN.finditer(text):
        depth = len(bars)
        auto, fixed, side, mark = token.groups()
        mark = mark or token[0]
        if mark in ("{", "}"):
            if mark == "{":
                bars.append({})
            else:
                while stack and stack[-1][0] == depth:
                    stack.pop()
                if depth > 1:
                    bars.pop()
            continue
        if auto == "middle" or side == "m":
            continue
        size = None if auto else SIZES.index(fixed or "")
        if mark in BARS:
            family = BARS[mark]
            if auto or side:
                mark = "\\" + (auto[0] if auto else side) + family
            else:
                # A lone bar may be a restriction, a condition or evaluation.
                # Only use a neutral pair at the same level as a review hint.
                if (family == "vert" and stack and stack[-1][2] in (r"\{", r"\lbrace")
                        and size and size == stack[-1][3]):
                    continue  # sized set separator
                key = (stack[-1][1].start() if stack else -1, family)
                other = bars[-1].pop(key, None)
                if other is None:
                    if not re.match(r"\s*[_^=<>]", text[token.end():token.end()+12]):
                        bars[-1][key] = token
                elif other[2] != fixed:
                    yield Finding(other.start(), token.end(), "check different bar sizes")
                elif not size and TALL.search(text, other.end(), token.start()):
                    yield Finding(other.start(), token.end(), "check bar height around tall content")
                continue
        if mark not in OPEN and mark not in OPEN.values() and mark != ".":
            continue
        if mark in OPEN or (mark == "." and auto == "left"):
            stack.append((depth, token, mark, size))
            continue
        if not stack or stack[-1][0] != depth:
            continue
        _, left, opening, level = stack.pop()
        if "." in (opening, mark):
            # Each half of a split automatic pair measures a different row.
            # One-sided restrictions and evaluations alone need no warning.
            if opening != "." and mark == "." and BREAK.match(text, token.end()):
                yield Finding(left.start(), token.end(), "compare independently sized rows in the PDF")
            continue  # e.g. a restriction or an evaluation bar
        if OPEN[opening] != mark and not (opening in "([" and mark in ")]"):
            continue  # logical matching is checked independently
        a, b = left.start(), token.end()
        if size != level:
            yield Finding(a, b, f"unequal delimiter sizes {left[0]} ... {token[0]}", True)
        elif size == 0 and TALL.search(text, left.end(), token.start()):
            yield Finding(a, b, "check delimiter height around tall content")
        elif size in (2, 3, 4) and SHORT.fullmatch(text, left.end(), token.start()):
            yield Finding(a, b, "check for oversized delimiters")
        if stack and stack[-1][0] == depth and size and stack[-1][3] is not None:
            if size > stack[-1][3]:
                yield Finding(stack[-1][1].start(), b, "check larger inner delimiters")


def check_sizes(expr, where):
    for item in findings(expr):
        if item.error:
            raise ValueError(f"{where}: {item.message}")
    # TeX groups (including substack arguments) and nested matrices have
    # their own cells. Their breaks do not split an enclosing pair.
    levels = [0]
    for token in re.finditer(r"\\(?:left|right|middle|begin|end|ClauseBreak)\b|[{}&]|\\.", expr):
        mark = token[0]
        if mark in (r"\begin", "{"):
            levels.append(0)
        elif mark == r"\left":
            levels[-1] += 1
        elif mark in (r"\right", r"\middle"):
            if not levels[-1]:
                raise ValueError(f"{where}: {mark} without an opening delimiter")
            if mark == r"\right":
                levels[-1] -= 1
        elif mark in (r"\\", "&", r"\ClauseBreak", r"\end", "}"):
            if levels[-1]:
                raise ValueError(f"{where}: automatic delimiters cannot cross a cell or row")
            if mark in (r"\end", "}") and len(levels) > 1:
                levels.pop()
    if any(levels):
        raise ValueError(f"{where}: unclosed automatic delimiter")


def unsized(expr):
    """Keep the visible mark, TeX token boundaries and all source offsets."""
    def replace(m):
        if m[1] == "middle" or m[3] == "m" or m[4] == ".":
            return m[0]
        return m[4].rjust(len(m[0]))
    return SIZED.sub(replace, expr)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tex", type=Path)
    args = parser.parse_args()
    source = args.tex.read_text(encoding="utf-8-sig")
    start = max(0, source.find(r"\begin{document}"))
    print("DIAGNOSTIC ONLY. Check all delimiter heights and nesting in the PDF.")
    for item in findings(source[start:]):
        pos = start + item.start
        line = source.count("\n", 0, pos) + 1
        excerpt = " ".join(source[pos:start + item.end].split())[:80]
        print(f"{args.tex}:{line}: {item.message}: {excerpt}")
