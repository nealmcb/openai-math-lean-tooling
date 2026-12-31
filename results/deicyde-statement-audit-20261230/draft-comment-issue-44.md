# Draft comment for Deicyde/Langlands issue #44

Not posted. Written 2026-12-30 by Claude for Neal McBurnett, to be checked before any posting.
Their CONTRIBUTING.md forbids copying the paper's text, so everything below paraphrases and
cites by number.

---

I compared `Functoriality/Main.lean` and `Functoriality/Statement.lean`, with the definitions
they use, against the paper. Note that the issue cites Theorem 2.1, which is version 1's
numbering; in version 3 (30 December, 531 pages) the main theorems are **1.2 and 1.3**, on
pages 3 and 4, and `langlands_functoriality` corresponds to **1.2**.

**I found no condition that is never satisfied and no conclusion that holds trivially.** Four
points below, in descending order of how much I would want a second opinion on them.

## 1. The fixed vector: one global vector against the paper's place-by-place statement

`IsFunctorialLift.exists_fixed` asks for a single nonzero vector fixed by `P.level (goodPlaces r π)`,
that is by the standard hyperspecial subgroups at all good places simultaneously. Theorem 1.2
states instead that at each good place the local component has a nonzero fixed vector under the
hyperspecial subgroup there.

For an irreducible admissible representation these agree, but only through the restricted
tensor product decomposition: the global vector gives local ones by projection, while the
converse needs Flath's theorem. So the Lean form is at least as strong as the paper's, and the
equivalence is a real input rather than a restatement. Worth deciding explicitly whether the
project wants the global form (and will prove Flath) or the local one (and matches the paper
literally). The paper's own comparison with Hu does claim fixed vectors at all places of U, so
I read the intent as the stronger form, but the statement is where it should be settled.

## 2. `exists_parameter` is a guard, and a good one

`IsFunctorialLift` includes a clause asserting that at each good place `π` itself has a Satake
parameter, which is a property of the source rather than of the lift. That looked odd until I
read `map_parameter`, which is universally quantified over Satake parameters of `π`: without
the guard, `map_parameter` would be vacuously true at any place where `π` happened to have no
parameter. The guard closes exactly that hole. If this was deliberate it deserves a comment
saying so, because the next reader will trip on it as I did.

## 3. The pinning carries quasi-splitness, and the equivalence is still open

Theorem 1.2 requires `H` quasi-split and separately fixes a pinning of `H` over `F`, which is
what defines `H(O_v)`. The Lean statement takes `(P : PinnedForm k H)` as a hypothesis, which
does both jobs at once. That is faithful, but the README lists "every quasi-split group has a
pinned form" as still open, so until that lands the Lean theorem is formally narrower than the
paper's: it applies to groups given with a pinning rather than to all quasi-split groups. Not a
defect in the statement, but worth stating in `docs/STATEMENT.md` as a known narrowing.

## 4. Things I checked that match

- **Admissibility of `r`.** `LHom` carries all four of the paper's conditions: continuity, being
  over the Weil group (`right_apply`), algebraicity of the restriction to the dual group
  (`exists_bialgHom`, contravariantly on coordinate algebras), and — the one I most expected to
  be missing — semisimplicity of the images of Weil group elements (`isSemisimple`).
- **Automorphy.** `IsAutomorphic` requires irreducibility and being a quotient of a
  subrepresentation of the automorphic forms, which is the paper's "irreducible subquotient";
  `IsAutomorphicForm` requires left invariance under the rational points and that the right
  translates span an admissible representation.
- **Good places.** `IsGoodPlace` requires both groups unramified, a fixed vector for `π` under
  some hyperspecial maximal compact, and `r` trivial on inertia. That last one is stated as
  `r (inr w) = inr w`, which given `right_apply` says precisely that the paper's cocycle `a`
  is trivial on the inertia group — the paper's condition, not a weaker one.
- **Non-vacuity of the good places.** `finite_compl_goodPlaces` gives that the complement is
  finite, matching the paper's remark that U omits only finitely many closed points and may be
  everything. This is the clause that stops the conclusion being empty, and it is proved.
- **No extra hypotheses on the source.** The paper is explicit that `G` need not be quasi-split
  and `π` need not be cuspidal, unitary or generic; the Lean statement imposes none of these.
- **Frobenius.** The conclusion quantifies over every geometric Frobenius at the place rather
  than fixing one, which is the safer direction.

## What I did not check

Theorem 1.3, the reciprocity statement from which 1.2 is derived in the paper (via its
Proposition 2.5), has no counterpart in `Main.lean`. If the project intends to follow the
paper's route, that statement will be needed too, and it is the one carrying the real content.

I am not a specialist in automorphic forms, and this is a reading of the statement only, not of
any proof.
