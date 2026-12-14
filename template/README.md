# Using the theorynote class

[Example PDF](theory_note_template.pdf) · [LaTeX source](theory_note_template.tex) · [Class](theorynote.cls) · [Manifest](theory_note_template.json) · [Writing rules](../theory_note_spec.md) · [Publishing your note](../README.md#your-notes-and-papers)

Keep the class, source and manifest together. Replace the title and content. Preserve `\documentclass{theorynote}`, the table of contents and the fixed reading guide. Maintain all styling in the class. Use stable keys beginning with an English letter, followed by letters, digits, underscores or hyphens. Keep display numbers out of keys.

## One implication per clause

In [Theorem 2](theory_note_template.tex), clause (a) uses A8(a) and clause (b) uses A8(b). The class assigns the numbers. Cover either clause and the other still states a complete implication.

```tex
\begin{theorem}{Finite intervals and convergence}{iteration}
  \ResultPart{a}
  \Premises{space,map,fixed,path,window}
  \Conclusion[finite]{d(x_{k + N}, p) \le q^{N} d(x_{k}, p)
    + \frac{1 - q^{N}}{1 - q}\,\varepsilon}
  \ResultPart{b}
  \Premises{space,map,fixed,path,vanishing}
  \Conclusion[limit]{\lim_{i \to \infty} d(x_{i}, p) = 0}
\end{theorem}
```

- `\Premises` and `\Conclusion` form one `If …, then …` statement. The equation key in brackets is optional. Omit `\ResultPart` for a single claim. For several clauses, start at `a` and proceed in order. Repeat every shared premise.
- Use `\Then{formula}` alone in a result box only for a claim with no external premises. Both premise lists must be empty and the manifest must include `"unconditional": true`. In a proof, `Then` marks an inference whose justification must be clear.
- For (b), take $\eta>0$. By A8(b), choose $j$ such that $\delta_i\le (1-q)\eta/2$ for all $i\ge j$. For each $n\in\mathbb N_0$, this proves A8(a) with $(k,N,\varepsilon)=(j,n,(1-q)\eta/2)$. Now invoke (a). The finite-interval assumption has been proved for these arguments.

## Commands

| Location | Syntax and use |
|---|---|
| Front matter | Put `\Source{key}{term}{notation}{source}{definition}{page}{first-entry}` in `sources`. Leave notation empty or enclose it in `\(...\)`. Use `--` for a page range. Follow the table with `\Book{source}{bibliographic data}`. Use `\Term{key}{complete predicate}` in a formula. Omit the table and its heading when there are no registered terms. |
| Parts | Use `\MainStatements`, optional `\SupplementaryResults`, `\Proofs`, `\MainProofs` and, if needed, `\SupplementaryProofs` in this order. Organize the first two parts with `\section{title}` and subordinate headings. |
| Data and notation | Use `\Suppose{key}{formula}` or `\Define{key}{formula}`. Supply just the mathematical content. The class adds delimiters and the final period. Use `:=` for definitions. |
| Assumptions | Use `\begin{assumption}{short title}{group-key}` and `\end{assumption}`. In a singleton group, reuse the group key for `\Suppose`. Otherwise give each member a separate key. A `\Define` may appear between members, as in A2(a), D3, A2(b). |
| Results | The environments `theorem`, `corollary`, `proposition`, `lemma` and `counterexample` take `{short title}{result-key}`. Citing a whole group includes every A member. Cite individual keys for a subset. |
| Proofs | Use `\begin{noteproof}{result-key}` and `\end{noteproof}`. Match each statement clause with `\ProofPart{a}`, etc. The counter for `\Step` runs through the proof. The role in `\ProofLine[references]{role}{formula}` is `Suppose`, `Define`, `Then` or `Case`. Use `\ProofDisplay[references]{formula}` or `\ProofAligned[references]{aligned content}` for displayed inferences. |
| Justifications | Separate references with commas. Use `\EntryRef{entry}`, `\ResultRef{result}`, `\PartRef{result}{letter}`, `\StepRef{earlier-step-in-this-clause}`, `\EqRef{equation-in-this-clause}` or `\Basis{short name}{source}{locator}`. Cite the specific clause of a multipart result. |

## Choosing a definition

Consult the [term index](../theory_terms.tsv). A term can have several approved editions. Use exactly one row for the sense in your note. Match its source key, definition number and printed pages. In the example the source row is

```tex
\Source{metric}{metric space}{\((X, d)\)}{Lebl 2026}{7.1.1}{255}{space}
```

A `\Book` entry may end with `\href{url}{Online text}` when the exact HTTPS link is registered for that edition in the [source index](../theory_sources.tsv). Escape the fragment marker as `\#` in LaTeX. The checker compares strings offline. The link in the sample opens [the metric axioms](https://www.jirka.org/ra/html/sec_metric.html#sec_metric-6).

The earlier source tuple `{Ziemer 2017}{3.24}{40--41}` is also valid with the corresponding bibliography entry. If neither edition is available, the [reference guide](../OPEN_REFERENCES.md#metric-axioms) shows the conditions you can state explicitly instead.

## Independent manifest

Trace dependencies from the mathematical statements and proofs. Maintain the manifest separately, in declaration order.

- `groups` gives the `key` and A `members` of each group. When definitions intervene, add `entries` in the exact order inside the box, including D entries. Maintain the group title only in the source.
- `entries` maps every A member, standalone A entry and D entry to `introduces` and `needs`. These are the new symbols and direct dependencies. Record the base symbol, for example `"\\delta"` in JSON for $\delta_i$. Bind the index separately.
- Each record in `clauses` has a unique `name`, such as `iteration:b`. List the expected display keys in `references` and the individual A hypotheses actually needed in `premises`. Trace dependencies through D entries without listing them as premises.

For Theorem 1, Theorem 2(a), Theorem 2(b) and Lemma 3, the printed counts are 3, 5, 5 and 2. The expanded counts are 4, 6, 6 and 2. Lemma 3 uses only A2(a) and requires no contraction constant.

The [checker](../check_note.py) recognizes the example's commands, simple quantifiers, common indexed operators and registered terms. It checks syntax, symbol names, recorded dependencies, proof clauses and circular references. Review local scope, substitutions, well-definedness and mathematical validity separately. Add positive and negative tests before extending the grammar. Record the scope of any formal verification as part of the [final review](../theory_note_spec.md#final-review). The example has no Lean verification.

## Build and check

Use Python 3.10 or newer and pdfLaTeX with the packages listed in [theorynote.cls](theorynote.cls). Run the commands from the repository root. Keep the example and the local class together during compilation.

### Linux and macOS

```sh
set -eu
build=$(mktemp -d)
cp template/theorynote.cls template/theory_note_template.tex "$build/"
(
  cd "$build"
  for pass in 1 2 3
  do
    pdflatex -no-shell-escape -interaction=nonstopmode -halt-on-error theory_note_template.tex
  done
)
python3 -B check_note.py template/theory_note_template.tex template/theory_note_template.json --aux "$build/theory_note_template.aux"
echo "$build/theory_note_template.pdf"
```

The example stabilizes in three passes on the tested TeX installation. For a longer note repeat until the contents and cross-references are stable. Check the log for warnings and inspect the PDF.

### Windows PowerShell

The following script uses a fresh temporary folder and checks the auxiliary files for stability.

```powershell
$ErrorActionPreference = 'Stop'
$src = (Resolve-Path -LiteralPath 'template').Path
$build = New-Item -ItemType Directory -Path (Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString()))
$base = 'theory_note_template'
Copy-Item -LiteralPath "$src\theorynote.cls","$src\$base.tex" -Destination $build.FullName
Push-Location -LiteralPath $build.FullName
try {
    if ((Get-Location).Path -ne $build.FullName) { throw 'Wrong build directory' }
    $last = ''
    $stable = $false
    foreach ($pass in 1..6) {
        pdflatex -no-shell-escape -interaction=nonstopmode -halt-on-error "$base.tex"
        if ($LASTEXITCODE) { throw 'pdfLaTeX failed' }
        $state = (Get-FileHash -LiteralPath "$base.aux","$base.toc").Hash -join ','
        if ($pass -ge 3 -and $state -eq $last) {
            $stable = $true
            break
        }
        $last = $state
    }
    if (-not $stable) { throw 'Unstable references' }
    Select-String -LiteralPath "$base.log" -Pattern 'Warning:|Overfull|Underfull|Missing character'
} finally {
    Pop-Location
}
python -B check_note.py "$src\$base.tex" "$src\$base.json" --aux "$build\$base.aux"
if ($LASTEXITCODE) { throw 'Static checks failed' }
Write-Output "$build\$base.pdf"
```

### Optional exports

For a single-file source, append `--export path/to/new-file.tex` to the checker command. The file must be new. Compile it in a separate directory without the class and compare the pages with the full edition. Continue editing the original source.

The export embeds the class and its complete [MIT notice](../LICENSE) as LaTeX code and comments, respectively. Keep the notice when sharing the exported source. If you distribute the class separately, include `LICENSE` with it. The [permission for your own notes](../README.md#your-notes-and-papers) covers the fixed guide and rendered layout.

For a requested statements-only edition or a regression check, run `pdflatex -no-shell-escape -jobname=short '\def\StatementsOnly{1}\input{theory_note_template.tex}'` in the isolated build directory. Repeat until stable. Check that it contains only the front matter and main statements with no dangling links to proofs.

## Regression checks

1. Run `python -B -m unittest -v`. Check that the negative cases cover missing clause labels, duplicate `If` lines, inherited assumptions, incorrect group expansion, undeclared indices, self-reference, missing proofs, cycles and invalid sources. In a temporary copy, remove `\ResultPart{b}` and verify that LaTeX stops at the second `If`.
2. Inspect fonts, margins, headers, contents, bookmarks, parts and numbering in the PDF. Test repeated table headers, frame breaks, heading placement, the widest labels and long formulas. Rename a group once and check every reference after recompilation.
3. In a temporary copy narrow the text block and lengthen a group name. Keep each number with the first word, and the final word with `then`. Continuation lines must align with the first A label. Count a wrapped link once and verify each segment against its destination. Check groups, members, definitions, results, clauses, proofs, equations, sources and first uses.
4. Compare the full, standalone and statements-only editions. Preserve the [fixed guide](../theory_note_spec.md#fixed-reading-guide) exactly. Record the tested versions, builds and checks.

For older notes keep their corresponding manifests and labels. `check_premises.py` also accepts earlier interval and group manifests. See the header of `check_proof_language.py` for legacy `--metadata` fields. `check_reading_guide.py` can inspect several sources. Review every clause again after a migration.
