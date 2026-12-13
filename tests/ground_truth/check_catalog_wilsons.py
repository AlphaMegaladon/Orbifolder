"""Check nonzero Wilson lines on four affine catalogue geometries with an installed wheel."""

import argparse
from fractions import Fraction
from pathlib import Path
import re

import orbifolder
from orbifolder import catalog

from audit_affine import (
    check_section_products,
    contains_gauge_lattice,
    effective_modular_checks,
    exact,
    vector_add,
    vector_subtract,
    weighted_sum,
)


# The order tuple refers to the six torus axes. The model coefficients
# multiply one order-two or order-three vector in the second E8.
CASES = (
    {
        "id": "Z2xZ4_2_4",
        "orders": [1, 1, 1, 1, 2, 1],
        "aliases": [],
        "coefficients": [0, 0, 0, 0, 1, 0],
        "fields": (288, 216),
        "factors": ["D8", "E6"],
    },
    {
        "id": "Z3xZ3_2_4",
        "orders": [3, 3, 3, 3, 3, 3],
        "aliases": [[0, 1, 2, 3], [4, 5]],
        "coefficients": [1, 1, 4, 1, -1, -1],
        "fields": (196, 114),
        "factors": ["A2", "E6", "E6"],
    },
    {
        "id": "Z4xZ4_1_4",
        "orders": [2, 2, 1, 1, 2, 2],
        "aliases": [[0, 1, 4, 5]],
        "coefficients": [1, 1, 0, 2, 1, 1],
        "fields": (412, 236),
        "factors": ["D8", "E6"],
    },
    {
        "id": "Z4xZ4_4_2",
        "orders": [1, 1, 2, 2, 2, 2],
        "aliases": [[2, 3, 4, 5]],
        "coefficients": [0, 0, 1, 1, -1, 1],
        "fields": (460, 256),
        "factors": ["D8", "E6"],
    },
)


def wilson_embedding(standard, generators, case):
    order = max(case["orders"])
    components = [1] * 4 + [0] * 4 if order == 2 else [1, 1, -2] + [0] * 5
    direction = [Fraction(0)] * 8 + [Fraction(x, order) for x in components]
    assert not contains_gauge_lattice(direction, standard["lattice"])
    assert contains_gauge_lattice([order * x for x in direction], standard["lattice"])
    assert all(not any(line) for line in orbifolder.exact_data(standard["wilson_lines"]))
    lines = [[coefficient * x for x in direction] for coefficient in case["coefficients"]]
    standard_shifts = [list(map(exact, shift)) for shift in standard["shifts"]]
    offsets = [weighted_sum(generator["translation"], lines, 16) for generator in generators]
    shifts = [vector_subtract(shift, offset) for shift, offset in zip(standard_shifts, offsets, strict=True)]
    assert [vector_add(shift, offset) for shift, offset in zip(shifts, offsets, strict=True)] == standard_shifts
    return {**standard, "shifts": shifts, "wilson_lines": lines}


def compute(geometry, parameters, factors, field_count):
    preflight = geometry.gauge_algebra(**parameters)
    result = geometry.build_model(**parameters).compute()
    summary = result.summary()
    assert preflight == {
        "status": "verified",
        "gauge_factors": summary["gauge_factors"],
        "u1_count": summary["u1_count"],
    }, preflight
    assert sorted(summary["gauge_factors"]) == sorted(factors), summary
    assert summary["massless_count"] == field_count
    assert summary["is_anomaly_free"] is True and summary["is_tachyon_free"] is True
    return summary


def compare_oracle(case, parameters, summary, source, binary):
    """Keep the original loader result separate from the metadata experiment."""
    from build_geometry_catalog import extract_summary, oracle_call

    lines = ["begin model", "Label:" + case["id"], "SpaceGroup:Geometry/" + source.geometry.name,
             "Lattice:E8xE8", "Shifts and Wilsonlines:"]
    lines.extend(" ".join(map(str, row)) for row in parameters["shifts"][:2] + parameters["wilson_lines"])
    text = "\n".join(lines + ["end model", ""])
    try:
        oracle, _, _ = oracle_call(source, binary, text, 120, full=True)
    except RuntimeError as error:
        assert case["id"] != "Z2xZ4_2_4" and "Relations between Wilson lines not fulfilled" in str(error), error
        edited, count = re.subn(
            r"(?<=allowed order of Wilson lines\n)(\d+\n){6}",
            "".join(f"{n}\n" for n in case["orders"]), source.geometry.read_text(encoding="utf-8"),
        )
        assert count == 1
        edited, count = re.subn(r"(?<=begin identical WLs\n).*?(?=end identical WLs)", "none\n", edited, flags=re.S)
        assert count == 1
        oracle, _, _ = oracle_call(source, binary, text, 120, full=True, geometry_text=edited)
        print(case["id"], "original rejected, comparing temporary Wilson metadata override")
    else:
        assert case["id"] == "Z2xZ4_2_4"
        print(case["id"], "original accepted")
    for key, value in extract_summary(oracle).items():
        actual = sorted(summary[key]) if key == "gauge_factors" else summary[key]
        assert actual == value, (case["id"], key, actual, value)


def check(case, legacy):
    geometry_id = case["id"]
    geometry = catalog.geometry(geometry_id)
    standard = catalog.standard_embedding(geometry_id)
    profile = geometry.embedding_profile()
    generators = orbifolder.exact_data(geometry.to_data()["generators"])
    assert profile["wilson_orders"] == case["orders"]
    assert profile["wilson_aliases"] == case["aliases"]
    assert profile["wilson_quotient"]["orders"] == [1, 1, 1, 1, 1, max(case["orders"])]
    assert profile["modular_shift_basis"] == "effective"

    modified = wilson_embedding(standard, generators, case)
    check_section_products(generators, modified)
    expected = effective_modular_checks(generators, modified, case["orders"])
    assert len(expected) == 45 and all(value % 2 == 0 for _, _, value in expected)
    verdict = geometry.validate_embedding(**modified)
    assert verdict["status"] == "verified", verdict
    actual = [(tuple(row["indices"]), row["prefactor"], exact(row["value"]))
              for row in verdict["checks"]]
    assert actual == expected
    initial, changed = case["fields"]
    compute(geometry, standard, ["E6", "E8"], initial)
    summary = compute(geometry, modified, case["factors"], changed)
    if legacy:
        sources, binary = legacy
        compare_oracle(case, modified, summary, sources[geometry_id], binary)
    print(geometry_id, initial, "->", changed, "massless fields, anomaly-free", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build-root", type=Path, help="also run original and diagnostic C++ inputs")
    args = parser.parse_args()
    legacy = None
    if args.build_root:
        from build_geometry_catalog import ROOT, load_sources

        build = args.build_root.resolve() / "susy"
        legacy = load_sources(ROOT / "legacy_cpp/susy_orbifolder", build / "source"), build / "oracle"
    for case in CASES:
        check(case, legacy)
