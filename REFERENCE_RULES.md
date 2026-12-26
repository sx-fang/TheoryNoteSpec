# Terms and references

These rules form part of the [specification](theory_note_spec.md). Apply them when using or registering terminology, definitions and results.

## Check the source

Start with the [free reference guide](OPEN_REFERENCES.md). Check the indices before proposing additions. Reuse each [registered sense](theory_terms.tsv) regardless of capitalization. Choose one verifiable [registered edition](theory_sources.tsv) per sense and use its own locator throughout. Check the original definition number, parts, printed pages and equivalence in the note’s notation. See the [two metric space entries](template/README.md#choosing-a-definition).

If the exact source is unavailable, state the conditions explicitly or prove the result from the premises. Never attribute an unchecked claim or invent a number. Record unnumbered definitions’ locations privately and use formulas in the final note unless a matching numbered definition is available.

## Sources of definitions

Reserve the table for definitions. Combine singular and plural forms in one row per sense. Sort rows by `Term`, ignoring case. Give the edition key, [exact indexed wording](template/README.md#choosing-a-definition) of the definition numbers and subclauses, printed pages and first use. No page, section, equation or theorem number replaces a definition number. Link the row and first use both ways. Use `\Term` for the linked predicate. Include author, title, edition and year in the note.

Keep `Notation` on the same row. Use only unambiguous standard notation tied to that registered numbered definition. Letters are placeholders. Keep the note’s assumptions, definitions, calculations and examples outside the table. Declare actual objects, domains and parameters in the body.

## Mathematical conventions

**Open set.** Identify the ambient space and topology. Default to the usual Euclidean topology. Specify the subspace for relative openness. Having an interior point does not imply openness.

**Measurable function.** Omit the two sigma-algebras only when both are unambiguous. Explicit choices prevail. Use the given probability space’s sigma-algebra and name any smaller one separately. Products default to the product sigma-algebra. Otherwise use the Borel sigma-algebra of the usual Euclidean or relative subspace topology. Neither side is completed by default.

## Results and models

Use only the release indices. Copy each standard result's short name, source key and locator verbatim from the [result index](theory_results.tsv). Locate models, schemes and transition laws by section, formula or result. Distinguish source claims from estimates proved in the note.

Before registering a result, verify its hypotheses and conclusion in the correct edition. Preserve result type and printed page. Sort by short name ignoring case.

## New senses and approval

1. In a local copy of the [review form](theory_terms_pending.tsv), record the use, exact gap in existing entries and books, sections or index terms checked. Use a [MathWorld](https://mathworld.wolfram.com/) definition or a named textbook’s definition page published by its author, publisher or university. Record the direct public URL, locator, English term, domain and equivalent symbolic conditions. A title, application, example or one-way property alone is insufficient.
2. Mark candidates `pending` locally. Allow them only in the recorded draft with a symbolic definition at first use. Keep rejections locally as `rejected`. Exclude incomplete or unverified entries from approval.
3. On approval, record the date and conditions locally. Add the name, use, source and location to the public index. Reserve `term` for numbered definitions meeting the specification and these rules. Otherwise assign `formula-only`.

In final notes express unapproved and `formula-only` senses by their mathematical conditions. Flag any unresolved definition and do not describe the affected statement as self-contained.

Limit public tables to bibliographic data, locators and usage status. Record conditions and verification of each use locally. Exclude textbook files, page images and private paths from public materials.
