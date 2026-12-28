# Terms and references

These rules are part of the [specification](theory_note_spec.md).

## Check the source

Start with the [free guide](OPEN_REFERENCES.md) and indices. Reuse each [sense](theory_terms.tsv) regardless of case. Use one verifiable [registered edition](theory_sources.tsv) and locator per sense. Check original definition numbers, parts, printed pages and equivalence in the note’s notation. See [metric space](template/README.md#choosing-a-definition).

If the exact source is unavailable, state conditions or prove results from premises. Never cite unchecked claims or invent numbers. Log unnumbered definitions privately. Use formulas unless a matching numbered definition exists.

## Sources of definitions

Definitions only. Merge singular and plural per sense. Sort by `Term` ignoring case. Give edition key, [exact indexed](template/README.md#choosing-a-definition) definition numbers and subclauses, printed pages and first use. Pages, sections, equations and theorems cannot replace definition numbers. Link rows and first uses both ways. Use `\Term` for predicates. Give author, title, edition and year.

Keep `Notation` on that row. Use only unambiguous standard notation for that numbered definition. Letters are placeholders. Keep assumptions, definitions, calculations and examples outside. Declare objects, domains and parameters in the body.

## Mathematical conventions

**Open set.** Identify space and topology (default Euclidean). Specify subspaces for relative openness. One interior point does not establish openness.

**Measurable function.** Omit sigma-algebras only if both are clear. Explicit choices prevail. Use the given probability space’s sigma-algebra. Name smaller ones separately. Default to product sigma-algebras on products, otherwise usual Euclidean or relative Borel sets. No default completion.

**Derivatives.** For maps between Euclidean spaces on open sets, differentiability is total. Give the map and point or domain. On subsets take unrestricted ambient increments. Use $C^1$ for continuous differentiability, $C^k$ for continuous derivatives through integer order $k\ge1$ and $C^\infty$ (smooth) for all orders. None implies bounds. Separate fixed-parameter and joint continuity.

**Boundaries.** Distinguish continuous extension of derivatives, extension to a neighborhood and one-sided derivatives. Space-time $C^{1,2}$ means joint continuity of $u,\partial_t u,D_xu,D_x^2u$ with one-sided time derivatives at endpoints. Mixed orders and bounds require explicit conditions.

## Results and models
Use release indices only. Copy short names, keys and locators verbatim from the [result index](theory_results.tsv). Locate models, schemes and transition laws by section, formula or result. Separate cited claims from new estimates. Before registration verify hypotheses and conclusions in that edition. Retain type and printed page. Sort by short name ignoring case.

## New senses and approval
1. In a local [review form](theory_terms_pending.tsv) record use, exact gap and books, sections or index terms checked. Require [MathWorld](https://mathworld.wolfram.com/) or a named textbook’s definition page published by its author, publisher or university. Record direct public URL, locator, English term, domain and equivalent symbolic conditions. Titles, applications, examples or one-way properties alone never suffice.
2. Mark candidates `pending` locally. Restrict to the recorded draft with symbolic definition at first use. Keep rejections locally as `rejected`. Never approve incomplete or unverified entries.
3. On approval log date and conditions locally. Index name, use, source and location publicly. Reserve `term` for compliant numbered definitions. Otherwise assign `formula-only`.

In final notes express unapproved and `formula-only` senses symbolically. Flag unresolved definitions and never call affected statements self-contained.

Publish only bibliographic data, locators and usage status in tables. Record conditions and verification per use locally. Exclude textbook files, page images and private paths from public materials.
