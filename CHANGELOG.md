# Changelog

## 0.3.0

### Geometry and physics

- `orbifolder.catalog.entries`, `geometry` and `standard_embedding` expose
  138 spatial IDs across 17 point groups and three theory/lattice profiles.
  The bundled coverage applies to 414 standard embeddings. Of these, 413
  match original C++ references. The non-SUSY `Z2xZ2_2_3` comparison uses
  a separately identified reconstruction of a damaged archive table.
- Rototranslations enter the local gauge shift, modular checks, projected
  gauge roots and prefix masks. Continue supplying raw shifts. The engine
  adds the Wilson contribution of each actual translation.
- `embedding_profile()` now describes the effective basis, power translations,
  section corrections, Wilson quotient and sufficient gauge-lattice periods.
  The quotient includes the integral consequences of the supported affine
  lift. On four IDs it differs from the archived Wilson metadata. Look for
  `wilson_metadata_matches=False` in the per-profile coverage.
- An unsupported separation of power or section terms reports
  `unknown` with `unsupported_affine_lift`. A violated translation
  relation reports `failed` with `wilson_relation`. The 0.2.1 theory,
  torsion and phase checks continue to apply.

### Scans and verification

- `Geometry.gauge_algebra(**embedding)` validates an input and returns
  the simple factor list and U(1) count before state enumeration. Repeated
  factors are retained. The API makes no matter or anomaly decision.
- Added ten affine C++ spectrum comparisons, five negative cases, exact
  representative and period controls, and an installed-wheel replay of
  direct and batch results for every standard embedding.
- Keep caches versioned. Check each modified model separately. The catalog
  comparison covers the factor multiset, U(1) count, massless and tachyonic
  field counts and anomaly verdict. The [release report](docs/20_release_0_3_0.md)
  explains the limits, including the legacy anomaly indicator.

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
