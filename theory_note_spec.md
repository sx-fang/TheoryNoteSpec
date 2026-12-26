# Specification for mathematical notes in English

A reader who stops at the end of **Main statements** must be able to apply every main result. They must know the data, quantifiers, assumptions, conclusions and permitted dependencies of each choice.

Use these rules to extract results from a paper or develop a note from a problem and its assumptions. Write in English using the [class](template/theorynote.cls) and [example](template/theory_note_template.tex). Start with the [quick start](README.md#quick-start).

## 1. Document structure

Start with the title, hierarchical contents, [fixed reading guide](#fixed-reading-guide), definition sources table where needed and bibliography. Titles, references, links and the guide supply no hypotheses.

1. **Main statements.** Choose the main results. Trace each clause through its premises and definitions to the data. Include only those results and everything needed to state and apply them. Declare objects before use. Nothing may depend on a later part or another document.
2. **Supplementary results.** Put independently useful lemmas, extensions, special cases, counterexamples and further bounds here, together with all data, assumptions, definitions, auxiliary results and implementation conventions specific to them. For example, a proposition giving an exact solution solely for supplementary counterexamples belongs here. Reuse earlier declarations only within scope. Apply the same statement rules in both parts. Omit this part and its proof heading if empty.
3. **Proofs.** Prove main results first, then supplementary results, in statement order, clause by clause. A main proof may invoke a supplementary result after checking its hypotheses and excluding cycles. Keep bounds, substitutions, constructions, generalizations, choices and notation used only in derivations in the proofs. Never promote a proof step to a lemma or a `Then` line in the statements.

## 2. Mathematical language

### Symbols and definitions

Declare or define each custom symbol once, before use. Preserve its meaning through the proofs. Distinguish fixed data, quantified variables, operator-bound variables and labels. Give each symbol a unique interpretation at every use. Check base symbols, subscripts, superscripts, accents, powers, inverses, inverse images, transposes, argument positions, function spaces and the structures operators require. For example, $U^\circ$ needs an ambient topology and $\nabla f(x) := Df(x)^\top$ needs a definition of $D$.

Introduce shared data just before first use. Place each definition as close as possible to its first mathematical use, even in an assumption or another definition. Move it past unrelated material while preserving dependencies, scope and necessary grouping. You may group standard notation introduced together. Always specify data, domain restrictions and boundary conventions.

Use $:=$ for definitions and $=$ for assertions. Specify each map's domain, codomain and parameter dependence. Give all branches of a recursive or piecewise definition together. Check coverage, agreement on overlaps, initial values, empty index sets and zeroth powers. Obtain special cases by substitution. Extend only to uncovered cases and prove compatibility.

**Well-definedness.** Notation supplies no hypotheses. At each direct or indirect use of a definition, substitute the actual arguments. Repeat across clauses and parameter domains. Check domains, endpoints, existence, uniqueness, invertibility, measurability, integrability, differentiability and convergence as applicable. Exclude undefined extended-real operations. Limits defining objects must exist uniquely. Specify differentiation variables, fixed parameters and where each derivative exists. Prove required properties from active premises and earlier results before relying on them, with nontrivial arguments in the proof. Never assume the property being investigated or use a conclusion to justify its own meaning.

**Notation.** Use `\colon` and `\to` for maps, braces for set builders and standard commands for named operators. Brace multi-character indices, accent arguments and each argument of multi-argument commands. Use slashes for simple inline fractions. Parenthesize compound numerators and denominators and respect conventional grouping. In the source put spaces after argument commas and around binary operations and relations.

### Probability

Identify the measure in every probabilistic assertion and proof. At first use specify the class of $X$, sample space, integration variable, sample value and measure, e.g. for fixed $\theta$ on $(\Omega,\mathcal F,\mathbb P_\theta)$,

$$
\mathbb E[X] := \int_\Omega X(\omega)\,\mathbb P_\theta(\mathrm d\omega).
$$

Write $\mathbb E[\cdot]$ and $\mathbb E[Y\mid\mathcal G]$ without subscripts. Compare unconditional expectations under different measures by explicit integrals. Check nonnegative extended values, integrable signed variables and vectors separately. Specify conditioning information, integrability and any required version. Conclusions must be invariant under changes of an unspecified version. Integrability at finitely many indices does not establish it for the full sequence. When $m := \mathbb E[X]$ requires $\mathbb E[|X|] < \infty$, prove integrability, for example from a finite second moment on a probability space. Measurability alone does not suffice.

### Quantifiers and scope

Bind every parameter and index by declaration, quantifier or operator. Specify index sets for finite families and sequences. Start pointwise claims and definitions with $\forall n\in I\colon$ and existence claims with $\exists n\in I\colon$. Never append ranges. Retain sum and integral binders. Specify limit direction and mode, and the measure and parameter dependence of exceptional sets for almost-everywhere claims.

Read prefixes left to right. Earlier variables may occur in later domains. Each scope runs from the colon to the end of the innermost entry, clause, logical group or set predicate. Commas, connectives and layout never close a scope. Use paired logical brackets to close it early. For empty $X$, $[\forall x\in X\colon P(x)]\land Q$ reduces to $Q$, whereas $\forall x\in X\colon P(x)\land Q$ is true.

Use explicit connectives whenever juxtaposition could obscure the logic. Restrict by $\forall x\in\{y\in X\mid P(y)\}\colon Q(x)$ or $\forall x\in X\colon P(x)\Longrightarrow Q(x)$. Commas cannot restrict domains and definitions cannot serve as antecedents. Bind variables separately in independent definitions. Replace a formula by a set construction or inclusion only after checking equivalence, definedness, full scope and empty domains. Preserve quantifier order and witness dependencies.

Within a joint conclusion, prefer [labelled parts](template/README.md#labelled-formula-parts) for conjuncts with different mathematical roles or local quantifiers. A common prefix governs all parts. Keep shared witnesses under one existential quantifier. Bind only the necessary local variables in each part. Their scope ends there at the latest. Preserve quantifier order, witness dependencies and equivalence even on empty domains.

### Controlled language

In both statement parts use only mathematical symbols, standard operators, [senses marked `term`](theory_terms.tsv), the [statement markers](#3-mathematical-statements) and the fixed constructions here. Apply this to visible macro expansions, inline and displayed mathematics, `\text{}`, tables and footnotes. Follow the [reference rules](REFERENCE_RULES.md) for terminology, sources, citations and [draft exceptions](REFERENCE_RULES.md#new-senses-and-approval). Express unapproved or `formula-only` senses symbolically in final notes.

Use `be` after `Let` or `For …, let` with a named type, e.g. `Let` $(X, d)$ `be a metric space`, or `X\ \text{be a set}` for a bare set. In assertions, including quantified predicates and set builders, use `is a/an …` or `are …` for types and `is …` or `are …` for properties. A tuple is singular. Each member of a plural subject must meet the same criterion. Express relations by formulas. Use $\exists!$, $\neg$ and $\Longleftrightarrow$ for unique existence, negation and equivalence. Never use `Assume`.

Reserve `Assumption` with a short noun phrase for declarations, box headings and automatic references. Titles, contents and bookmarks identify topics only. Exclude assertions, formulas, quantifiers, explanations, examples and implicit conditions there. Limit bibliography text to identification and location. Never hide prose in formatting, headings, captions or abbreviations. Only the fixed guide is exempt.

Give precise data, hypotheses, ranges, quantifiers, constants and reasons. Expressions such as `suitable`, `sufficiently small`, `regular enough`, `as above`, `under the same assumptions`, `similarly` and `etc.` cannot replace them. When a small parameter need only exist, specify positivity, interval of validity, dependencies and quantifier order. Distinguish pointwise from uniform, universal from existential, optimal value from optimizer and fixed-point uniqueness for a selected map from uniqueness of all equilibria.

## 3. Mathematical statements

### Declarations and groups

Give each entry one top-level role. Keep branches, recursion and continuations of a definition under one marker. Start a new entry for an independent claim.

| Marker | Use |
|---|---|
| `Let` | Name new data first, then specify types, domains, ranges and dependencies. A typed tuple may be declared together. |
| `For …, let` | Bind indices first, then give the indexed family and its type as one A member. |
| `Suppose` | Impose a condition on objects in scope. Quantifiers may bind local variables. Exclude claims awaiting proof. |
| `Define` | Introduce notation with $:=$ from available objects. Include only conditions internal to the definition. |

**Indexed data.** Prefer `For …, let` for multiple indices or dependent types. Each index binds in later domains and throughout the declaration, never in its own domain or the next entry. Show every bound index on each family. Only the family remains in scope. Preserve the original range, even if empty. Distinguish $i,j\in I$ (all of $I\times I$), $(i,j)\in J$ (pairs in $J$) and $i\in I,\ j\in J_i$ ([dependent domains](template/README.md#indexed-families)).

A common type also permits `Let` $(x_i)_{i\in I}\in X^I$ or `Let` $x\colon I\to X$. Reserve `For` for the complete construction. Never put a quantifier directly after `Let`. Use `Suppose` for quantified conditions and `Define` for pointwise definitions. Pointwise existence $\forall i\in I\colon\exists x\in X_i\colon P(i,x)$ supplies no named family. Never replace it with given choices.

**Groups.** In both statement parts put each `Let`, `For …, let` and `Suppose` in exactly one named assumption group before use. Both data and hypotheses count as premises. Group by object, scope and use. Membership declares a new object but constrains an existing one. Separate extra conditions such as nonemptiness from types. Never hide an independent condition in a narrower type or group unrelated conditions to shorten references.

Give each group a short descriptive title, one box and one A number. A singleton uses that number alone. Multiple members take one level of letters. Only necessary definitions may intervene, each with its own D number and no change to lettering. Never nest assumption and result boxes.

### Premises of each clause

**One implication per clause.** Label independent implications separately. In a conditional clause put the premises after `If` and the conclusion after `then`. Never put `If` before the first part or repeat it within a clause. Adjacent clauses inherit no assumptions, local variables, witnesses or conclusions. Joint conclusions may share one implication. Make grouping, quantifiers and directions explicit, including nested implications. Distinguish $\Longrightarrow$, $\Longleftarrow$ and $\Longleftrightarrow$. In a result, use standalone `Then` only with no external premises and record this in the manifest.

**Full premises.** For each clause $i$, determine independently the set $P_i$ of required A members, including data and indirect dependencies through definitions. Preserve objects, arguments, domains, quantifiers, witness dependencies, internal logic and alternatives. Split clauses carrying extraneous conditions.

List only A groups or members in declaration order. Cite a whole group only if that list requires all its members. Otherwise cite precisely the required members. Exclude D entries, equation numbers, future constructions, proved properties and redundant or unrelated conditions. Never add an unrelated condition just to introduce a symbol.

**Shared premises.** For $m\ge 2$ parts, expand all groups before computing the common premises and the remainder for each $i\in\{1,\ldots,m\}$.

$$
P_{\ast} := \bigcap_{i=1}^{m}P_i,\qquad
P_i' := P_i\setminus P_{\ast},\qquad
P_i = P_{\ast}\mathbin{\dot\cup}P_i'.
$$

You may always retain full premise lists. Share only if $P_{\ast}\ne\varnothing$ and sharing saves the reader work. In that case give exactly $P_{\ast}$ in one unnumbered `(*) Premises` immediately before (a). It creates no binding or hypothesis. Never extract a local binder or one branch of an alternative.

When sharing, start each part with `If (*)` followed by exactly $P_i'$, or `If (*), then` for empty $P_i'$. Each `(*)` refers only to that result's list. Link it even across pages. Restore each implication by merging in declaration order. [Theorem 2](template/README.md#one-implication-per-clause) illustrates the construction.

Show the number and group name for every A reference in every premise list. Maintain each group name in one place. Link a member reference only to that member. In proofs cite A entries directly by number alone.

## 4. Proofs

Match statement keys, order and clause labels. Link each result title and proof heading reciprocally, likewise the clause labels. Start from the clause's full restored premises and finish with its exact conclusion or equation reference. Share arguments only where all hypotheses hold. When invoking another clause, give the substitution and verify every premise of the entire implication. Derive any implied conditions in the proof.

### Reasons for inferences

Give each inference its own reason. Reserve `Since` and `By` for proofs. Each governs only the immediately following conclusion. Never append `then` or carry the reason forward. Split nontrivial inferences with different justifications, including a change of theorem or construction of a common exceptional set.

- `Since` $P$, $Q$. Give the single fact $P$ supporting $Q$, already established or immediate from the active premises. Verify it independently of $Q$. Bracket a quantified or conditional reason, keep its binders local and join necessary conditions with explicit connectives.
- `By` reference, $Q$. Cite an active A group or member, applicable D entry, result or specific clause, earlier step of this clause or [registered result](REFERENCE_RULES.md#results-and-models). Combine references only for joint support. For an earlier numbered equation cite the establishing result or clause. A target equation may identify the conclusion but cannot justify it.
- `Then` $Q$. Give a direct consequence of preceding work. Keep clear substitutions, elementary calculations and equality chains together.

Use paired brackets for nested implications. Never compress separate inferences into ungrouped implication chains. Wrapping has no logical effect.

### Scope and applicability

Use formulas throughout. Apply the term rules and exclude prose from formulas, titles, citations and tables. Use `Let` and `For …, let` for local data and `Define` for local notation, without A or D numbers. Justify witness choices and preserve dependencies. Introduce temporary hypotheses with `Suppose` and discharge them. Use `Case` for exhaustive branches. Number `Step` entries consecutively from 1 within each proof.

**Equation references.** Expand a cited equation to every formula under its number. Preserve internal quantifiers and show substitutions. Bind free variables, verify applicability and specify the new logical role. External assumptions, quantifiers and conventions do not travel with the number. Split a display before citing only part. Number the entire implication to cite it as such.

Trace each nontrivial reason to its premises without cycles, including applications and auxiliary derivations. Check hypotheses at every use, particularly exchanges of limits, expectations, sums, integrals and differentiation. Handle zero factors, infinities, endpoints and exceptional sets.

## 5. Mathematical review

### Simplifying statements

Align objects, notation and domains. For each original clause with premises $H$ and conclusion $C$, test a proposed replacement $H',C'$ under the original quantifiers, parameter dependencies, witnesses and constraints on constants.

$$
H \Longrightarrow H', \qquad H' \Longrightarrow C', \qquad
H \land C' \Longrightarrow C .
$$

Show that the new hypotheses are no stronger. Prove the replacement. Give an explicit substitution or argument recovering the original conclusion without citing it. For equivalence, repeat the checks with the two formulations exchanged. Use only the premises each clause needs. Never borrow another clause's extra assumptions. If any check fails, follow [error and gap handling](#error-and-gap-handling) before replacement.

**Concision.** Compare formulations in the same application. Reduce what readers must identify, check and look up while preserving all mathematical content. Fewer pages, labels or references alone do not establish simplification.

- **Results.** Test what independent use disappears upon removal. Merge only where one result covers the other on its original domain. Retain uncovered cases and hypotheses.
- **Assumptions.** Expand groups. Try removing or weakening each condition. Move derivable conditions into the proof. Compare displayed references and expanded conditions separately.
- **Definitions.** Trace back to data. Compare distinct definition counts and longest chains. Eliminate aliases. Expand one-use notation unless this obscures scope or repeats a long expression.
- **Estimates.** Seek cancellation before absolute values, suprema or separate estimates. When eliminating parameters, check domains, endpoints and attainment. For identical inputs never increase upper bounds or decrease lower bounds.

Recheck every affected clause after changes in formulation or order. Record where each original result went and why it is preserved.

### Error and gap handling

A proof gap leaves the claim undecided by that proof. Compare the disputed step, definitions, earlier results and cited hypotheses with the original. Distinguish source claims, reconstruction changes and reviewer contributions. Record any inability to check the source.

For each affected proof of $H\Longrightarrow C$, locate the first unsupported step $P\Longrightarrow Q$. Include every premise in scope at that step in $P$. Record exact formulas and locations in the [audit report](template/README.md#mathematical-audit). Keep diagnostic prose out of the note.

| Finding | Action |
|---|---|
| Reconstruction error | Identify the altered symbol, quantifier, premise or inference. Restore the source meaning and recheck before attributing fault. |
| Repaired proof gap | Supply the missing derivation under the original hypotheses. Identify it in the report and verify full scope. |
| Open proof gap | Specify the remaining claim and failed attempts. Leave it open. Failure to prove gives no counterexample. |
| Invalid inference | Establish $P\land\neg Q$ in one case or otherwise disprove the step. Seek an independent proof of $H\Longrightarrow C$. |
| False claim | Disprove the original implication, e.g. verify all hypotheses and $H\land\neg C$ in one admissible case. Keep it refuted even after correction. |
| Ill-defined expression | Identify the use and missing condition. Prove it for those arguments before use or report the obstruction. Undefinedness alone does not imply $\neg C$. |

Repair the proof first. Preserve hypotheses, quantifiers, domain, constants and conclusion. If any of these change, compare both statements side by side, identify losses of scope and prove the replacement separately or mark it unproved. Never present a correction as the original or silently drop a failed clause.

Follow direct and indirect uses through definitions, steps and cited clauses. Block dependent arguments until rechecked or proved independently. Retain findings and evidence for reopening or clearing each dependency. Continue independent checks.

Never present unsupported steps as proved with `Then`, `Since` or `By`. Open, blocked or refuted claims prevent acceptance of the original extraction. If a faithful full note is impossible, deliver the report and identify verified work as partial. List every omitted clause and its status even if compilation fails.

## 6. Delivery and review

Deliver the full note and a separate `audit_report.md` by default. Review statements in the full note. Produce a statements-only edition only on request. Before migration record the source version. Preserve drafts and reviews with their original specification and use the matching historical checker for frozen drafts.

Use the [documented commands](template/README.md#commands) and stable keys linking to exact entries and clauses. Leave style, spacing and numbering to the class. Preserve its hierarchy. Never add or rename numbering sequences, change prefixes or reset counters. Assumption groups (A) and definitions (D) share one counter. Statement-level `Let` and `For …, let` take their group's A label, never a separate L sequence.

### Final review

Review each main result backwards without its proof. Independently trace the premises through its proof. Maintain an independently derived [manifest](template/README.md#independent-manifest). In the [audit report](template/README.md#mathematical-audit) cover every main and supplementary clause, even without findings. Give evidence, unresolved issues and the first unproved assertion where applicable. Use existing manifest entries and checker output as evidence where sufficient. Give derivations for mathematical implications.

- **Independence.** Using only main statements, recover arbitrary data, witnesses, permitted dependencies and each conclusion's scope. Identify a main clause needing each main A member and D entry directly or indirectly. Record original cases, constants, shared witnesses and new locations.
- **Scope.** Remove line breaks, indentation and extra spacing. Every logical structure and quantifier scope must remain unique. Recombine split conclusions under shared prefixes and compare with the original, including empty domains and witness dependencies.
- **Symbols.** In both statement parts record introductions, each defined symbol's first use, free and bound occurrences, domains and dependencies. Trace definitions, clauses and formulas to premises. Check indices, fixed parameters, integration variables, endpoints, self-reference, out-of-domain calls and cycles.
- **Premises.** Check unique group membership and displayed names. Expand groups and `(*)`. Compare each restored clause with independently derived premises and proof uses. Check exact intersections, omissions, redundancy, leakage and duplicate `If` lines. Count printed A references, star links and expanded member uses separately. Hide other clauses and check clarity across pages.
- **Proofs.** Verify each `Since` fact independently, confirm each `By` reference applies and check every `Then` is immediate. Check inference directions, discharge of local assumptions, exact conclusions and reciprocal links for each clause. Supplementary citations must introduce no unlisted premises.
- **Sources.** Check senses, numbers, subclauses, scope, first uses, row order and links against indices and actual sources. Record pending items in drafts and approvals at release. Check the literal and rendered guide.
- **PDF.** [Compile to stable references](template/README.md#build-and-check). Match A/D labels and references to manifest order and groups. Inspect every page, section, range, contents entry, bookmark, formula, break, number, visible premise and link target. Ensure clear entry boundaries, keyword scope and clause ownership. Exclude overflow, missing labels and ambiguous wraps. Breaks and punctuation must preserve meaning. Compare any requested short edition clause by clause. Keep only front matter and main statements without dangling proof links.
- **Lean.** For each Lean claim give the declaration, hypotheses, quantifiers, objects, extended values and conclusion. Record input versions, actual build, placeholders and axiom audit. Separate machine-checked results, assumed facts and paper arguments. Say when Lean was not run. Never transfer verification across versions.

Run this release's [checker](check_note.py) with the manifest, `--audit` for the report and `--aux` for the final build's `.aux` file. It checks encoded syntax, structure and dependencies only. It cannot establish general well-definedness, weakest assumptions or proof validity. After changing the class, macros, checker or supported syntax, run [template regression checks](template/README.md#regression-checks). Add passing and failing examples before accepting new syntax or layouts.

## Fixed reading guide

Insert the following block exactly once after the contents. Follow it with the definition table, bibliography entries and main statements in that order. Omit the table if there are no named terms. A proof may still need a bibliography entry. Normalize line endings to LF and ignore only blank lines at the two ends. Never reorder, extend, abbreviate or import the block through another file or macro. Its symbols illustrate syntax and declare no objects for the note.

The verbatim requirement applies to notes checked against this version. Changes to the project's common text require explicit approval. See [licensing](README.md#licensing) for permissions to adapt the specification and publish your own notes.

```latex
\medskip
\section*{How to read this note}
\noindent Named assumption groups (A) and definitions (D) share a counter. Full notes link result titles to proofs.
\par\medskip
\begingroup
\renewcommand{\arraystretch}{1.15}
\noindent\begin{tabular}{@{}p{7.5em}@{\hspace{1em}}p{\dimexpr\linewidth-8.5em\relax}@{}}
    \makebox[1.3em][l]{\textbf{A}}\textbf{Let} & This entry declares given objects and their types or ranges.\\
    \makebox[1.3em][l]{\textbf{A}}\textbf{For \ldots, let} & For \((i,j)\in J\), let \(x_{i,j}\in X_{i,j}\). The family is given. The indices \(i,j\) are local.\\
    \makebox[1.3em][l]{\textbf{A}}\textbf{Suppose} & This entry imposes a condition on objects already in scope.\\
    \makebox[1.3em][l]{\textbf{D}}\textbf{Define} & This entry defines notation. Its conditions must hold at every use.\\
    \((\ast)\) \textbf{Premises} & After \textbf{If}, \((\ast)\) stands for this result's shared list. Extra premises apply only to that part.\\
    \textbf{In proofs} & \textbf{Since} gives a known fact. \textbf{By} cites a reference. \textbf{Then} marks a direct inference.\\[3pt]
    \(u := v,\quad u = v\) & The first expression defines \(u\) in terms of \(v\). The second asserts equality.\\
    \(f \colon X \to Y\) & The colon introduces the domain \(X\) and codomain \(Y\) of the map \(f\).\\
    \((x_i)_{i\in I} \in X^I\) & \(X^I\) is the set of maps from \(I\) to \(X\). The family \(x\) has values \(x_i=x(i)\).\\
    \(\{x \in X \mid P(x)\}\) & The set of all \(x\) in \(X\) such that \(P(x)\) holds.\\
    \textbf{Quantifiers} & \(\forall x \in X\)~for every \(x\) in \(X\)\qquad \(\exists x \in X\)~for at least one \(x\) in \(X\)\\
    \textbf{Connectives} & \(\land\)~and\qquad \(\lor\)~or (possibly both)\qquad \(\neg\)~not\qquad \(\Longrightarrow\)~implies\qquad \(\Longleftrightarrow\)~if and only if\\
\end{tabular}\par
\endgroup
\medskip
\noindent Read quantifiers from left to right. The choice of \(y\) in \(\forall x \in X \colon \exists y \in Y \colon R(x, y)\) may depend on \(x\).
\par\noindent A quantifier extends from its colon to the end of the innermost entry, part, logical group or set predicate.
Commas, connectives and layout do not end its scope.
In \([\forall x \in X \colon P(x)] \land Q\), \(Q\) lies outside it.
\par\noindent A shared quantifier prefix binds all parts to the same variables and witnesses. Each part's binders stay local.
\par

\medskip
```
