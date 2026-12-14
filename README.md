# TheoryNoteSpec

TheoryNoteSpec helps language models extract mathematical statements and proofs from research papers and present them as English LaTeX notes. It uses mathematical notation, a small set of logical markers and standard terminology.

Model-generated proofs often say “under suitable conditions” without listing those conditions, or “by the preceding result” without identifying the result. A reader then has to reconstruct which hypotheses support which claims. TheoryNoteSpec asks the writer to define each symbol, state the premises of each clause and identify the justification for each key inference.

[Read the specification](theory_note_spec.md) · [View the three-page example](template/theory_note_template.pdf) · [Use the template](template/README.md) · [Find free references](OPEN_REFERENCES.md)

[MIT](LICENSE) covers code and templates. [CC BY 4.0](LICENSE-CC-BY-4.0) covers documentation and tables. [You choose the terms for your own writing.](#your-notes-and-papers)

## Prompt for an agent

> Follow `theory_note_spec.md` and `template/` to extract this paper's statements and proofs without changing their scope, and record errors, gaps and repairs in `audit_report.md`.

## What a reader should be able to check

In Theorem 2 on page 2 of the [example](template/theory_note_template.pdf), clause (a) gives an error bound over a finite interval. Clause (b) states convergence. Both list their full premises. Only (a) assumes a bound on the specified interval.

On page 3 the proof of (b) derives the required bound on each tail interval before invoking (a). This distinction matters whenever a proof uses an earlier result without taking all its premises as additional hypotheses.

## Quick start

The checks use Python 3.10 or later and its standard library. Run these commands from the repository root. No textbook files, network connection or TeX installation are required for these checks.

```sh
python -B check_note.py template/theory_note_template.tex template/theory_note_template.json --audit template/audit_report.example.md
python -B -m unittest -v
```

To write a note, copy [the class](template/theorynote.cls), [the example source](template/theory_note_template.tex) and [the manifest](template/theory_note_template.json) into the same directory. Rename the last two files for your note and keep the class filename unchanged. For [multiline formulas](template/README.md#multiline-formulas), use `\FormulaRows` as in D5 and A8(a).

1. Replace the example with your own [statements, supplementary results and proofs](theory_note_spec.md#structure). Preserve the [fixed reading guide](theory_note_spec.md#fixed-reading-guide) verbatim.
2. Trace the dependencies of each clause from the mathematics and the proof. Record them independently in the JSON manifest. Copying the printed premise list defeats the comparison.
3. Write a separate `audit_report.md` using the [worked report](template/audit_report.example.md). Follow [Error and gap handling](theory_note_spec.md#error-and-gap-handling) and [record each finding](template/README.md#mathematical-audit). A counterexample to a proof step may leave the theorem intact.
4. Run the first command above with your own paths. Then [compile with pdfLaTeX](template/README.md#build-and-check) and pass the resulting `.aux` file to `check_note.py`. Complete the [mathematical and visual review](theory_note_spec.md#final-review). The checker verifies structure, vocabulary and recorded dependencies. It cannot establish that a proof is correct. The example has a paper proof and has not been verified in Lean.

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

The English specification at the repository root is the only maintained edition. The preview contains a worked audit of the example. Keep completed reports, textbooks and local archives private. Check for private data in notes, PDF metadata, attachments and commit identities before sharing.

## Licensing

Copyright © 2026 sx-fang. The license depends on which part of TheoryNoteSpec you reuse.

| License | Project files |
|---|---|
| [MIT](LICENSE) | Python tools and tests, the LaTeX class and template source, the JSON manifest, `.gitignore` and `.gitattributes` |
| [CC BY 4.0](LICENSE-CC-BY-4.0) | The specification, READMEs, reference guide, worked audit, example PDF and original content and arrangement of the TSV tables |

When sharing the documentation or a translation, credit [TheoryNoteSpec by sx-fang](https://github.com/sx-fang/TheoryNoteSpec), link to [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) and indicate any changes. Keep the MIT notice with copies or substantial portions of the software or template source.

### Your notes and papers

You choose the terms for your own contributions. You may submit, publish, sell and distribute your notes and papers without licensing them under MIT or CC BY 4.0.

As an additional permission, the copyright holder allows you to reproduce and adapt the fixed reading guide in your own source files and published documents, and to use the headings, labels and layout produced by the class, worldwide and royalty-free. You may share these elements as part of your work without crediting TheoryNoteSpec, displaying a license or describing changes to those elements.

When sharing the class or substantial portions of its code, include the [MIT notice](LICENSE). The [single-file export](template/README.md#optional-exports) includes it in LaTeX comments. It does not appear in the PDF.

These permissions cover only material the project has the right to license. Third-party papers, textbooks, fonts and packages retain their own terms.
