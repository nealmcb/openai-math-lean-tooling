# Candidates for lifting from constantterm/gln

Built 2026-12-30 with `tools/lean_import_candidates.py` against a shallow clone of
github.com/constantterm/gln at the commit Sutherland checked (129,497 Lean files, 1.9 GB).
The library is Apache 2.0, as is Deicyde/Langlands, and both permit only the three standard
Mathlib axioms, so licence and axioms are compatible.

## Why this list exists

Deicyde/Langlands formalizes Jihao Liu's claimed proof of Langlands reciprocity over function
fields. It has the main theorem stated with every definition complete, and the proof as a
`sorry`; 483 of Liu's theorems are mapped and open goals are published as issues. It had
already hand-picked two lemmas from `gln` (point counts and spherical Whittaker functions),
which suggested a seam worth working mechanically.

`gln` proves Langlands over **number fields**, Liu works over **function fields**, so most of
`gln` cannot transfer. What can transfer is the characteristic-agnostic middle: local group
theory, finite field counts, Galois and ramification facts, transcendence degree.

## The constraint that shapes the list

A proof lifted together with the source project's own definitions replaces an auditable
statement with an unauditable one, which is exactly what Sutherland's caveat warns about.
So declarations are sorted by what their **statements** close over, not by what looks useful:

| Tier | Statement closes over | Verdict |
|---|---|---|
| A | external libraries only | safe to lift |
| B | the project's own definitions | restate first |
| C | a definition named as opaque | do not import |

Of 1,485,077 declarations in the repository, **16,789 are tier A**, and **16,464 of those use
no file-level `variable`**, which is the shortlist worth reading. 534 of them fall in areas
Deicyde needs.

## Counts by area, clean tier A

| Area | Candidates |
|---|---:|
| finite fields and point counts | 282 |
| transcendence degree and function fields | 139 |
| unitary and compact groups | 77 |
| Galois, ramification and places | 53 |
| L-functions and Dirichlet characters | 6 |
| root systems, Weyl groups, Young diagrams | 1 |

`shortlist.csv` beside this file holds all 534 with their statements and source files.

## A first pass worth checking by hand

- **`Five.ArithmeticLemmas.inertiaField`** (`AbelianVarieties/ThetaFunctions/Ramification/InertiaField.lean`)
  `: InertiaField`
- **`FermatProofs.S_ValuationSubring_exists_ideal_ringOfIntegers_inertia_eq_map_restrictNormalHom_of_isGalois.B6Inertia.instAlgebraIsIntegral_rat`** (`AlgebraicGeometry/CurvesAndAbelianSchemes/Theorems/Valuations/DecompositionInertia/InertiaFieldDiscreteValuation.lean`)
  `: Algebra.IsIntegral ℚ (AlgebraicClosure ℚ) := Algebra.isAlgebraic_iff_isIntegral.mp inferInstance`
- **`almostPurity_of_kummer_unramified_inertia`** (`AnabelianGeometry/AbsoluteGrothendieckConjecture/GaussFields/AlmostPurity/FromKummerStep.lean`)
  `(apply_eq_root_pow_mul : almostPurityKummerStep) (hUn : unramifiedGeneratorExists) (hVal : galoisValueGroupEq) (hCh : inertiaRadicalTowerExists) : almostPurityLemma`
- **`AbsoluteGrothendieck.PuncturedLineGroup.In.in_inertiaAtInfty`** (`AnabelianGeometry/AbsoluteGrothendieckConjecture/PuncturedLine/Inertia/MonodromyAtInfinity.lean`)
  `: LargeCircleInertiaAtInfinity`
- **`AbsoluteGrothendieck.TowerFormsPoints.KY.trdegOneIsFunctionField_holds`** (`AnabelianGeometry/AbsoluteGrothendieckConjecture/TowersToLine/CuspClasses/ValuationExtension.lean`)
  `: ComponentSums.trdegOneIsFunctionField`
- **`PadicSections.TowResCon_con`** (`AnabelianGeometry/Foundations/CurvesGoodReduction/ResidueAction/Contact.lean`)
  `(hRP : Api_RedPlace2.{0}) (hRF : EmbeddingResidueFieldFinite) (hPF : DegreeOnePlacesFiniteOverFiniteField) (hC : TowerSectionContactAtGoodPlace) : TowerResidueContact`
- **`inertiaSylowGeneratorTransfer_holds`** (`AnabelianGeometry/Foundations/FieldTheory/RationalFunctionField/SylowRestrictScalars.lean`)
  `: InertiaSylowGeneratorTransfer`
- **`PadicSections.inertialPairsOverBase_holds`** (`AnabelianGeometry/Foundations/FundamentalGroups/LevelTransport/InertiaOverBase.lean`)
  `: InertialPairsOverBase`
- **`PadicSections.G.FunctionFieldLanglands.ConstantExtensionBaseChange.heckeConstantTermRelation_of_premises`** (`AnabelianGeometry/Foundations/TraceFormula/HeckeRelations/ConstantTermRelation.lean`)
  `: Lo.ZMu → OrbitSumCombinatorics.SubspaceSumOverFiniteField → B2.G1 → B2.B0 → B2.C0 → B2.F1 → B2.ConstantTermHeckeFormula → ConstantExtensionBaseChange.TwoPlaceOperatorRelation → ConstantExtensionBaseChange.LegRelationFirstReducti`
- **`PadicSections.inertialPairEquivariant_holds`** (`AnabelianGeometry/Foundations/Valuations/InertiaElements/InertiaClosure.lean`)
  `: InertialPairEquivariant`
- **`PadicSections.G.inertiaPreservesReduction_holds`** (`AnabelianGeometry/Foundations/Valuations/ResidueDiscs/InertiaKeepsGaussRing.lean`)
  `: InertiaPreservesReduction`
- **`MainClauses.AnabelianReciprocity.PadicSection.Convolution.Embeddings.trdeg_constants`** (`AnabelianGeometry/PadicSection/MiddleConvolution/Embeddings.lean`)
  `: Algebra.trdeg X.constants X.Ω = 1`
- **`ProPGrothendieck.HyperbolicCurves.inertia_on_roots_holds`** (`AnabelianGeometry/ProPGrothendieckConjecture/HyperbolicCurves/AffineCurves/Kummer/InertiaOnRoots.lean`)
  `: ProPGrothendieck.HyperbolicCurves.MC'`
- **`ProPGrothendieck.MotivicMarkedExtensions.T1.GoodReductionTowerFrames.inertiaProPTameLayersGood_holds`** (`AnabelianGeometry/ProPGrothendieckConjecture/LemmasTwo/Part26/Part24/FirstLemmas/StatementsPart02.lean`)
  `₂ : InertiaProPTameLayersGood`

## What this does not establish

Tier A is a shortlist, not a verdict. The classifier reads text and never builds the tree, it
does not follow `variable` binders into their types, and it cannot tell whether a proof will
still compile once lifted. Each candidate needs a human to confirm the statement says what its
name suggests and that Deicyde actually wants it. The highest-value open task on that project
remains issue #44, comparing their Lean statement of the main theorem with Liu's paper, which
needs no Lean at all.
