# Specification for mathematical notes in English

A reader who stops at the end of **Main statements** must be able to apply each main result. They must know what is given, what is quantified, which assumptions apply, what follows and which choices may depend on earlier ones.

Use this specification to extract results from an existing paper or to develop a note from a problem and its assumptions. Write in English using the [document class](template/theorynote.cls) and the [example](template/theory_note_template.tex). Start with the [quick start](README.md#quick-start).

Deliver the full note and a separate `audit_report.md` by default. Review the statements within the full note. Produce a separate statements-only edition only on request. Preserve earlier drafts and their review records with the version of the specification they used. Record the source version before migrating a note.

## Structure

Start with the title, a hierarchical table of contents, the [fixed reading guide](#fixed-reading-guide), the table of definition sources when needed and the corresponding bibliography. Then use the following order.

| Part | What belongs here | What the reader may assume |
|---|---|---|
| Main statements | Main results and all the data, assumptions and definitions needed to use them | Declare every object here before use. No statement may depend on material supplied only in a later part or another document. |
| Supplementary results | Independently useful lemmas, extensions, special cases, counterexamples, additional bounds and any data or implementation conventions specific to them | Reuse earlier declarations only within their scope. Apply the same rules for language, notation and premises as in the main part. Omit this part and its proof heading if empty. |
| Proofs | Prove the main results first and supplementary results second, in statement order and clause by clause | A main proof may cite a supplementary result after checking its hypotheses and excluding circular dependencies. |

Keep intermediate bounds, substitutions, constructions and notation used only in derivations in the proofs. Do not turn a proof step into a separate lemma or a `Then` line to keep it in the statements. Titles, references, links and the reading guide provide no mathematical hypotheses.

## Simplifying statements

Align the old and new notation, objects and domains. For each original clause with hypotheses $H$ and conclusion $C$, check the proposed replacement $H',C'$ under the original quantifiers, parameter dependencies, witness choices and requirements on constants.

$$
H \Longrightarrow H', \qquad H' \Longrightarrow C', \qquad
H \land C' \Longrightarrow C .
$$

The first implication rules out stronger hypotheses. The second needs a proof. For the third, exhibit the substitution or argument that recovers the original claim without citing it. If claiming equivalence, prove the reverse implications too. Check each clause under the hypotheses it actually needs. Never borrow another clause's extra assumptions.

If a check fails, follow [Error and gap handling](#error-and-gap-handling) before replacing the original statement.

### Review for concision

Compare formulations in the same application. Minimize what the reader must identify, check and look up while preserving all mathematical content.

| Item | Test |
|---|---|
| Results | Remove a result provisionally. What independent use disappears? Combine results only where one covers the other on its original domain. Keep uncovered cases and their hypotheses. |
| Assumptions | Expand every group and try removing or weakening each condition. Move derivable conditions into the proof. Count displayed references and expanded conditions separately. |
| Definitions | Trace definitions back to the data. Compare the number of distinct definitions and the longest chain. Eliminate aliases. Expand one-use notation unless doing so obscures scope or repeats a long expression. |
| Estimates | Look for cancellation before taking absolute values or suprema or estimating terms separately. Check domains, endpoints and attainment when eliminating auxiliary parameters. With the same inputs, an upper bound may not increase and a lower bound may not decrease. |
| Order | Declare shared data just before the first result that needs them. Defer later material. Keep proof-specific generalizations and choices in the proof. Recheck all affected clauses. |

Record where each original result went and why the change preserves it. Fewer pages, labels or references alone do not establish a simplification.

## Error and gap handling

**A gap in a proof leaves the claim undecided by that proof.** Compare the disputed step with the original version, including surrounding definitions, earlier results and cited hypotheses. Separate what the source states, what the reconstruction changed and what the reviewer supplies. If the source cannot be checked, record that limitation.

For a clause $H\Longrightarrow C$, locate the first unsupported inference $P\Longrightarrow Q$ in each affected argument. Include every premise in scope at that step in $P$. Record the exact formulas and locations in [the audit report](template/README.md#mathematical-audit). Keep diagnostic prose out of the note.

| Finding | Required action |
|---|---|
| Reconstruction error | Identify the changed symbol, quantifier, premise or inference. Restore the source meaning and rerun the checks before attributing a fault to the paper. |
| Repaired proof gap | Supply the missing derivation under the original hypotheses. Mark the added argument in the report and verify that the clause retains its full scope. |
| Open proof gap | State exactly what remains to be proved and which attempts failed. Leave the clause open. Failure to find a proof gives no counterexample. |
| Invalid inference | Exhibit a case satisfying $P\land\neg Q$ or another rigorous disproof of the step. Seek an independent proof of $H\Longrightarrow C$. |
| False claim | Disprove the original implication, for example by checking every hypothesis and showing $H\land\neg C$ in one admissible case. Record the original as refuted even if a corrected result is true. |
| Ill-defined expression | Identify the failing use and the missing condition. Prove it for those arguments before use or report the obstruction. An undefined expression alone does not establish $\neg C$. |

**Repair the proof first.** Preserve the original hypotheses, quantifiers, domain, constants and conclusion. If a repair changes any of them, give the original and proposed statements side by side, identify the loss of scope and prove the replacement separately or label it unproved. Never pass off a corrected result as the original or silently drop a failed clause.

**Trace the consequences.** Follow uses through definitions, intermediate steps and cited clauses, including indirect uses. Mark dependent arguments blocked until rechecked or proved independently. Retain the finding and the evidence for reopening or clearing each dependency. Continue checking independent clauses.

**Report unfinished work.** Never use `Then`, `Since` or `By` to present an unsupported inference as proved. If a faithful full note is impossible, deliver the report and identify the verified portion as partial. List every omitted clause and its status even if the note cannot compile. An open, blocked or refuted claim precludes accepting the original extraction.

## Writing rules

### 1. Symbols and definitions

- Every symbol in a main conclusion must have a unique interpretation by the time the reader reaches it. Check the base symbol, subscripts, superscripts, accents, powers, inverse images, transposes, argument positions, function spaces and the structures required by operators. Distinguish fixed data, quantified variables, dummy variables bound by operators and plain labels. For example, $U^\circ$ requires an ambient topology, and $\nabla f(x) := Df(x)^\top$ requires a definition of $D$.
- Declare or define each custom symbol once, before first use, and keep its meaning throughout the note, including proofs. Use $:=$ to define and $=$ to assert equality. Give the domain, codomain and parameter dependence of each map.
- Give all branches of a piecewise or recursive definition together. Check coverage, agreement on overlaps, initial values, empty index sets and zeroth powers. Obtain special cases by substitution. Extend definitions only to previously uncovered cases and prove compatibility.
- You may group standard notation introduced at the same stage. Familiarity does not excuse missing data, domain restrictions or boundary conventions. Apply Rule 6 to standard terminology and notation.
- A definition by a limit requires existence and a unique value at every use. For a derivative, specify the variable, the fixed parameters and where it exists. Prove any promised existence, uniqueness or invertibility before using the object it supplies. Do not assume the property under investigation.

### 2. Notation

- Use `\colon` and `\to` for maps. Give the index set of a sequence, as in $(s_i)_{i\in\mathbb N_0}$. Use braces for set builders and standard commands for named operators. Brace multi-character indices, arguments of accents and each argument of a multi-argument command. Use a slash for simple inline fractions and parenthesize compound numerators and denominators. In the source, put spaces after argument commas and around binary operations and relations. Use parentheses where grouping or standard notation requires them.
- Identify the measure in every probabilistic assertion and proof. Write $\mathbb E[\cdot]$ and $\mathbb E[Y\mid\mathcal G]$ without subscripts. At first use give the sample space, integration variable, value at each sample point and measure. For example, given $(\Omega,\mathcal F,\mathbb P_\theta)$ and fixed $\theta$, specify the class of $X$ and write $\mathbb E[X] := \int_\Omega X(\omega)\,\mathbb P_\theta(\mathrm d\omega)$. Use explicit integrals when comparing unconditional expectations under different measures.
- Check nonnegative extended values, integrable signed variables and vectors separately. State the conditioning information, integrability and any required version. A conclusion must be invariant under changes of an unspecified version. Integrability at finitely many indices does not establish integrability for the full sequence.

### 3. Quantifiers and scope

Bind each parameter and index by a declaration, a quantifier or an operator. In a `For …, let` declaration each index binds in later domains and throughout the declaration, never in its own domain or the next entry. Start pointwise statements and definitions with $\forall n\in I \colon$ and existence claims with $\exists n\in I \colon$. Do not append ranges after a claim. Keep the binding syntax of sums and integrals. Specify index sets for finite families and infinite sequences. For limits, state the direction and mode of convergence. For almost-everywhere claims, identify the measure and all parameters on which the exceptional set may depend.

Read a quantifier prefix from left to right. Earlier variables may occur in later domains. The body after the quantifier colon extends to the end of the innermost enclosing entry, clause, logical group or set predicate. A prefix above explicitly labelled parts governs them all. A quantifier inside one part ends there at the latest. Commas, whitespace, line breaks, indentation and logical connectives never close a scope.

Use paired logical brackets to end a local scope early. In $[\forall x\in X\colon P(x)]\land Q$, the condition $Q$ stands outside the quantifier. In $\forall x\in X\colon P(x)\land Q$, it lies inside. For empty $X$ the first formula reduces to $Q$ and the second is true. Use explicit connectives whenever juxtaposition could obscure the logic.

Simplify by an equivalent set inclusion or set construction only after checking definedness, empty domains and the full original scope. Preserve quantifier order and witness dependencies. Keep a shared witness under one existential quantifier across all relevant parts. Give independent definitions separate local scopes. A variable bound in one definition cannot carry over to another. Keep definitions distinct from conclusions under Rule 4.

For a restriction use $\forall x \in \{y\in X\mid P(y)\}\colon Q(x)$ or $\forall x\in X\colon P(x)\Longrightarrow Q(x)$. A comma cannot stand for a logical restriction. A definition cannot serve as the antecedent of an implication.

### 4. Logical roles

Give each entry a single top-level role. Branches, recursion and line breaks within one definition share its marker. Start a new entry for an independent claim.

| Visible form | Role | Requirement |
|---|---|---|
| `Let` | Given data (A) | Name the new objects first. Specify their types, domains, ranges and parameter dependencies. A typed tuple may be declared together. |
| `For …, let` | Given indexed data (A) | Bind the indices first, then declare the family with its type at those indices. The family occupies one member of an A group. |
| `Suppose` | Hypothesis (A) | Impose a condition on objects already in scope. Quantifiers may bind local variables. Exclude claims still to be proved. |
| `Define` | Defined notation (D) | Use $:=$ to specify new notation in terms of available objects. Include only conditions internal to that definition. |
| `(*) Premises` | Optional list within a result | List the existing A entries shared by all parts. This heading creates no hypothesis, binding or number. The marker `(*)` refers to this list only within that result. |
| `If …, then …` | Conditional conclusion | State sufficient conditions in the same clause as their conclusion. Use $\Longrightarrow$, $\Longleftarrow$ and $\Longleftrightarrow$ to distinguish the two directions and equivalence. |
| `Then` | Unconditional result or direct inference | In a result box, use it alone only if there are no external premises and record that fact in the manifest. In a proof, use it for an immediate consequence. |
| `Since` $P$, $Q$ | Proof only | State an established mathematical fact $P$ and the one conclusion $Q$ it supports. |
| `By` reference, $Q$ | Proof only | Cite the precise basis for $Q$. See [Rule 11](#11-proofs-and-justifications). |

In main statements and supplementary results, place every `Let`, `For …, let` and `Suppose` entry in exactly one named assumption group before first use. Both data and hypotheses count as premises. For example, `Let` $p\in X$ and `Suppose` $T(p)=p$ are separate members of one group. The same membership formula is a hypothesis if $p$ is already given. Keep extra conditions such as nonemptiness separate from types. Never hide an independent condition in a narrower type.

Prefer `For …, let` for a given family with several indices or an index-dependent type. After `For` $(i,j)\in J$, `let` $x_{i,j}\in X_{i,j}$, only the family $x$ remains available from the declaration. Show all bound indices on each declared family. Preserve the original range, including empty cases. The header $(i,j)\in J$ ranges over pairs in $J$, whereas $i,j\in I$ ranges over all of $I\times I$. In $i\in I,\ j\in J_i$ the second domain may depend on $i$.

For a common type, `Let` $(x_i)_{i\in I}\in X^I$ and `Let` $x\colon I\to X$ remain available. Reserve `For` for the complete `For …, let` construction. Do not append the index range or put a quantifier directly after `Let`. Use `Suppose` for quantified conditions and `Define` for pointwise definitions. A statement $\forall i\in I\colon\exists x\in X_i\colon P(i,x)$ supplies no named family. Never replace such a statement by given choices.

Do not use `suitable`, `sufficiently small`, `regular enough`, `as above`, `under the same assumptions`, `similarly` or `etc.` to stand in for data, hypotheses, ranges, constants, quantifiers or reasoning. When a small parameter need only exist, give its positivity, quantifier order, interval of validity and permitted dependencies. Distinguish pointwise from uniform claims, universal from existential statements, and an optimal value from an optimizer. Uniqueness of a fixed point of one selected map need not imply uniqueness of all equilibria.

### 5. Premises of each clause

**Write one complete implication per clause.** The list after `If` gives the premises and `then` starts the conclusion. Give independent implications separate labels. Never put an `If` before the first part or two independent `If` lines inside one clause. Adjacent clauses do not inherit assumptions, local variables, witnesses or conclusions. Joint conclusions may share one implication. Make the grouping and quantifiers of nested implications explicit.

**Use `Premises` only when it makes the result easier to read.** In both main and supplementary results, either list all premises in each clause or, for two or more parts, put one unnumbered `(*) Premises` list immediately before part (a). Link each `(*)` after `If` to the list in that same result, even across pages. Keep the full form if no premises are shared or if looking up the list would cost more than repeating it.

1. Determine the full set of required A members for each part independently. Expand groups before taking the intersection of **all** parts. The shared list must expand to exactly that nonempty intersection. Cite a whole group there only when every member is shared. Keep the same objects, arguments, domains, quantifiers and witness dependencies. Do not extract a local binder or one branch of an alternative.
2. Start every part with `If (*)` followed by precisely its remaining premises, without overlap. Write `If (*), then` when the shared list suffices. Reserve standalone `Then` for results without external premises. Write each list in declaration order. To read a part on its own, replace `(*)` with the list in that result and merge in declaration order.
3. Check each restored implication against its own proof. If part (b) uses part (a), give the substitution and verify every premise of (a). Derive conditions implied by (b) in the proof. In [Theorem 2](template/README.md#one-implication-per-clause), both parts cite A1, A2, A4 and A6 through `(*)`. Only (a) assumes A8. Part (b) assumes A9 and derives the interval bound needed to apply (a).

**Group by object, scope and use.** Give each assumption group a short descriptive name, its own box and one A number. A single member uses the group number alone, as in A6 (Iterate sequence). For several members, add one level of letters, as in A4(a) and A4(b). Keep unrelated conditions separate even if combining them would shorten a premise list. Only necessary intervening definitions may appear alongside the members. Each D entry keeps its own number and leaves the lettering intact. Never nest assumption and result boxes.

- List the required data, hypotheses and indirect dependencies through definitions in declaration order. Cite a whole group only when every member is needed. Otherwise cite the exact members. Preserve the original quantifiers, internal logic and alternatives. Split clauses that still carry extra conditions.
- In both statement sections, every A reference under `Premises` or after `If` displays the number and group name. Maintain each name once. A member link selects that member alone. In proofs, cite A entries by number only.
- After replacing `(*)`, a premise list admits only A groups and their members. Exclude D entries, equation numbers, objects still to be constructed, proved properties, assumptions specific to other clauses and redundant hypotheses. Declare each reusable assumption in a named group before citing it. Never add an unrelated condition just to introduce a symbol.
- At every direct or indirect use of a definition, substitute the actual arguments and check domains, existence, uniqueness, measurability, integrability, differentiability, convergence and endpoints as applicable. Rule out undefined extended-real operations. Derive every required condition from the active premises and previous results. Notation supplies no hypotheses. Recheck uses across clauses and parameter domains. Never use the target conclusion to establish its own meaning.
- If $m:=\mathbb E[X]$ requires $\mathbb E[|X|]<\infty$, a finite second moment on a probability space suffices after proving integrability. Measurability alone does not suffice. Put nontrivial arguments for well-definedness in the proof before first reliance on them.
- Expand a cited equation into every formula under its number. Preserve internal quantifiers and make substitutions explicit. Outside assumptions, quantifiers and conventions do not travel with an equation number. Bind free variables, check applicability and specify the logical role at the new location. Split a display before citing a proper subset of its claims. To cite a complete implication by number, include the implication inside the numbered display.

### 6. Controlled language and standard terms

Use only mathematical symbols, standard operators, the accepted senses marked `term` in the [term index](theory_terms.tsv), the markers allowed in that section by Rule 4 and the following fixed constructions. This applies to main statements and supplementary results, including visible macro expansions, inline and displayed mathematics, `\text{}`, tables and footnotes. Use `Let` or `For …, let` for declarations and `Suppose` for hypotheses. Do not use `Assume`. Write $\exists!$, $\neg$ and $\Longleftrightarrow$ for unique existence, negation and equivalence. Do not insert prose through formatting, abbreviations, captions or headings. Rule 9 governs draft exceptions.

- After `Let` or `For …, let` use `be` with a named type, as in `Let` $(X,d)$ `be a metric space`. For a bare set use `Let` `X\ \text{be a set}`. In assertions, including predicates inside quantifiers and set builders, use `is a/an …` or `are …` for types and `is …` or `are …` for properties. A single tuple takes a singular type. Each member of a plural subject must satisfy the same criterion. Express relations by formulas.
- Use `Assumption` and a short noun phrase only in declarations, box headings and automatic references. Section titles, contents entries, bookmarks and result titles identify topics. Exclude assertions, formulas, quantifiers, explanations, examples and implicit conditions. Restrict bibliographic text to identification and location. Only the fixed text of the reading guide is exempt.
- In `Sources of definitions` use one row per sense, combining singular and plural forms. Sort whole rows by the displayed `Term`, ignoring case. Cite the edition key, original definition number and relevant subclauses, printed pages and first use. Identify each required definition. A page, section, equation or theorem number cannot replace a definition number. Give the author, title, edition and year in the note. Link the row and first use in both directions. Use `\Term` to display the predicate and its link.
- Reserve `Notation` for unambiguous standard notation tied to a registered numbered definition. Letters in that column are placeholders. A term and its notation share one row. Leave the note's own assumptions, definitions, calculations and examples out of the table. Declare actual objects, domains and parameters in the body.
- For `open set` identify the ambient space and topology. Use the usual Euclidean topology by default. Specify the subspace for relative openness. An interior-point hypothesis does not assert that the entire set is open.
- For `measurable function` omit the two sigma-algebras only if both are unambiguous. Honor explicitly specified structures first. Use the given sigma-algebra of a probability space and name any smaller one separately. Products default to the product sigma-algebra. Otherwise use the Borel sigma-algebra of the usual or relative topology on Euclidean spaces and their subspaces. Neither side is completed by default.

### 7. Checking a registered source

Use the edition listed in the [source index](theory_sources.tsv). Check the original numbered definition, its parts, printed pages and equivalence in the notation of the note. Reuse an existing sense regardless of capitalization. When several editions are registered for the same sense, choose one that you can verify and use its own locator throughout. In the example, Lebl's Definition 7.1.1 and Ziemer's Definition 3.24 have different page numbers.

Start with the [free reading guide](OPEN_REFERENCES.md). If the precise source is unavailable, give the mathematical conditions explicitly or supply a proof from the stated premises. Do not attribute an unverified claim to a book. For unnumbered definitions record the location privately and use formulas in the final note unless a matching numbered definition is available. Never invent a number.

Keep the public tables limited to bibliographic information, locators and usage status. Record the conditions and the verification of each use locally. Exclude textbook files, page images and private paths.

### 8. New sources and senses

Check the existing indices first. For a new sense, make a local copy of the [review form](theory_terms_pending.tsv). Record the use, the precise limitation of existing entries and the books, sections or index terms checked. Use a definition in [MathWorld](https://mathworld.wolfram.com/) or the definition page of a named textbook published by its author, publisher or university. Record the direct public link, location, English term, domain and equivalent symbolic conditions. A title, application, example or one-way property alone cannot establish the sense. Keep incomplete or unverified candidates out of the approved index.

### 9. Draft and final status

Mark new candidates `pending` in the local review record. Allow them only in the recorded draft, with the symbolic definition at first use. After approval, record the date and mathematical conditions locally. Add the name, use, source and location to the public index. Use `term` only for a numbered definition meeting Rule 6. Otherwise use `formula-only`. Retain rejected proposals locally as `rejected`. In a final note, express unapproved and formula-only senses by their mathematical conditions. Flag unresolved definitions and do not report the statement as self-contained.

### 10. Layout and numbering

Use the supplied `theorynote.cls` and its [documented commands](template/README.md#commands). Leave styling, spacing and numbering to the class. Preserve the numbering hierarchy and use stable keys that link to the exact entry or clause cited.

In the PDF, readers must be able to tell where each entry starts and ends, which lines each logical keyword governs and which entry owns each clause. Line breaks, page breaks and punctuation must preserve the mathematical meaning. Check the [rendered layout](template/README.md#regression-checks).

### 11. Proofs and justifications

Match each proof to the statement key, order and clause labels. Link result titles and proof headings in both directions. Do the same for corresponding clause labels. Start with each clause's full premises, including those referenced by `(*)`, and finish with its stated conclusion or equation reference. Cite A entries directly in proofs. Share an argument only when its hypotheses hold in every clause that uses it. A citation of another clause invokes the entire implication. Verify each premise for that instance.

**Give each inference its own reason.** In main and supplementary proofs, choose the form that tells the reader why the next conclusion follows.

- `Since` $P$, $Q$. Give one fact already established or immediate from the active premises. Check $P$ independently of $Q$. Use `Suppose` to introduce a temporary hypothesis. Enclose a quantified or conditional reason in paired logical brackets. Its local binders end inside those brackets. Join necessary conditions with explicit connectives.
- `By` reference, $Q$. Cite an active A member or group, an applicable D entry, a result or specific clause, an earlier step of this clause or a registered standard result. List several references only if they jointly support $Q$. For an earlier numbered equation cite the result or clause that establishes it. An equation being proved can identify the conclusion but cannot justify it.
- `Then` $Q$. Use a direct consequence of the preceding work. Keep clear substitutions, elementary calculations and chains of equalities together.

Each `Since` or `By` governs only the immediately following conclusion. Do not append `then` or carry the reason to another line of argument. Separate nontrivial inferences that rely on different facts, including a change of theorem or the construction of a common exceptional set. Never compress separate inferences into an ungrouped chain of implication arrows. Use paired brackets for genuine nested implications. Line wrapping has no logical effect.

**Local scope.** Use formulas throughout. `Let` and `For …, let` declare local data and `Define` introduces notation. Local declarations consume no A or D numbers. Justify witness choices, preserve their dependencies and discharge temporary hypotheses. Use `Case` for exhaustive branches and number `Step` entries consecutively from 1 within each proof. Apply Rule 6 to mathematical terminology. Keep prose out of formulas, titles, citations and tables.

**Applicability.** Verify the hypotheses at each use, especially for exchanges of limits, expectations, differentiation, sums and integrals. Handle zero factors, infinities, endpoints and exceptional sets. Trace every nontrivial reason to its premises and exclude circular reasoning. Apply these checks to applications and auxiliary derivations as well.

Cite standard results by the short name, source key, number and relevant parts in the [result index](theory_results.tsv). Before registration, verify the hypotheses and conclusion in the correct edition, preserve the result type and printed page and sort by short name ignoring case. Locate models, schemes and transition laws by section, formula or result. Distinguish the source's claim from estimates proved in the note. Reserve the definition table for definitions.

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

## Verification

### Final review

Review each main result backwards without the proof. Then trace the hypotheses independently through its proof. In `audit_report.md` cover every main and supplementary clause, including those with no findings. Give evidence, list unresolved issues and identify the first unproved assertion. Use the [report format](template/README.md#mathematical-audit) and run `check_note.py` with `--audit` for the final review. A structural pass cannot resolve a mathematical gap.

| Check | Evidence to record |
|---|---|
| Independence and simplification | From the main statements alone, identify arbitrary data, witnesses, permitted dependencies and the scope of each conclusion. Record the original cases, constants, shared witnesses and new locations as in the [review for concision](#review-for-concision). |
| Quantifier scope | Removing all line breaks, indentation and additional spacing must leave the scope of every quantifier and the logical structure of every statement uniquely determined. |
| Symbols and uses | For both statement parts, record introductions, free and bound occurrences, domains and dependencies. Trace definitions, clauses and formulas to their premises. Check indices, fixed parameters, integration variables, endpoints, self-reference, out-of-domain calls and cycles. Supply derivations for mathematical implications. |
| Premises and scope | Check that every A entry belongs to one named group and every statement reference shows that name. Resolve each `(*)` within its result and expand each A group. Compare every restored clause with independently derived premises and proof uses. Check the exact intersection, omissions, redundancies, leakage and duplicate `If` lines. Count printed A references, `(*)` links and expanded member uses separately. Hide the other clauses and verify that all premises remain clear, including across page breaks. |
| Wording and sources | Match senses, numbers, subclauses, scope, first use, row order and links against the approved indices and actual sources. Record pending items in drafts and approvals at release. Check the literal and rendered guide. |
| Proofs | Check that each `Since` fact holds independently, each `By` citation applies and each `Then` follows directly. Verify the direction of each inference and discharge local assumptions. Confirm the exact conclusion and reciprocal links for each clause. Make sure a cited supplementary result adds no unlisted assumptions. |
| Output | Compile to stable references. Inspect every page, section, range, contents entry, bookmark, formula, page break, number, visible premise and link target. Exclude overflow, missing labels and ambiguous wraps. If requested, compare the statements-only edition clause by clause. Keep just the front matter and main statements, with no dangling proof links. |
| Formal verification | For each Lean claim, give its declaration, hypotheses, quantifiers, objects, extended values and conclusion. Record input versions, actual build, placeholders and axiom audit. Distinguish machine-checked results, assumed facts and paper arguments. Say when Lean was not run. Do not transfer verification from an earlier version. |

Run [check_note.py](check_note.py) with an independent manifest for the current template. Use the corresponding historical checker for frozen drafts. These tools check only the encoded structure, syntax and dependencies. They cannot certify arbitrary well-definedness, weakest possible assumptions or proof validity. After changing the class, macros, checker or supported syntax, run the [template regression checks](template/README.md#regression-checks). Add passing and failing examples for previously unsupported syntax or layouts before accepting them.
