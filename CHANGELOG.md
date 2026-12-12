# Changelog

## 0.2.1

This patch tightens embedding validation before a spectrum is calculated.
Revalidate candidates saved with 0.2.0 and include the engine version in
cache keys. An earlier anomaly-free result alone cannot establish that a
Wilson-line choice is supported.

### Physics corrections

- **Wilson lines.** A change of representatives could change the projected
  states for the same model. The pure-rotation projector now checks that
  every gauge image of a torus relation pairs to an even integer with all
  three shifts and six Wilson lines. Unequal representatives can pass.
  The engine preserves input vectors exactly.
- **Theory selection.** A SUSY override could hide tachyons in a model
  preserving no supercharges. The SUSY path requires a preserved supercharge.
  The non-SUSY path requires the Witten involution in the first factor.
- **Discrete torsion.** The non-SUSY path rejects a nontrivial torsion
  phase before projection. Integral coefficients still give a trivial phase.

### Compatibility and diagnostics

| Code | Recommended action |
| --- | --- |
| `unsupported_wilson_phase` | Inspect `relation`, `slot` and the exact `value` in the validation error. Do not silently equalize coupled lines. |
| `unsupported_theory_geometry` | Check the selected theory and generator order against the spin lift. |
| `unsupported_torsion_projection` | Keep this input separate from results computed without torsion. |

`Geometry.validate_embedding` reports `unknown` for these unsupported cases.
A violated lattice or modular condition still reports `failed`. A successful
preflight covers the embedding step only. Affine embeddings remain unsupported.
Check `embedding_profile()["geometry_support"]` for the default theory before
using the reported rotation-based Wilson orders.

Single-model computation raises `ModelError` and batch calculations return
an error item at stage `embedding`. Older calls retain `category="model"`
and expose `scan_category="unsupported"`. Prefix masks now count only
completions supported by the projector. A fixed incompatible theory or
unsupported torsion raises an error when preparing the mask.

Rust callers can use `validate_embedding_for_theory` and
`PrefixMasker::prepare_for_theory` for the same checks as `embed`.
The original theory-independent entry points remain available.
Exhaustive matches on `ModelError` must handle the new
`UnsupportedTheoryGeometry` and `UnsupportedWilsonPhase` variants.

The [verification report](docs/19_physikalische_vorpruefung.md) includes
the sufficient phase condition, its limits and reproducible comparisons.

## 0.2.0

Added prepared geometries, exact prefix masks, compact batch spectra and
scan provenance. See the [0.2.0 verification report](docs/16_release_0_2_0_validation.md).
