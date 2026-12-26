# Using the theorynote class

[Example PDF](theory_note_template.pdf) · [LaTeX source](theory_note_template.tex) · [Class](theorynote.cls) · [Manifest](theory_note_template.json) · [Writing rules](../theory_note_spec.md) · [Publishing your note](../README.md#your-notes-and-papers)

Keep the class, source and manifest together. Replace the title and content. Preserve `\documentclass{theorynote}`, the table of contents and the fixed reading guide. Maintain all styling in the class. Use stable keys beginning with an English letter, followed by letters, digits, underscores or hyphens. Keep display numbers out of keys.

## Numbering and navigation

Every declaration and hypothesis in either statement section belongs to a named assumption group. Its A number shares a sequence with definitions (D). A single member uses the group number alone. The class places a short single member beside its heading and moves longer content below it. Multiple members take letters. An intervening definition takes the next D number without interrupting the member letters. Theorems, corollaries, lemmas, propositions and counterexamples share a second sequence. Both start at 1 and run across sections and parts. Use keys for references. The class supplies display numbers and repeated group names.

Keep titles with the first line of content. Let front matter span pages and repeat table headings. Check that the contents and bookmarks follow the reading order. The contents show each part's page range, the main result numbers and both proof divisions when present.

## Declarations and hypotheses

Enclose every statement-level `\Let`, `\ForLet` and `\Suppose` in an `assumption` environment. Group related data and conditions by object, scope and use. In A4, `point` declares a given point. The separate entry `invariance` requires it to be fixed.

```tex
\begin{assumption}{Fixed point}{fixed}
  \Let{point}{p \in X}
  \Suppose{invariance}{T(p) = p}
\end{assumption}
```

Use `fixed` in the premise list when both members are needed. Use `point` alone when only the given point is needed. An existence hypothesis such as `\Suppose{existence}{\exists p \in X \colon T(p) = p}` binds `p` locally. It provides no named point for later entries.

To migrate a former standalone A entry, wrap it in a named group with the same key, add that group to the manifest and verify that clause dependencies are unchanged. When migrating a mixed `\Suppose`, move the free data into `\Let` or `\ForLet`. Keep the original domains, quantifier order and witness dependencies. Update references, the manifest and the audit after splitting the entry.

Write `\Let{space}{(X, d)\ \Term{metric}{be a metric space}}` for the typed pair in A1. Use `is` or `are` when asserting a property. The checker accepts `\in`, `\subseteq`, `\colon ... \to`, a registered type or the bare set declaration in [Controlled language](../theory_note_spec.md#controlled-language).

### Indexed families

Use `\ForLet{key}{indices}{declaration}` for a given family. A6 (Iterate sequence) is a single premise. Its group and member share the key `path`, so the label is A6 with no letter.

```tex
\begin{assumption}{Iterate sequence}{path}
  \ForLet{path}{i \in \mathbb{N}_{0}}{x_{i} \in X}
\end{assumption}
```

Only `x` goes in `introduces`. Include the dependencies of both the index domain and the type in `needs`. Bind `i` again in D7. Equivalent alternatives here are `\Let{path}{(x_i)_{i \in \mathbb{N}_0} \in X^{\mathbb{N}_0}}` and `\Let{path}{x \colon \mathbb{N}_0 \to X}`.

Choose the header that preserves the original range. Each line below is a separate example of a member inside a named group with the domains and types already in scope.

```tex
\ForLet{square}{i, j \in I}{a_{i,j} \in E}
\ForLet{pairs}{(i,j) \in J}{x_{i,j} \in X_{i,j}}
\ForLet{maps}{(\ell,n) \in M \times I}{A_n^\ell \colon X \to Y}
\ForLet{nested}{i \in I, j \in J_i, k \in K_{i,j}}{u_{i,j,k} \in U_{i,j,k}}
```

The first header ranges over $I\times I$. The second ranges only over pairs in $J$. In the last, $J_i$ may depend on $i$ and $K_{i,j}$ on both earlier indices. Show all bound indices on each declared family. The indices expire at the end of the entry. A quantified property of given data belongs in `\Suppose` and a pointwise formula defining notation in `\Define`. Keep a claim of pointwise existence in its original logical role. It supplies no named family.

The class inserts the comma before `let` and can break the line there. Use `\FormulaRows` in the declaration argument for a long type. Keep the header on one line. In proofs use `\ProofForLet[references]{indices}{declaration}` for local data, without an A number. Justify any choice of witnesses.

The checker accepts direct indices in subscripts, superscripts and argument lists. For a shifted or transformed index, declare the family over its actual domain and use the transformed index when applying it. Check separately that the type preserves the original range and carries no hidden hypothesis.

## One implication per clause

In [Theorem 2](theory_note_template.tex), both clauses need A1, A2, A4 and A6. Part (a) adds A8, including both the interval data and the bound. Part (b) adds A9. Each `(*)` links to the unnumbered **Premises** line in this theorem.

```tex
\begin{theorem}{Finite intervals and convergence}{iteration}
  \SharedPremises{space,map,fixed,path}
  \ResultPart{a}
  \Premises{*,window}
  \Conclusion[finite]{d(x_{k + N}, p) \le q^{N} d(x_{k}, p)
    + \frac{1 - q^{N}}{1 - q}\,\varepsilon}
  \ResultPart{b}
  \Premises{*,vanishing}
  \Conclusion[limit]{\lim_{i \to \infty} d(x_{i}, p) = 0}
\end{theorem}
```

- `\Premises` and `\Conclusion` form one `If …, then …` statement. The equation key in brackets is optional. Omit `\ResultPart` for a single claim. For several clauses, start at `a` and proceed in order. Full lists remain valid in each part.
- In either statement section, use `\SharedPremises{keys}` once before the first of two or more parts when this saves the reader work. Expand each part's A groups first and take the exact intersection. For example, if only A2(a) is shared, put `self` in the heading and cite `factor,rate` only in parts that also need A2(b,c). Keep both lists in declaration order.
- With a heading, start every list with `*`. Use `\Premises{*,extra}` for additional premises and `\Premises{*}` for **If** $(\ast)$, **then**. Each star points to this result's heading, including across pages. It cannot be cited in proofs or in another result. Without a heading, omit the star and list the full premises of each clause.
- Both commands print the group name after every A number. In supplementary Lemma 3, `\Premises{space,self}` gives **A1 (Metric data), A2(a) (Contractive map)**. The second link selects only A2(a). The title adds no other members. The same rule gives **A6 (Iterate sequence)** and **A9 (Vanishing errors)** for single members. Proofs use `\EntryRef` for number-only links.
- Use `\Then{formula}` alone in a result box only for a claim with no external premises. Both premise lists must be empty and the manifest must include `"unconditional": true`. In a proof, `Then` marks an inference whose justification must be clear.
- For (b), take $\eta>0$. By A9, choose $j$ such that $\delta_i\le (1-q)\eta/2$ for all $i\ge j$. For each $n\in\mathbb N_0$, the triple $(k,N,\varepsilon)=(j,n,(1-q)\eta/2)$ meets A8(a) and the bound gives A8(b). Now invoke (a).

## Reasons in proofs

In either proof division, put the reason and its immediate conclusion in one command. For example, after Step 3 has bounded $q^n$ between $0$ and $(1+n(1-q))^{-1}$, the last limit follows by squeezing.

```tex
\ProofBy{\EntryRef{factor}}{0 < 1 - q}
\ProofSince{0 < 1 - q}{\lim_{n \to \infty} (1 + n(1 - q))^{-1} = 0}
\ProofLine{Then}{\lim_{n \to \infty} q^{n} = 0}
```

The first line cites A2(b). The second uses the established positivity to evaluate the upper bound. The last combines that limit with the preceding bounds. The example PDF uses the shorter form in which the upper bound's limit is the immediate fact after `Since`.

- `\ProofSince{fact}{claim}` takes a single mathematical proposition as its first argument. Use logical brackets for a quantified or conditional fact, as in `\ProofSince{[\forall x \in X \colon d(x,x)=0]}{d(p,p)=0}`. Keep its variables local. A hypothesis that still needs to be discharged belongs in `\ProofLine{Suppose}{...}`.
- `\ProofBy{references}{claim}` takes one or more references separated by commas. For example, `\ProofBy{\StepRef{1}}{...}` cites Step 1 if that step belongs to the current clause. For a standard result use `\Basis` with its registered name, edition and locator and include the corresponding `\Book`. Check the hypotheses at this use.
- Use `\ProofByDisplay` or `\ProofSinceDisplay` with the same two arguments for a displayed conclusion. Use `\FormulaRows` in the second argument if it needs several rows. Connect claims supported by the same reason with an explicit logical connective. Use the target equation reference only as a complete conclusion. Leave punctuation to the class. Put each new inference in its own command.
- In older notes `\ProofLine[references]{Then}{claim}`, `\ProofDisplay[references]{claim}` and `\ProofAligned[references]{...}` print **By** before the cited references. With no references they print **Then**. Review every old chain before accepting this change. Split it wherever the reason changes.

## Commands

| Location | Syntax and use |
|---|---|
| Front matter | Put `\Source{key}{term}{notation}{source}{definition}{page}{first-entry}` in `sources`. Leave notation empty or enclose it in `\(...\)`. Use `--` for a page range. Follow the table with `\Book{source}{bibliographic data}`. Use `\Term{key}{complete predicate}` in a formula. Omit the table and its heading when there are no registered terms. |
| Parts | Use `\MainStatements`, optional `\SupplementaryResults`, `\Proofs`, `\MainProofs` and, if needed, `\SupplementaryProofs` in this order. Organize the first two parts with `\section{title}` and subordinate headings. |
| Entries | Use `\Let{key}{formula}` for given objects, `\Suppose{key}{formula}` for conditions on them and `\Define{key}{formula}` with `:=` for defined notation. The class supplies the final period. |
| Indexed data | Use `\ForLet{key}{indices}{declaration}` for one group member and `\ProofForLet[references]{indices}{declaration}` in a proof. |
| Assumptions | A group needs a short, nonempty name. Use `\begin{assumption}{short title}{group-key}` and `\end{assumption}`. In a singleton group, reuse the group key for `\Let`, `\ForLet` or `\Suppose`. Otherwise give each member a separate key. A `\Define` may appear between members, as in A2(a), D3, A2(b). |
| Results | The environments `theorem`, `corollary`, `proposition`, `lemma` and `counterexample` take `{short title}{result-key}`. Citing a whole group includes every A member. Cite individual keys for a subset. |
| Premises | An optional `\SharedPremises{keys}` supplies the local `(*) Premises` line. Each conditional part uses `\Premises{keys}` followed by `\Conclusion[equation-key]{formula}`. Include `*` first exactly when the heading is present. |
| Proofs | Use `\begin{noteproof}{result-key}` and `\end{noteproof}`. Match each statement clause with `\ProofPart{a}`, etc. The counter for `\Step` runs through the proof. The role in `\ProofLine[references]{role}{formula}` is `Let`, `Suppose`, `Define`, `Then` or `Case`. Local parameters take no A number. Use `\ProofDisplay[references]{formula}` or `\ProofAligned[references]{aligned content}` for displayed inferences. |
| Proof inferences | Use `\ProofSince{fact}{claim}` or `\ProofBy{references}{claim}` in a proof. See [Reasons in proofs](#reasons-in-proofs) for displays and direct inferences. |
| Justifications | Separate references with commas. Use `\EntryRef{entry}`, `\ResultRef{result}`, `\PartRef{result}{letter}`, `\StepRef{earlier-step-in-this-clause}` or `\Basis{short name}{source}{locator}`. Cite the specific clause of a multipart result. Use `\EqRef{equation-in-this-clause}` alone as a conclusion. |

## Multiline formulas

Keep one logical entry in one command. For an unlabelled formula on several rows, enclose the entire formula in `\FormulaRows{...}`. Separate the rows with `\\` at mathematical boundaries. For example, inside A8 you can set member (a) on two rows.

```tex
\Let{interval}{\FormulaRows{
  k, N \in \mathbb{N}_{0},\\
  \varepsilon \in [0, \infty)}}
```

- Use `\FormulaRows` in `\Let`, `\Suppose`, `\Define`, `\Then`, `\Conclusion`, `\ProofLine` and `\ProofDisplay`. Inline numbers and logical keywords share the first row's baseline. Continuations start under the first symbol. For a displayed conclusion, keep the equation number beside the whole block.
- Within a single entry, use `\ClauseBreak` in place of `\\` before a new subdivision that needs more separation. This changes only the gap. Independent conclusions still require separate `\ResultPart` commands. The class sets line spacing for statements and proofs, including extra clearance for indices. Do not set row heights or insert blank rows.
- The class adds one period after the last expression. If the formula ends in `cases`, the period follows the last branch. Keep `cases`, `pmatrix` and `bmatrix` inside their mathematical rows. Their internal alignment marks and breaks belong to that object.
- To migrate an outer `aligned` or `lgathered` block, replace the environment with `\FormulaRows` and remove outer alignment marks, manual indentation and the final period. For aligned proof calculations use `\ProofAligned` directly with `&` and `\\`. Never nest `\FormulaRows` or end it with a break.
- Each block must fit on a page. If a block is too long, separate independent entries or move derivations to the proof while preserving the original scope. Do not shrink text, force breaks in `\Premises` or repeat a logical marker to continue the same statement.

## Labelled formula parts

Use `\FormulaParts{shared prefix}{parts}` in place of `\FormulaRows` when one entry has labelled subdivisions. Use `{}` for an empty prefix as in D5. The following example assumes `X` and the real-valued function `f` on `X` are already given.

```tex
\Define{transforms}{\FormulaParts{\forall x \in X \colon}{
  \FormulaPart{a}{g(x) := f(x) + 1}
  \FormulaPart{b}{u(x) := f(x)^{2},\\
    v(x) := u(x) + 1,\\
    w(x) := v(x)^{2}}
  \FormulaPart{c}{\forall t \in \mathbb{R} \colon h(x,t) := t\,f(x)}}}
```

The prefix binds `x` in all three parts. Only (c) binds `t`. For an early end within a part, use paired logical brackets as in [Quantifiers and scope](../theory_note_spec.md#quantifiers-and-scope). Keep a shared existential witness in the prefix. Do not move its quantifier into each part. Separate independent results with `\ResultPart` and independent premises with their own assumption keys.

Start the parts at `a` and proceed in order. The class measures the widest marker, aligns the markers on the left, indents every continuation to the first symbol of its part and adds extra space between parts. It supplies the separating commas and final period. Use `\\` within a part. Do not enter the marker text or pad the rows. Cite the whole definition with `\EntryRef{transforms}` or link to (b) with `\EntryRef{transforms:b}`. A part uses the parent definition's prerequisites.

When upgrading, replace the fixed guide and class together. Check the formula again with all layout breaks removed. A new line or `\ClauseBreak` has no effect on binding. Explicit part labels and logical delimiters remain visible.

## Choosing a definition

Choose one approved edition per sense under the [reference rules](../REFERENCE_RULES.md). Copy the [term index](../theory_terms.tsv) location into the definition and printed-page fields of `\Source`. Omit only the initial `Definition` or `Definitions`, the page prefix and any PDF page annotation. Keep all qualifiers and internal wording. Write ranges with `--`. For example, Klenke's conditional expectation requires `{Klenke 2014}{8.11(i)--(ii) and Definition 8.13}{173}`. The example note uses

```tex
\Source{metric}{metric space}{\((X, d)\)}{Lebl 2026}{7.1.1}{255}{space}
```

A `\Book` entry may end with `\href{url}{Online text}` when the exact HTTPS link is registered for that edition in the [source index](../theory_sources.tsv). Escape the fragment marker as `\#` in LaTeX. The checker compares strings offline. The link in the sample opens [the metric axioms](https://www.jirka.org/ra/html/sec_metric.html#sec_metric-6).

The earlier source tuple `{Ziemer 2017}{3.24}{40--41}` is also valid with the corresponding bibliography entry. If neither edition is available, the [reference guide](../OPEN_REFERENCES.md#metric-axioms) shows the conditions you can state explicitly instead.

## Independent manifest

Trace dependencies from the mathematical statements and proofs. Maintain the manifest separately, in declaration order.

- `groups` lists every named group in order, including single members such as `{"key": "path", "members": ["path"]}`. Each A entry must occur in exactly one group. When definitions intervene, add `entries` in the exact order inside the box, including D entries. Maintain the group title only in the source.
- `entries` maps every A member and D entry to `introduces` and `needs`. Record the new free symbols for `Let` and `For …, let`, an empty list for `Suppose` and the new notation for `Define`. Record just the base symbol, for example `"\\delta"` in JSON for $\delta_i$. Bind the index separately. List all direct dependencies in `needs`.
- Each record in `clauses` has a unique `name`, such as `iteration:b`. For `references`, merge the heading keys and that part's additional keys in declaration order. Keep separately cited members separate. For `premises`, give the complete list of individual A members independently required by the clause. Neither list contains `*`. Trace dependencies through D entries without listing them as premises.

The example prints 11 A references (3 in Theorem 1, 4 shared and 1 per part in Theorem 2, 2 in Lemma 3) and 2 `(*)` links. Restoring each list and expanding its groups gives 6, 9, 8 and 2 member uses respectively, 25 in all. Lemma 3 requires no contraction constant.

The [checker](../check_note.py) checks syntax, symbol names, recorded dependencies, proof clauses and circular references. It checks the form of each `Since` fact and the targets of `By` references. Verify separately that each fact already holds and each cited result applies. Run `python -B check_proof_language.py template/theory_note_template.tex` to count proof inferences by their printed marker.

The checker tracks simple and tuple binders with `\in` or `\subseteq`, visible grouping brackets, basic set builders and labelled parts. It checks free symbols in statements against the manifest. Proof-local choices, general operator scope, equivalence on empty domains and shared witnesses across rewrites still require mathematical review. Add positive and negative tests before extending the grammar. Record any formal verification as part of the [final review](../theory_note_spec.md#final-review). The example has no Lean verification.

## Mathematical audit

Use the [worked report](audit_report.example.md) as a model. Deliver `audit_report.md` separately from the note, including when the review is incomplete. Replace all example evidence. Follow [Error and gap handling](../theory_note_spec.md#error-and-gap-handling).

1. Under `## Scope` identify the source and version, coverage and exclusions, and the exact Lean status. Under `Coverage` record the release check outcome or where it stopped. For a custom class, preamble or checker, list the differences, the checks performed, independent evidence and any remaining gaps. A project check cannot certify release compliance. Use the three bold labels in the example.
2. Under `## Clauses` use `### key [checked]` in manifest order. Include the printed location, premises and mathematical evidence. Use `[open]` for missing arguments, `[blocked]` for unverified dependencies and `[refuted]` for disproved claims. Account for any source clause missing from the note under Findings.
3. Under `## Findings` write `None.` only if no issue arose. Otherwise keep one numbered entry per issue, including repaired ones. Use the seven bold labels below. For `Affected` list comma-separated manifest keys for all direct and indirect uses. Write `none` only for a source issue with no corresponding clause or dependent in the note.

Use `proof gap` with `[open]` or `[resolved]`. Use `false claim` only with `[refuted]`. For `reconstruction error`, `invalid inference` and `ill-defined expression`, use `[open]` or `[resolved]`. Resolve a finding only after preserving the original claim and rechecking every affected use. If a corrected claim changes scope, keep the original finding and review the new claim separately.

The following **hypothetical** draft contains an invalid estimate. The counterexample defeats that step. The replacement proof still establishes the original limit.

```md
### F1 [resolved]

**Kind** invalid inference

**Location** Hypothetical draft, Theorem 2(b), Step 3.

**Claim** For $0\le q<1$, prove $q^n\to0$.

**Evidence** The draft asserts $q^n\le q/n$ for every positive integer $n$. At $q=3/4$ and $n=2$, $9/16>3/8$.

**Action** The reviewer replaces the estimate. Set $c_n=q^n(1+n(1-q))$. Then $c_0=1$ and $c_n-c_{n+1}=(n+1)q^n(1-q)^2\ge0$. Hence $0\le q^n\le 1/(1+n(1-q))\to0$.

**Affected** iteration:b

**Recheck** Step 4 needs only the limit. Its tail estimate follows with the original hypotheses. No other clause cites (b).
```

For final review pass `--audit audit_report.md`. The checker validates coverage, reported status and transitive uses through explicit result citations. Trace definitions, implicit uses and source-only dependencies by hand. A gap in `iteration:a` also affects `iteration:b` because (b) invokes (a). Omitting `--audit` runs the earlier source checks only.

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
python3 -B check_note.py template/theory_note_template.tex template/theory_note_template.json --audit template/audit_report.example.md --aux "$build/theory_note_template.aux"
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
python -B check_note.py "$src\$base.tex" "$src\$base.json" --audit "$src\audit_report.example.md" --aux "$build\$base.aux"
if ($LASTEXITCODE) { throw 'Static checks failed' }
Write-Output "$build\$base.pdf"
```

### Optional exports

For a single-file source, append `--export path/to/new-file.tex` to the checker command. The file must be new. Compile it in a separate directory without the class and compare the pages with the full edition. Continue editing the original source.

The export embeds the class and its complete [MIT notice](../LICENSE) as LaTeX code and comments, respectively. Keep the notice when sharing the exported source. If you distribute the class separately, include `LICENSE` with it. The [permission for your own notes](../README.md#your-notes-and-papers) covers the fixed guide and rendered layout.

For a requested statements-only edition or a regression check, run `pdflatex -no-shell-escape -jobname=short '\def\StatementsOnly{1}\input{theory_note_template.tex}'` in the isolated build directory. Repeat until stable. Check that it contains only the front matter and main statements with no dangling links to proofs.

## Regression checks

Run `python -B template/check_layout.py` from the repository root with pdfLaTeX and `pdfplumber` available. The layout tests compile temporary fixtures and a copy of the example with a longer assumption title. They check baselines, spacing, indents, punctuation, named premises, proof reasons and references. They compare printed A members, D entries and clause labels with both auxiliary page numbers and PDF destinations. They also check reciprocal clause links, `(*)` across pages and premise links with proofs on the same page. The standard source checks require only Python.

1. Run `python -B -m unittest -v`. Check that the negative cases cover missing clause labels, duplicate `If` lines, inherited assumptions, ungrouped or unnamed premises, incorrect group expansion, undeclared indices, self-reference, missing proofs, cycles and invalid sources. In a temporary copy, remove `\ResultPart{b}` and verify that LaTeX stops at the second `If`.
2. Inspect fonts, margins, headers, contents, bookmarks, parts and numbering in the PDF. Test repeated table headers, frame breaks, heading placement, the widest labels and long formulas. Check each [multiline formula](#multiline-formulas) for an isolated first row, ambiguous clause ownership or a floating or duplicate period. Check the clearance between subscripts and superscripts on consecutive lines. Rename a group once and check every reference after recompilation.
3. In a temporary copy narrow the text block and lengthen a group name. Keep each number with the first word, and the final word with `then`. Continuation lines must align with the first A label. Count a wrapped link once and verify each segment against its destination. Check groups, members, definitions, results, clauses, proofs, equations, sources and first uses.
4. Compare the full, standalone and statements-only editions. Preserve the [fixed guide](../theory_note_spec.md#fixed-reading-guide) exactly. Record the tested versions, builds and checks.

For older notes keep their corresponding manifests and labels. `check_premises.py` also accepts earlier interval and group manifests. See the header of `check_proof_language.py` for legacy `--metadata` fields. `check_reading_guide.py` can inspect several sources. Review every clause again after a migration.
