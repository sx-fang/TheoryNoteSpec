# Mathematical audit

## Scope

**Source** [Residual Bounds and Inexact Fixed Point Iterations](theory_note_template.tex), v1.0-preview. This is an original example. There is no external manuscript to compare.

**Coverage** All four clauses in the [manifest](theory_note_template.json). The [PDF](theory_note_template.pdf) places definitions on page 1, statements on page 2 and proofs on page 3. The printed premise counts are 3, 5, 5 and 2. Expanding the groups gives 4, 6, 6 and 2.

**Lean** No Lean build or machine verification. The arguments below are paper checks.

## Clauses

### estimate [checked]

Theorem 1, (1.1). By A1, A2(a), D3 and A4, $r(p)=0$. Lemma 3 with $y=p$ and the contraction bound A2(b) give $r(x)\le (1+q)d(x,p)$. The triangle inequality through $T(x)$ gives $(1-q)d(x,p)\le r(x)$. Both divisors are positive for $0\le q<1$. A4 supplies the fixed point, so no completeness assumption enters.

### iteration:a [checked]

Theorem 2(a), (2.1). In the window A8(a), D7 and A2(b) give $d(x_{i+1},p)\le\varepsilon+q d(x_i,p)$. The bound $b_n$ in Step 2 has $b_0=d(x_k,p)$ and $b_{n+1}=q b_n+\varepsilon$. For $0\le n<N$, $i=k+n$ lies in the window and $q\ge0$ preserves the induction inequality. The base case covers $N=0$, including $q=0$ by D5.

### iteration:b [checked]

Theorem 2(b), (2.2). Step 3 gives $0\le q^n\le 1/(1+n(1-q))\to0$. For each $\eta>0$, A8(b) supplies one $j$ that bounds all later defects by $(1-q)\eta/2$. This proves A8(a) with $k=j$, $N=n$ and $\varepsilon=(1-q)\eta/2$ for every $n\ge0$. Apply (a), then choose $m$ so that $q^n d(x_j,p)<\eta/2$ for all $n\ge m$. Taking $l=j+m$ proves (b). No premise from (a) is inherited.

### variation [checked]

Lemma 3, (3.1). A2(a) places $T(x)$ and $T(y)$ in $X$. Apply A1 along $x,y,T(y),T(x)$ and subtract $r(y)$ using D3. Neither the fixed point nor contractivity is used. This proof is independent of Theorem 1.

## Findings

None.
