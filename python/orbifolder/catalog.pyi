from typing import Literal as _Literal, NotRequired as _NotRequired, TypedDict as _TypedDict
from . import Geometry as _Geometry, _Theory, _Exact

__all__ = ["entries", "geometry", "standard_embedding"]
_Profile = _Literal["susy_e8xe8", "susy_spin32", "non_susy_so16xso16"]

class _Embedding(_TypedDict):
    label: str
    theory_name: _Theory
    lattice: _Literal["E8xE8", "Spin32"]
    shifts: list[list[_Exact]]
    wilson_lines: list[list[_Exact]]

class _Coverage(_TypedDict):
    geometry: str
    embedding: str
    spectrum: str
    comparison: _Literal["original", "reconstructed"]
    wilson_metadata_matches: bool
    theory_name: _Theory
    lattice: str
    source: str
    source_sha256: str
    geometry_source_status: str
    legacy_wilson_orders: list[int]
    legacy_wilson_aliases: list[list[int]]
    model_source: str
    model_source_sha256: str
    model_sha256: str
    oracle_sha256: str | None
    reconstructed_oracle_sha256: _NotRequired[str]
    reference_status: str
    reference_error: str | None

class _Entry(_TypedDict):
    id: str
    point_group: str
    lattice_variant: int
    affine_variant: int
    affine: bool
    generator_translations: list[list[_Exact]]
    coverage: dict[_Profile, _Coverage]

def entries(*, profile: _Profile | None = None, verified: _Literal["geometry", "embedding", "spectrum"] | None = None, affine: bool | None = None, point_group: str | None = None) -> list[_Entry]: ...
def geometry(geometry_id: str, *, profile: _Profile = "susy_e8xe8") -> _Geometry: ...
def standard_embedding(geometry_id: str, *, profile: _Profile = "susy_e8xe8") -> _Embedding: ...
