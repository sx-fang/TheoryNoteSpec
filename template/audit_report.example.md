# Mathematical audit

## Scope

**Source** [Residual Bounds and Inexact Fixed Point Iterations](theory_note_template.tex), v1.0-preview. This is an original example. There is no external manuscript to compare.

**Coverage** The standard checker passed all four clauses with the [manifest](theory_note_template.json), this report and the final auxiliary file. No project adaptations were used. The [PDF](theory_note_template.pdf) has main statements on pages 1–2, a supplementary result on page 2 and proofs on page 3. Every A member belongs to one of six named groups. A1 (Metric data), A6 (Iterate sequence) and A9 (Vanishing errors) each have one member. Theorem 2 lists A1, A2, A4 and A6 once under `Premises`. Their seven members are exactly the intersection of (a) and (b). Part (a) adds the two members of A8. Part (b) adds A9. The note prints 11 A references and 2 `(*)` links. The four clauses use 6, 9, 8 and 2 members respectively, including data declarations.

The declarations of $q$, $p$ and $(k,N,\varepsilon)$ retain their original domains. Their respective conditions are A2(c), A4(b) and A8(b). In A6, `For …, let` gives one sequence $x\in X^{\mathbb N_0}$. The index $i$ is local to A6. D7 binds its own index $i$. Reading the formulas without line breaks, D5(b) binds $t$ across both recursive clauses and $n$ only in the second. In Step 3 the quantified bound ends before `Since`. Each limit binds its own index.

**Lean** No Lean build or machine verification. The arguments below are paper checks.

## Clauses

### estimate [checked]

Theorem 1, (1.1). By A1, A2(a), D3 and A4, $r(p)=0$. Lemma 3 with $y=p$ and the contraction bound A2(c) give $r(x)\le (1+q)d(x,p)$. The triangle inequality through $T(x)$ gives $(1-q)d(x,p)\le r(x)$. A2(b) makes both divisors positive. A4(a) supplies $p$ and A4(b) requires $T(p)=p$. No completeness assumption enters.

### iteration:a [checked]

Theorem 2(a), (2.1). A8(a) gives the interval data. By A6 the iterates lie in $X$. In the specified interval, D7, A8(b), the triangle inequality, A4 and A2(c) give $d(x_{i+1},p)\le\varepsilon+q d(x_i,p)$. The bound $b_n$ in Step 2 has $b_0=d(x_k,p)$ and $b_{n+1}=q b_n+\varepsilon$. For $0\le n<N$, $i=k+n$ lies in the interval and $q\ge0$ preserves the induction inequality. The base case covers $N=0$, including $q=0$ by D5(b).

### iteration:b [checked]

Theorem 2(b), (2.2). In Step 3, $c_0=1$ and $c_n-c_{n+1}\ge 0$ give $c_n\le 1$. By A2(b), $0\le q<1$, so $0\le q^n\le 1/(1+n(1-q))$. The fact after `Since` holds because $1-q>0$. The two bounds then give $q^n\to0$. For each $\eta>0$, A2(b) makes $(1-q)\eta/2$ positive. By A9 the set of tail indices in Step 4 is nonempty and therefore has a least element $j$ in $\mathbb N_0$. This same $j$ works for every $n\ge0$. The triple $(j,n,(1-q)\eta/2)$ meets A8(a) and the tail bound gives A8(b). Apply (a), then choose $m$ so that $q^n d(x_j,p)<\eta/2$ for all $n\ge m$. Taking $l=j+m$ proves (b). No premise from (a) is inherited.

### variation [checked]

Lemma 3, (3.1). A2(a) places $T(x)$ and $T(y)$ in $X$. Its displayed title “Contractive map” identifies the group. The lemma uses neither A2(b) nor A2(c). Apply A1 along $x,y,T(y),T(x)$ and subtract $r(y)$ using D3. This proof is independent of the fixed point and Theorem 1.

## Findings

None.
