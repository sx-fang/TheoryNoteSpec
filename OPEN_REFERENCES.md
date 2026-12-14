# Free references and scope checks

You can run the checker, compile the example and read its proof offline. To check the mathematics, start with the formulas below. The links open pages on authors' and universities' sites or a public preprint. No third-party files are bundled or fetched by the checker.

**Two alternative citations are registered.** The [term index](theory_terms.tsv) accepts Lebl for metric spaces, and the [result index](theory_results.tsv) accepts Shevtsova for the i.i.d. Berry–Esseen bound. The earlier entries remain available. Every other link below is a reading aid. A related result may require stronger hypotheses, use different conventions or give a weaker constant. Verify the instance before using it. Either prove the required statement in the note or register a checked source under [Rules 7–11](theory_note_spec.md#7-checking-a-registered-source).

## Metric axioms

The [example](template/theory_note_template.tex) uses the following properties. For a set $X$, a map $d\colon X\times X\to[0,\infty)$ and all $x,y,z\in X$,

$$
d(x,y)=0\ \Longleftrightarrow\ x=y,\qquad
d(x,y)=d(y,x),\qquad
d(x,z)\le d(x,y)+d(y,z).
$$

Neither completeness nor compactness is needed. The fixed point is supplied separately in A4. The example uses [Jiří Lebl, *Basic Analysis I*, Definition 7.1.1](https://www.jirka.org/ra/html/sec_metric.html#sec_metric-6), [version 6.3, p. 255](https://www.jirka.org/ra/realanal.pdf#page=255). Lebl gives a real-valued function with a nonnegativity axiom. Writing the codomain above incorporates that axiom.

For a note with no external references, remove the example's `Sources of definitions` heading, table and `\Book` entry. Keep the guide intact. Replace the `\Introduce{space}` line inside A1 with the following two entries. The first declares the data and the second states the metric axioms.

```tex
\Introduce{carrier}{X\ \text{is a set},\quad d \colon X \times X \to [0, \infty)}
\Suppose{axioms}{\forall x, y, z \in X \colon
  (d(x, y) = 0 \Longleftrightarrow x = y) \land
  d(x, y) = d(y, x) \land
  d(x, z) \le d(x, y) + d(y, z)}
```

Keep `space` as the group key and in printed references. In the manifest, replace its sole member with `["carrier", "axioms"]`. Rename the old entry to `carrier` and insert `"axioms": {"introduces": [], "needs": ["carrier"]}` next. Use `carrier` for direct dependencies on $X,d$ and expand `space` to both members in every clause's `premises`. The proof still uses all metric axioms.

## When a constant matters

Fix any positive integer $n$. Suppose $X_1,\ldots,X_n$ are independent and identically distributed real random variables with mean zero, variance $\sigma^2>0$ and $\rho=\mathbb E[|X_1|^3]<\infty$. Write $\Phi$ for the standard normal distribution function. Apply [Irina Shevtsova, Corollary 1, p. 3](https://arxiv.org/pdf/1111.6554#page=3) to $X_i/\sigma$. These variables have variance one and third absolute moment $\rho/\sigma^3$.

For $Z=\sum_{i=1}^n X_i/(\sigma\sqrt n)$, the [paper's convention](https://arxiv.org/pdf/1111.6554#page=1) uses $\mathbb P(Z<x)$. Apply its bound at $x+1/k$ for positive integers $k$ and let $k\to\infty$. The events decrease to $\{Z\le x\}$ and $\Phi$ is continuous. The same bound therefore holds at every $x$ with the following convention.

$$
\sup_{x\in\mathbb R}
\left|\mathbb P\left(\frac{\sum_{i=1}^n X_i}{\sigma\sqrt n}\le x\right)-\Phi(x)\right|
\le \frac{0.4748\,\rho}{\sigma^3\sqrt n}
\le \frac{0.8\,\rho}{\sigma^3\sqrt n}.
$$

The bound is uniform in the common law after accounting for $\rho/\sigma^3$, so one may choose a different law for each $n$. This justifies retaining the coefficient $0.8$ in Klenke's Theorem 15.51. [Durrett, Theorem 3.4.17](https://sites.math.duke.edu/~rtd/PTE/PTE5_011119.pdf#page=165) gives the same rate with coefficient $3$. That estimate alone cannot recover the smaller coefficient.

To cite the checked preprint, place the following bibliography entry in the front matter and use `\Basis{Berry--Esseen}{Shevtsova 2011}{Cor. 1}` beside the relevant proof step. The checker verifies the source and locator. The proof must still justify the normalization.

```tex
\Book{Shevtsova 2011}{Irina Shevtsova, \emph{On the absolute constants in the Berry--Esseen type inequalities for identically distributed summands}, arXiv:1111.6554v1, 2011. \href{https://arxiv.org/pdf/1111.6554\#page=3}{Online text}}
```

## Definition lookup

The numbers in PDF links count file pages. A `\Source` entry uses the printed page of the chosen edition. If a file changes, find the stated section or result and verify the version again. The status `formula-only` still applies even when explanatory material is available online.

| Term | Reading | Scope to check |
|---|---|---|
| Borel measurable | [Axler 2.40](https://measure.axler.net/MIRA.pdf#page=48) and [2.50–2.51](https://measure.axler.net/MIRA.pdf#page=51) | For a topological domain use its Borel sigma-algebra. Specify whether the target is the real or extended real line. |
| Borel σ-algebra | [Axler 2.27–2.29](https://measure.axler.net/MIRA.pdf#page=43) | Generate it from the open sets of the actual space. The cited example treats the line. |
| Brownian motion | [Durrett 7.1](https://sites.math.duke.edu/~rtd/PTE/PTE5_011119.pdf#page=361) | Formula only. Give the initial value, almost sure path continuity, independent increments and the centered Gaussian law of each increment with variance equal to the elapsed time. State any filtration requirements separately. |
| Canonical process | [Shalizi, Definition 15](https://www.stat.cmu.edu/~cshalizi/754/2006/notes/all.pdf#page=22) | On a path space the coordinate at $t$ sends a path $w$ to $w(t)$. Supply the law and sigma-algebra separately. |
| Conditional expectation | [Durrett 4.1.1](https://sites.math.duke.edu/~rtd/PTE/PTE5_011119.pdf#page=213) | For integrable $X$ check measurability with respect to the conditioning sigma-algebra and equality of integrals on every event in it. Versions agree almost surely. |
| Conditional probability | [Durrett 4.1](https://sites.math.duke.edu/~rtd/PTE/PTE5_011119.pdf#page=216) | Condition the indicator of the event. An eventwise identity need not give one exceptional set for all events. |
| Generated σ-algebra | [Axler 2.27](https://measure.axler.net/MIRA.pdf#page=43) and [Durrett 1.3](https://sites.math.duke.edu/~rtd/PTE/PTE5_011119.pdf#page=23) | For a family of maps use preimages of measurable sets in their respective targets. |
| Markov kernel | [Shalizi, Definition 30](https://www.stat.cmu.edu/~cshalizi/754/2006/notes/all.pdf#page=30) | For fixed input require a probability measure. For fixed target event require a measurable function of the input. |
| Measurable function | [Durrett 1.3](https://sites.math.duke.edu/~rtd/PTE/PTE5_011119.pdf#page=23) | Name both measurable spaces and check preimages of target events. |
| Measurable space | [Axler 2.23–2.26](https://measure.axler.net/MIRA.pdf#page=41) | A set and a sigma-algebra on it. Keep nonemptiness explicit when the registered convention requires it. |
| Metric space | [Lebl 7.1.1](https://www.jirka.org/ra/html/sec_metric.html#sec_metric-6) | See the [axioms](#metric-axioms). A pseudometric need not separate points. |
| Open set | [Lebl 7.2.4](https://www.jirka.org/ra/realanal.pdf#page=264) | This is the metric version. For a general topological space use membership in the specified topology. |
| Probability space | [Durrett 1.1](https://sites.math.duke.edu/~rtd/PTE/PTE5_011119.pdf#page=9) | Supply the sample space, sigma-algebra and a countably additive measure of total mass one. |
| Product σ-algebra | [Shalizi, Definition 12](https://www.stat.cmu.edu/~cshalizi/754/2006/notes/all.pdf#page=21) and [Axler 5.2](https://measure.axler.net/MIRA.pdf#page=132) | Use coordinate preimages for an arbitrary product. The two-factor version can use measurable rectangles. This does not specify a joint law. |

## Result lookup

The reading column gives a way to inspect the core argument. The last column identifies a check or a derivation needed before substituting it for a cited result.

| Result | Reading | Check or derivation |
|---|---|---|
| Berry–Esseen | [Shevtsova, Corollary 1](https://arxiv.org/pdf/1111.6554#page=3) | See the [normalization and comparison of constants](#when-a-constant-matters). |
| Cauchy–Schwarz | [Axler 7.9](https://measure.axler.net/MIRA.pdf#page=211) | In Hölder's inequality take both exponents equal to two. For a finite weighted sum use the measure assigning each point its nonnegative weight. |
| Chain rule | [Lebl 4.1.10](https://www.jirka.org/ra/realanal.pdf#page=159) | The link covers scalar functions. For Fréchet derivatives use the [remainder argument](#maps-between-normed-spaces). |
| Characteristic function uniqueness | [Durrett 3.10.4](https://sites.math.duke.edu/~rtd/PTE/PTE5_011119.pdf#page=207) | For finite positive measures the value at zero gives total mass. Treat zero mass separately. Otherwise normalize and use inversion on a generating family of common continuity rectangles. |
| Conditional expectation | [Durrett 4.1.9–4.1.14](https://sites.math.duke.edu/~rtd/PTE/PTE5_011119.pdf#page=218) | Check integrability separately for each variable and product. Pulling out a factor requires measurability. The tower property requires nested information. |
| Conditional Jensen | [Durrett 4.1.10](https://sites.math.duke.edu/~rtd/PTE/PTE5_011119.pdf#page=219) | The stated result uses integrability of both the variable and its convex transform. Justify any extended-valued version separately. |
| Dominated convergence | [Axler 3.31](https://measure.axler.net/MIRA.pdf#page=107) | For convergence in measure with an integrable dominator, extract an almost-everywhere convergent subsequence from every subsequence. Apply domination to the absolute errors. If their integrals failed to tend to zero, a subsequence bounded away from zero would contradict this. |
| Finite products | [Durrett 1.7.1](https://sites.math.duke.edu/~rtd/PTE/PTE5_011119.pdf#page=46) | Iterate the two-factor construction for sigma-finite factors. At each stage use the rectangle identity and verify sigma-finiteness. |
| Fubini | [Axler 5.28](https://measure.axler.net/MIRA.pdf#page=144) and [5.32](https://measure.axler.net/MIRA.pdf#page=147) | Check product measurability and sigma-finiteness. Use Tonelli for a nonnegative function. For signed functions establish absolute integrability before exchanging integrals. |
| Fundamental theorem of calculus | [Hunter 3.57](https://www.math.ucdavis.edu/~hunter/m218a_09/pde_notes.pdf#page=81) | On a compact real interval, check absolute continuity or all three properties in the converse, including reconstruction of the function by the integral of its derivative. |
| Independent products | [Durrett 2.1.13](https://sites.math.duke.edu/~rtd/PTE/PTE5_011119.pdf#page=57) | Check joint independence and the applicable nonnegativity or integrability conditions. For a finite-dimensional inner product apply the scalar formula term by term. |
| Itô formula | [Iyer 9.4](https://www.math.cmu.edu/~gautam/sj/teaching/2021-22/944-scalc-finance1/pdfs/ch3-int.pdf#page=11) | Verify the Itô decomposition, time and space derivatives and quadratic covariations. Before taking expectations justify the martingale term, for example by square integrability. |
| Jensen | [Durrett 1.6.2](https://sites.math.duke.edu/~rtd/PTE/PTE5_011119.pdf#page=37) | Check the convexity domain, the range of the variable and the expectations that occur. Handle interval endpoints and extended values explicitly. |
| Kernel Fubini | [Shalizi, Definitions 30–31](https://www.stat.cmu.edu/~cshalizi/754/2006/notes/all.pdf#page=30) | The link introduces kernel composition. For the integral identity first check indicators of rectangles, then extend to measurable sets by a monotone class argument and to nonnegative functions by simple approximation. For signed functions check absolute integrability. |
| Markov | [Durrett 1.6.4](https://sites.math.duke.edu/~rtd/PTE/PTE5_011119.pdf#page=37) | For $X\ge 0$ and $a>0$, take expectations in $a\mathbf 1_{\{X\ge a\}}\le X$ and divide by $a$. |
| Mean value | [Lebl 4.2.4](https://www.jirka.org/ra/realanal.pdf#page=164) | Apply the scalar theorem on the segment after passing to a norming functional. See [below](#maps-between-normed-spaces). |
| Measure extension | [Durrett A.1.1–A.1.3](https://sites.math.duke.edu/~rtd/PTE/PTE5_011119.pdf#page=463) | Check the starting family. For a semiring that does not contain the whole space, account for the passage to a ring and a sigma-finite cover. An algebra theorem alone does not cover that step. |
| Measure uniqueness | [Durrett A.1.5](https://sites.math.duke.edu/~rtd/PTE/PTE5_011119.pdf#page=465) | Check closure under finite intersections, generation and a common increasing cover of finite measure. For finite measures use the whole space if it belongs to the family. |
| Rademacher | [University of Tennessee, theorem and proof](https://web.math.utk.edu/~afreire/teaching/m448s17/Rademacher.pdf#page=1) | The exceptional set is Lebesgue null. Differentiability at a particular input still requires justification. |
| Regular conditional distribution | [Durrett 4.1.16–4.1.17](https://sites.math.duke.edu/~rtd/PTE/PTE5_011119.pdf#page=222) | Verify the target space assumption. For a real-valued variable use the real Borel space. Check whether a probability measure is needed at every input or only almost surely. |
| Taylor | [Lebl 4.3.2](https://www.jirka.org/ra/realanal.pdf#page=172) | Apply the scalar remainder formula along the segment as [below](#maps-between-normed-spaces). State the derivative bound and keep the factorial. |

## Maps between normed spaces

These short arguments explain how to recover three useful estimates when the linked calculus text treats real functions. Check the stated hypotheses for the particular map.

**Composition.** Let $F$ and $G$ be maps between normed spaces with compatible open domains. Suppose $F$ is Fréchet differentiable at $x$ with derivative $A$ and $G$ at $F(x)$ with derivative $B$. For $h\to 0$, put $k=F(x+h)-F(x)=Ah+o(\lVert h\rVert)$. Boundedness of $A$ gives $\lVert k\rVert=O(\lVert h\rVert)$. Since $B$ is bounded,

$$
G(F(x+h))-G(F(x))=Bk+o(\lVert k\rVert)=BAh+o(\lVert h\rVert).
$$

Take the remainder at $k=0$ to be zero. This establishes the chain rule at $x$.

**Segment estimate.** Let $F$ be continuous on the segment from $x$ to $x+h$ and Fréchet differentiable at its interior points. For $h=0$ the increment vanishes. Otherwise let $v=F(x+h)-F(x)$. If $v\ne0$, the Hahn–Banach theorem gives a real linear functional $\ell$ of norm one with $\ell(v)=\lVert v\rVert$, using the underlying real space if necessary. Apply the scalar mean value theorem to $t\mapsto\ell(F(x+th))$ on $[0,1]$. When the supremum is finite this yields

$$
\lVert v\rVert\le\lVert h\rVert\sup_{0<t<1}\lVert DF(x+th)\rVert .
$$

**Taylor estimate.** Let $m\ge1$ be an integer. Assume $F$ is $C^{m-1}$ on a neighborhood of the segment, has an $m$th Fréchet derivative in its interior and satisfies $\lVert D^m F(x+th)\rVert\le M$ there. Write $D^0F(x)=F(x)$. Form the remainder

$$
R=F(x+h)-\sum_{j=0}^{m-1}\frac{D^jF(x)[h,\ldots,h]}{j!},
$$

where the zeroth term is $F(x)$. The cases $h=0$ and $R=0$ are immediate. Otherwise choose $\ell$ as above for $R$. The $m$th derivative of the scalar restriction is bounded in absolute value by $M\lVert h\rVert^m$. Taylor's theorem on $[0,1]$ gives $\lVert R\rVert\le M\lVert h\rVert^m/m!$.

## Editions and access

The links refer to the following public copies. The PDF page numbers were checked against these versions. The author or institution may update a file.

- Jiří Lebl, [*Basic Analysis I*](https://www.jirka.org/ra/), version 6.3, May 2026.
- Sheldon Axler, [*Measure, Integration & Real Analysis*](https://measure.axler.net/), author PDF dated June 12, 2026.
- Rick Durrett, [*Probability: Theory and Examples*](https://sites.math.duke.edu/~rtd/PTE/PTE5_011119.pdf), version 5, January 11, 2019.
- Cosma Shalizi, [*Almost None of Stochastic Processes*](https://www.stat.cmu.edu/~cshalizi/754/2006/notes/all.pdf), Spring 2006.
- John K. Hunter, [*Notes on Partial Differential Equations*](https://www.math.ucdavis.edu/~hunter/m218a_09/pde_notes.pdf), Section 3.B.
- Gautam Iyer, [*Stochastic Calculus for Finance I*, Chapter 3](https://www.math.cmu.edu/~gautam/sj/teaching/2021-22/944-scalc-finance1/pdfs/ch3-int.pdf), Section 9.
- University of Tennessee, [*Rademacher's theorem*](https://web.math.utk.edu/~afreire/teaching/m448s17/Rademacher.pdf).
- Irina Shevtsova, [*On the absolute constants in the Berry–Esseen type inequalities for identically distributed summands*](https://arxiv.org/abs/1111.6554), arXiv:1111.6554v1.
