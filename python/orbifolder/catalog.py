"""Portable spatial geometries and audited standard embeddings.

The three profiles distinguish the two supersymmetric parent lattices and
the non-SUSY Witten lift. All public data are copies. No archive is opened.
"""
from copy import deepcopy as _copy
from functools import cache as _cache
from hashlib import sha256 as _sha256
from importlib.resources import files as _files
import json as _json

from . import Geometry as _Geometry, InputError as _InputError, __version__ as _version

__all__ = ["entries", "geometry", "standard_embedding"]
_PROFILES = ("susy_e8xe8", "susy_spin32", "non_susy_so16xso16")


@_cache
def _catalog():
    raw = _files(__package__).joinpath("catalog.json").read_bytes()
    data = _json.loads(raw)
    if data["schema_version"] != 1:
        raise RuntimeError("Unsupported geometry catalog schema")
    return data["entries"], _sha256(raw).hexdigest()


@_cache
def _coverage():
    data = _json.loads(_files(__package__).joinpath("catalog_coverage.json").read_bytes())
    if (data["schema_version"] != 1 or data["catalog_sha256"] != _catalog()[1]
            or data["engine_version"] != _version):
        raise RuntimeError("Coverage belongs to a different geometry catalog")
    return data["entries"]


def _profile(profile):
    if profile not in _PROFILES:
        raise _InputError(f"Unknown catalog profile {profile!r}. Expected one of {_PROFILES}")
    return profile


def _lookup(geometry_id, profile):
    _profile(profile)
    if not isinstance(geometry_id, str) or geometry_id not in _catalog()[0]:
        raise _InputError(f"Unknown spatial geometry ID {geometry_id!r}")
    entry = _catalog()[0][geometry_id]
    model = entry["models"][profile]
    return entry["geometries"][model["theory"]], model


def geometry(geometry_id, *, profile="susy_e8xe8"):
    """Build the exact geometry and spin lift for a spatial ID and profile."""
    source, model = _lookup(geometry_id, profile)
    return _Geometry.from_data(source["data"], theory_name=model["theory"])


def standard_embedding(geometry_id, *, profile="susy_e8xe8"):
    """Return fresh keyword arguments for validation, model construction or a scan."""
    _, model = _lookup(geometry_id, profile)
    return dict(_copy(model["embedding"]), theory_name=model["theory"])


def entries(*, profile=None, verified=None, affine=None, point_group=None):
    """List each matching spatial ID once, with per-profile coverage.

    The verification filter selects profiles validated through 'geometry',
    'embedding' or 'spectrum' on the standard input. It never certifies a
    modified embedding. Generator translations omit the Witten/dummy slot.
    """
    profiles = _PROFILES if profile is None else (_profile(profile),)
    if verified not in (None, "geometry", "embedding", "spectrum"):
        raise _InputError("Expected geometry, embedding or spectrum as verification level")
    if affine is not None and not isinstance(affine, bool):
        raise _InputError("Expected a boolean affine flag")
    coverage = _coverage()
    result = []
    for key, entry in _catalog()[0].items():
        if affine is not None and entry["affine"] != affine:
            continue
        if point_group is not None and entry["point_group"] != point_group:
            continue
        selected = {}
        for name in profiles:
            status = coverage[key][name]
            if verified and status[verified] != "verified":
                continue
            source, model = _lookup(key, name)
            selected[name] = dict(
                status, theory_name=model["theory"], lattice=model["embedding"]["lattice"],
                source=source["source"], source_sha256=source["source_sha256"],
                geometry_source_status=source["geometry_source_status"],
                legacy_wilson_orders=source["legacy_wilson_orders"],
                legacy_wilson_aliases=source["legacy_wilson_aliases"],
                model_source=model["model_source"], model_source_sha256=model["model_source_sha256"],
                model_sha256=model["model_sha256"], oracle_sha256=model["oracle_sha256"],
                reference_status=model["reference_status"], reference_error=model["reference_error"],
            )
        if selected:
            generators = entry["geometries"]["susy"]["data"]["generators"]
            result.append(dict(
                id=key, point_group=entry["point_group"], lattice_variant=entry["lattice_variant"],
                affine_variant=entry["affine_variant"], affine=entry["affine"],
                generator_translations=[g["translation"] for g in generators[:2]], coverage=selected,
            ))
    return _copy(result)
