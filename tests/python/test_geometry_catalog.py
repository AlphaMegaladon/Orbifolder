"""Small installed-wheel checks. verify_catalog.py repeats all 414 computations."""
from hashlib import sha256
from importlib.resources import files
import json

import orbifolder as orb
import pytest


PROFILES = ("susy_e8xe8", "susy_spin32", "non_susy_so16xso16")
DIFFERENCES = {"Z2xZ4_2_4", "Z3xZ3_2_4", "Z4xZ4_1_4", "Z4xZ4_4_2"}


def test_spatial_ids_filters_and_provenance():
    entries = orb.catalog.entries()
    assert len(entries) == len({row["id"] for row in entries}) == 138
    assert len({row["point_group"] for row in entries}) == 17
    assert len(orb.catalog.entries(affine=True)) == 78
    assert len(orb.catalog.entries(affine=False)) == 60
    assert orb.catalog.entries(point_group="Z99") == []
    raw = files("orbifolder").joinpath("catalog.json").read_bytes()
    checks = json.loads(files("orbifolder").joinpath("catalog_coverage.json").read_bytes())
    assert checks["engine_version"] == orb.__version__
    assert checks["catalog_sha256"] == sha256(raw).hexdigest()
    for profile in PROFILES:
        rows = orb.catalog.entries(profile=profile, verified="spectrum")
        assert len(rows) == 138 and all(list(row["coverage"]) == [profile] for row in rows)
    reconstructed = []
    for row in entries:
        assert set(row["coverage"]) == set(PROFILES)
        assert row["affine"] == any(any(t) for t in row["generator_translations"])
        for name, result in row["coverage"].items():
            assert all(result[field] == "verified" for field in ("geometry", "embedding", "spectrum"))
            assert result["wilson_metadata_matches"] == (row["id"] not in DIFFERENCES)
            for field in ("source_sha256", "model_source_sha256", "model_sha256"):
                assert len(bytes.fromhex(result[field])) == 32
            assert result["source"].endswith("Geometry_" + row["id"] + ".txt")
            if result["comparison"] == "reconstructed":
                reconstructed.append((row["id"], name))
                assert result["geometry_source_status"] == "paired_archive"
                assert result["reference_status"] == "unavailable" and result["reference_error"]
                assert result["oracle_sha256"] is None
                assert len(bytes.fromhex(result["reconstructed_oracle_sha256"])) == 32
            else:
                assert result["reference_status"] == "available" and result["reference_error"] is None
                assert len(bytes.fromhex(result["oracle_sha256"])) == 32
    assert reconstructed == [("Z2xZ2_2_3", "non_susy_so16xso16")]


@pytest.mark.parametrize("key,profile,count", [
    ("Z2xZ2_10_2", "susy_e8xe8", 184),
    ("Z2xZ2_1_2", "susy_spin32", 498),
    ("Z2xZ2_2_3", "non_susy_so16xso16", 376),
    ("Z3_1_1", "susy_e8xe8", 246),
])
def test_load_and_replay_standard_model(key, profile, count):
    entry = json.loads(files("orbifolder").joinpath("catalog.json").read_bytes())["entries"][key]
    model = entry["models"][profile]
    geometry = orb.catalog.geometry(key, profile=profile)
    parameters = orb.catalog.standard_embedding(key, profile=profile)
    explicit = orb.Geometry.from_data(entry["geometries"][model["theory"]]["data"], theory_name=model["theory"])
    assert geometry.to_data() == explicit.to_data()
    assert geometry.validate_embedding(**parameters)["status"] == "verified"
    actual = geometry.build_model(**parameters).compute().summary()
    item, = orb.Executor(threads=1).compute_summaries([explicit.request(**model["embedding"])])
    assert item["summary"] == actual
    expected = model["expected"] or model["reconstructed_reference"]["expected"]
    assert actual["massless_count"] == expected["massless_count"] == count
    assert sorted(actual["gauge_factors"]) == expected["gauge_factors"]
    assert all(actual[k] == expected[k] for k in ("u1_count", "tachyon_count", "is_anomaly_free"))


def test_copies_and_invalid_keys():
    row = orb.catalog.entries(point_group="Z2xZ2", affine=True)[0]
    row["coverage"].clear()
    row["generator_translations"][0][0] = 77
    again = orb.catalog.entries(point_group="Z2xZ2", affine=True)[0]
    assert again["coverage"] and again["generator_translations"][0][0] != 77
    kwargs = orb.catalog.standard_embedding(row["id"])
    kwargs["wilson_lines"][0][0] = 42
    assert orb.catalog.standard_embedding(row["id"])["wilson_lines"][0][0] == 0
    for bad in ({"verified": "matter"}, {"profile": "susy"}, {"affine": 1}):
        with pytest.raises(orb.InputError):
            orb.catalog.entries(**bad)
    for loader in (orb.catalog.geometry, orb.catalog.standard_embedding):
        with pytest.raises(orb.InputError):
            loader("../Z2xZ2_10_2")
        with pytest.raises(orb.InputError):
            loader("Z2xZ2_10_2", profile="Spin32")
