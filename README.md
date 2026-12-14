# TheoryNoteSpec

TheoryNoteSpec helps language models extract mathematical statements and proofs from research papers and present them as English LaTeX notes. It uses mathematical notation, a small set of logical markers and standard terminology.

Model-generated proofs often say “under suitable conditions” without listing those conditions, or “by the preceding result” without identifying the result. A reader then has to reconstruct which hypotheses support which claims. TheoryNoteSpec asks the writer to define each symbol, state the premises of each clause and identify the justification for each key inference.

[Read the specification](theory_note_spec.md) · [View the three-page example](template/theory_note_template.pdf) · [Use the template](template/README.md) · [Find free references](OPEN_REFERENCES.md)

## Prompt for an agent

> Follow `theory_note_spec.md` and the LaTeX template in `template/` to extract this paper's statements and proofs, preserving their scope and flagging any gaps.

## What a reader should be able to check

In Theorem 2 on page 2 of the [example](template/theory_note_template.pdf), clause (a) gives an error bound over a finite interval. Clause (b) states convergence. Both list their full premises. Only (a) assumes a bound on the specified interval.

On page 3 the proof of (b) derives the required bound on each tail interval before invoking (a). This distinction matters whenever a proof uses an earlier result without taking all its premises as additional hypotheses.

## Quick start

The checks use Python 3.10 or later and its standard library. Run these commands from the repository root. No textbook files, network connection or TeX installation are required for these checks.

```sh
python -B check_note.py template/theory_note_template.tex template/theory_note_template.json
python -B -m unittest -v
```

To write a note, copy [the class](template/theorynote.cls), [the example source](template/theory_note_template.tex) and [the manifest](template/theory_note_template.json) into the same directory. Rename the last two files for your note and keep the class filename unchanged.

1. Replace the example with your own [statements, supplementary results and proofs](theory_note_spec.md#structure). Preserve the [fixed reading guide](theory_note_spec.md#fixed-reading-guide) verbatim.
2. Trace the dependencies of each clause from the mathematics and the proof. Record them independently in the JSON manifest. Copying the printed premise list defeats the comparison.
3. Run the first command above with your own paths. Then [compile with pdfLaTeX](template/README.md#build-and-check) and pass the resulting `.aux` file to `check_note.py`. The template guide also explains how to export a single LaTeX source file.
4. Complete the [mathematical and visual review](theory_note_spec.md#final-review). A passing check covers structure, vocabulary and recorded dependencies. It cannot establish that a proof is correct. The example has a paper proof and has not been verified in Lean.

## Working without a textbook

The [reference guide](OPEN_REFERENCES.md) gives the metric axioms used in the example and links to freely readable definitions and results. The example cites [Lebl, Definition 7.1.1](https://www.jirka.org/ra/html/sec_metric.html#sec_metric-6). Its bibliography links directly to the definition. The original Ziemer citation remains valid with its own definition and page numbers.

When a source uses different hypotheses, state the conditions explicitly and prove the needed implication. Do not attribute a result to an edition you could not check.

| File | Purpose |
|---|---|
| [Sources](theory_sources.tsv) | Edition keys, bibliographic data and optional public links |
| [Terms](theory_terms.tsv) | Approved senses and exact definition locators. `formula-only` entries require explicit mathematical conditions. |
| [Results](theory_results.tsv) | Short names, edition keys, original result numbers and printed pages |
| [Review form](theory_terms_pending.tsv) | Empty form for proposed terms. Keep completed reviews private. |

## Preview scope

This preview includes no textbook files, scans or private review records. Public links lead to the respective authors' or institutions' sites. Check for private data in notes, PDF metadata, attachments and commit identities before sharing.

No open-source license has been selected for this preview. Third-party works remain subject to their own terms.
