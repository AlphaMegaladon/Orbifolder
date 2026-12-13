//! Exact space groups and gauge embeddings; no state or mass enumeration.
mod character;
mod embedding;
mod integer;
mod prefix;
mod space;
pub(crate) use embedding::projection_generators;
pub use embedding::{
    DiscreteTorsion, EmbeddingFailure, EmbeddingSpec, LocalElement, ModularCheck, OrbifoldGroup,
    TheorySpec, TorsionPolicy, embed, embedding_orders, invariant_supercharges, validate_embedding,
    validate_embedding_detailed, validate_embedding_for_theory,
};
pub use prefix::{PrefixError, PrefixMasker, PrefixSpec};
pub use space::{
    Centralizer, ElementSpec, FixedBrane, FixedLocus, GeneratorSpec, Geometry, GeometrySpec,
    Limits, Sector, SpaceGroup, SpaceGroupElement, WilsonRelations,
};

use crate::math_core::MathError;

#[derive(Clone, Debug, Eq, PartialEq)]
pub enum ModelError {
    Math(MathError),
    InvalidMetric,
    InvalidRotation,
    InvalidOrder,
    InvalidElement,
    InvalidRelations,
    InvalidPresentation,
    IncompleteConstructions,
    DuplicateConjugacyClass,
    NoFixedLocus,
    InvalidEmbeddingOrder,
    WilsonRelation,
    UnsupportedAffineLift {
        relation: usize,
    },
    UnsupportedWilsonPhase {
        relation: usize,
        slot: usize,
        value: crate::math_core::Rational,
    },
    UnsupportedTheoryGeometry(TheorySpec),
    ModularInvariance {
        left: usize,
        right: usize,
        value: crate::math_core::Rational,
    },
    UnsupportedEmbedding,
    UnsupportedGaugeLattice,
    InvalidTorsion,
    UnsupportedTorsionProjection,
    ResourceLimit,
}
impl From<MathError> for ModelError {
    fn from(value: MathError) -> Self {
        Self::Math(value)
    }
}
impl std::fmt::Display for ModelError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            Self::UnsupportedAffineLift { relation } => write!(
                f,
                "Affine relation {relation} is outside the supported split lift. Power and section corrections must be lattice vectors with even phase pairings"
            ),
            Self::UnsupportedTheoryGeometry(TheorySpec::Susy) => {
                f.write_str("SUSY requires a spin lift preserving at least one supercharge")
            }
            Self::UnsupportedTheoryGeometry(TheorySpec::NonSusy) => {
                f.write_str("Non-SUSY requires the order-two Witten generator in factor 0")
            }
            Self::UnsupportedWilsonPhase {
                relation,
                slot,
                value,
            } => write!(
                f,
                "Wilson relation {relation} pairs with slot {slot} to {value}. The supported vacuum phase requires an even integer"
            ),
            Self::UnsupportedTorsionProjection => {
                f.write_str("The non-SUSY projector does not support nontrivial discrete torsion")
            }
            _ => write!(f, "{self:?}"),
        }
    }
}
impl std::error::Error for ModelError {}
