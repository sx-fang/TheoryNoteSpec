# TheoryNote statement reader

Explore the statement section of a TheoryNoteSpec note in an offline browser. Each card uses vector glyphs from the compiled PDF. The graph follows the recorded assumptions, definitions and result clauses. It adds no commentary or proof nodes. The original note remains independent of the reader.

**An exported HTML file includes the whole PDF.** Keep the file private when the note or its proof pages are private.

## Build a reader

Use a trusted, reviewed TeX source, JSON manifest and PDF from the same revision. The generator reads these files without running TeX or project scripts. It uses Python 3.10 or later with `pdfplumber` and `pypdf`, and expects Poppler's `pdftocairo` on PATH. Tested with Python 3.12, pdfplumber 0.11.9, pypdf 6.21.4 and Poppler 25.02.0.

Run from the repository root or the root of the extracted kit. The first command uses the compiled example.

```sh
python -B -X utf8 tools/reader/portable.py template/theory_note_template.tex -o local/example.reader.html
python -B -X utf8 tools/reader/portable.py path/to/note.tex
```

By default the second command reads `note.json` and `note.pdf` beside the TeX file and writes `note.reader.html`. Use `--manifest`, `--pdf` and `-o` to change these paths. Open the output directly in a modern browser with JavaScript and SVG enabled. It requires no server, external fonts or network connection.

The standard input route runs the project's structural checker. It expects the `theorynote` class, plain-text titles, A4 vector pages with the original margins and named destinations, and a manifest with `entries`, `groups` and `clauses`. The reader checks printed labels, anchor sets, statement boundaries, proof heading, dependency closure and symbol targets. The proof section may start on the last statement page. Unsupported or ambiguous layouts can halt generation. Recompile after changing the note. Matching anchors alone cannot detect every stale PDF, and these checks cannot establish mathematical correctness.

## Read the graph

| Action | Effect |
| --- | --- |
| Hover in On demand | Preview direct inputs when no source is selected. |
| Click or tap a card | Open Direct inputs. Click another card to add a level. Earlier levels keep priority over new ones. Click an expanded node to return to its level. |
| Shift-click or right-click and choose View source | Open the source without adding a level. In Original, this highlights upstream dependencies and immediate users. |
| Click an empty area | Keep the layout, selection, camera and open source. |
| Drag anywhere | Pan the graph, even when starting on a card. Roll the wheel to zoom at the pointer. |
| Move nodes | Off by default. Turn it on to reposition individual cards with a left drag. Dragging the background or using the middle button still pans. Escape cancels a node drag. Turn it off to protect the new positions. Single clicks open Direct inputs in either mode. |
| Right-click a node | Change layout, start a new chain with Start here, pin inputs, enlarge the statement or visit its original page. Shift-right-click opens the browser menu. |
| Click a level number or Fit focus | Frame one level or all expanded levels. Fit upstream also includes indirect dependencies. Fit shows the whole graph. |
| Undo level or Back | Remove the most recent level and restore its viewport, or follow reading history. |
| Original or close Source | Restore the overview and its manual positions. Reset layout explicitly removes manual adjustments in the current layout. |
| Find or `/` | Search by symbol key, title or label. Exact symbol keys take priority. |

In **Direct inputs**, shared nodes appear once. Direct edges remain visible for each expanded level. Indirect dependencies have lighter paths and their own layout. Other nodes remain available as labels below. Orange marks immediate users. **Direct only** hides unpinned indirect edges without moving nodes. Pin preserves the chosen edge set when you navigate. **Full context** arranges upstream dependencies and immediate users together, placing unrelated cards to the right. In **Original**, choose On demand, Results or All for background edges.

At overview scale, cards show labels and, where space and complete glyphs allow, declared symbols. Zoom in, open Source or use Enlarge to read the original type. Shared titles and premises appear with the selected clause, with sibling clauses and page gaps omitted. The fragments keep a common horizontal frame and scale. Page opens the original page. The graph can grow large and paths can cross.

**Symbols** follows verified bindings. If the exact glyph cannot be matched, the reader displays the searchable source key and lists it in the build output. Local binders have no per-glyph hotspots. Local references in project reviews remain navigation links.

## Use an existing project checker

A project with its own checker can supply a trusted JSON export after checking the current inputs. The generator enters this route only with an explicit `--review`. It never falls back to it after a standard failure. The SHA-256 digests detect a changed source, manifest or PDF. They do not authenticate an auditor. Check and export again after changing any input.

This example uses the standard checker to illustrate the interface. In a project adapter, pass the already checked object with entries, groups, labels, shared premises, clauses and symbol information.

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

The memory estimate covers input and SVG sizes, glyphs, nodes, edges and routing caches. It is capped at one third of reported available memory, or 512 MiB when availability is unknown. Capacity failures report `READER_CAPACITY` with exit code 3. Incompatible inputs normally report `READER_INPUT` with code 2. The generator preserves existing output on failure and does not drop nodes or edges to meet a limit.

The browser checks graph size and memory before loading SVG, using device and heap information where available. Layout and route recomputation include time checks with a 15-second budget. On a detected failure the page shows an error and keeps the original PDF download available. Estimates and periodic checks cannot prevent every system termination or catch a single long operation before it completes.

## Verify a build

The browser tests additionally use Node.js, Playwright and Chromium. Set `SHELL_EXE` to an existing compatible browser executable if needed. Run the template build above first. Multiple HTML paths are tested sequentially.

```sh
python -B -X utf8 -m unittest discover -s tools/reader -v
node tools/reader/test_reader.cjs local/example.reader.html
node tools/reader/test_focus.cjs local/example.reader.html
node tools/reader/test_navigation.cjs local/example.reader.html
node tools/reader/test_interactions.cjs local/example.reader.html
```

The tests compare source fragments, symbol links, immediate uses and upstream paths. They exercise nested layouts, shared inputs, pins, navigation, interrupted gestures, resizing and restoration. Reduced graphs in disposable pages check that unrelated nodes cannot move the primary layout. Memory and timeout faults use simulated values.

Distribute the portable kit intact. Its SHA256SUMS lists the included files, and the generator checks packaged interface components against their inventory. A source checkout reads the editable components directly.
