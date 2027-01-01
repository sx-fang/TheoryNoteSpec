# Offline statement reader

The reader shows the original PDF statements, their premises, definitions and immediate uses. The graph adds no explanations or proof nodes. **The HTML embeds the entire PDF**, including proof pages. Share it only with readers who may see the full note.

## Build a reader

Use Python 3.10+, `pdfplumber`, `pypdf` and Poppler’s `pdftocairo` on PATH. From the repository or kit root, try the compiled example or supply your own trusted note.

```sh
python -B -X utf8 tools/reader/portable.py template/theory_note_template.tex -o local/example.reader.html
python -B -X utf8 tools/reader/portable.py path/to/note.tex
```

The second command reads `note.tex`, `note.json` and `note.pdf` together and writes `note.reader.html`. Override paths with `--manifest`, `--pdf` and `-o`. Open the HTML directly in a modern browser. No server or network is needed.

After each edit, recompile the note, verify the manifest and rebuild the graph from the same revision. Deliver the standalone PDF and matching HTML by default. If generation fails, flag the previous HTML as stale.

The generator reads files without running TeX or project scripts. Standard checks expect the `theorynote` class, plain-text titles, A4 vector pages with original margins and named destinations, and a manifest with `entries`, `groups` and `clauses`. They check labels, boundaries, proof heading, dependencies and symbol targets. They cannot detect every stale PDF or establish mathematical correctness.

## Read the graph

| Action | Effect |
| --- | --- |
| Click the title or Legend | Show the full title and link colors. Escape dismisses this panel. |
| Hover in On demand | Preview direct inputs when nothing is selected. Original layout also offers Results and All. |
| Click a card | Expand Direct inputs in place at the current zoom. Click the last expanded card again to undo one level. Clicking an earlier card selects it without collapsing other levels. |
| Right-click a card | Open Source. Shift-click or the Source button also works. Close with × or Escape to keep the selection, levels and zoom. |
| Find or `/` | Search by symbol key, title or label. Follow Symbols to the declaration. |
| Drag or scroll | Pan from any card or background, or zoom at the pointer. Enable Move nodes to reposition cards. Escape cancels a drag. Blank clicks keep the view. |
| Use the floating controls | Pin dependencies, change layouts or choose ⋯ for more actions, including Start here, Enlarge and Original page. Narrow windows also list layouts and levels there. |
| Fit focus / Fit upstream / Fit | Frame expanded levels, include indirect dependencies or show the entire graph. Click a level number to frame that level. |
| Undo level / Back | Restore the previous level and viewport or follow reading history. |
| Clear / Reset layout | Clear the selection and restore the overview, or remove manual adjustments in the current layout. |

Orange links lead to immediate users. Direct inputs shows shared nodes once and keeps indirect paths lighter. **Direct only** hides unpinned indirect links without moving cards. At low zoom, cards show labels. Zoom in for the original type, or open Source for the shared title, premises and selected clause. Symbols without an exact glyph use their searchable source key. Local binders have no per-glyph hotspots.

## Use an existing project checker

For a project adapter, pass its checked entries, groups, labels, shared premises, clauses and symbols to `export_review`. This example uses the standard checker. Only explicit `--review` selects this route. Recheck and export whenever inputs change. SHA-256 detects changes without authenticating the reviewer.

```python
from pathlib import Path
import json, sys
sys.path.insert(0, str(Path("tools/reader").resolve()))
from review_data import export_review
from check_note import audit_note
from note_manifest import load_json

src = Path("template/theory_note_template.tex")
manifest, pdf = src.with_suffix(".json"), src.with_suffix(".pdf")
checked = audit_note(src.read_text(encoding="utf-8"), load_json(manifest))
record = export_review(checked, src, manifest, pdf)
Path("review.json").write_text(json.dumps(record), encoding="utf-8")
```

```sh
python -B -X utf8 tools/reader/portable.py template/theory_note_template.tex --review review.json -o local/reviewed.reader.html
```

Supply the following keyword arguments only from verified project records.

| Argument | Content |
| --- | --- |
| `bindings` | Symbol key to declaring entry for each reader. Defaults to the checker's symbols and readers. Resolve local and overloaded names by scope. |
| `parts`, `requirements` | Together, give records with node, key, heads and inputs in dependency order, then name and required statement nodes per clause. Use entry keys or printed labels stripped of A, D and parentheses. Without these records a definition stays whole. |
| `part_symbols` | Checked keys for each split part. This can narrow symbol visibility without adding new links. Otherwise the reader looks for the original notation and the part's declarations. |
| `locations`, `definitions` | One-based inclusive source lines for entries with local instances and the audited definition closure for each result clause. |
| `glyph_hints` | Map symbol keys to checked PDF character sequences. Each hint must match inside the declaring entry. |

The `review` manifest extension distinguishes statement roots from discharged assumptions. The `scoped` extension supports local EntryRef links and law sources. Splitting a definition checks its printed parts, shared prefix, declaration symbols, folded dependencies and clause closure. Proof calls contribute no graph edges.

## Resource limits

The generator checks the manifest, the actual graph and the cost of extracting and converting pages. Each option takes a positive integer.

| Option | Default | Limit |
| --- | ---: | --- |
| `--max-nodes` | 600 | Nodes |
| `--max-links` | 3200 | Edges |
| `--max-work` | 32000000 | Nodes squared times the larger of one and the edge count |
| `--memory-mib` | 1024 | Estimated memory in MiB |
| `--seconds` | 90 | Generation time in seconds |

The memory budget is also capped at one third of available memory, or 512 MiB if unknown. `READER_CAPACITY` (exit 3) and `READER_INPUT` (exit 2) preserve existing output. The reader never drops nodes or edges to fit.

The browser checks memory and enforces a 15-second layout and routing budget. Detected failures leave the original PDF available. Estimates cannot guarantee recovery from system termination.

## Verify a build

The browser tests additionally use Node.js, Playwright and Chromium. Set `SHELL_EXE` to an existing compatible browser executable if needed. Run the template build above first. Multiple HTML paths are tested sequentially.

```sh
python -B -X utf8 -m unittest discover -s tools/reader -v
node tools/reader/test_reader.cjs local/example.reader.html
node tools/reader/test_focus.cjs local/example.reader.html
node tools/reader/test_navigation.cjs local/example.reader.html
node tools/reader/test_interactions.cjs local/example.reader.html
```

Keep the extracted kit intact. `SHA256SUMS` lists its files and the generator checks the packaged interface components.
