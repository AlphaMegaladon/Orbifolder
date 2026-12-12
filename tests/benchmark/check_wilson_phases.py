"""Check the supported Wilson phase profile against the 0.2.0 audit inputs."""

import argparse
from fractions import Fraction
import json
from pathlib import Path

import orbifolder

from audit_wilson import (
    EVIDENCE,
    ROOT,
    ROTATION_Z4,
    conjugated_representatives,
    dot,
    e8_pair,
    embedding,
    equalize,
    rotate_translation,
    translate_conjugation,
)


def phase_violations(geometry, parameters):
    """Build (R_i - I)e_j independently and pair its gauge image with all inputs."""
    generators = orbifolder.exact_data(geometry.to_data()["generators"])
    rows = [
        tuple(map(Fraction, row))
        for row in orbifolder.exact_data(parameters["shifts"] + parameters["wilson_lines"])
    ]
    violations = {}
    for i, generator in enumerate(generators):
        assert not any(generator["translation"])
        for j, column in enumerate(zip(*generator["rotation"])):
            relation = [coefficient - (k == j) for k, coefficient in enumerate(column)]
            shift = tuple(dot(relation, coordinate) for coordinate in zip(*rows[3:]))
            if parameters["lattice"] == "E8xE8":
                assert e8_pair(shift)
            else:
                assert parameters["lattice"] in ("Spin32", "D16Plus")
                assert (2 * shift[0]) % 1 == 0 and sum(shift) % 2 == 0
                assert all((value - shift[0]) % 1 == 0 for value in shift)
            for slot, row in enumerate(rows):
                value = dot(row, shift)
                if value % 2:
                    violations[6 * i + j, slot] = value
    return violations


def check_error(error, violations):
    assert error["category"] == "unsupported", error
    assert error["code"] == "unsupported_wilson_phase", error
    assert error["stage"] == "embedding", error
    location = error["relation"], error["slot"]
    assert location in violations, error
    assert orbifolder.exact_data(error["value"]) == violations[location], error


def terminal_feasible(geometry, parameters):
    """Use a singleton completion to compare the mask with one exact embedding."""
    terminal = orbifolder.exact_data(parameters["wilson_lines"][0])
    masker = geometry.prepare_prefix_mask(
        embedding=parameters, slots=[3], alphabet=sorted(set(terminal)),
        coordinate_domains=[[value] for value in terminal],
    )
    return masker.is_feasible(terminal)


def check_cases(executor, geometry, cases):
    requests, comparisons = [], []
    for legacy_model, expected_control in cases:
        model, = orbifolder.parse_legacy_models(legacy_model, geometry)
        original = embedding(model)
        control = equalize(geometry, original)
        violations = phase_violations(geometry, original)
        assert violations, original["label"]
        assert not phase_violations(geometry, control), control["label"]

        validation = geometry.validate_embedding(**original)
        assert validation["status"] == "unknown", validation
        check_error(validation["error"], violations)
        assert geometry.validate_embedding(**control)["status"] == "verified"
        assert not terminal_feasible(geometry, original), original["label"]
        assert terminal_feasible(geometry, control), control["label"]

        requests.extend([geometry.request(**original), geometry.request(**control)])
        comparisons.append((violations, expected_control))

    rows = executor.compute_compact(requests, options=orbifolder.ComputeOptions())
    assert len(rows) == len(requests)
    for i, (violations, expected_control) in enumerate(comparisons):
        rejected, accepted = rows[2 * i:2 * i + 2]
        assert rejected["status"] == "error" and rejected["compact"] is None, rejected["index"]
        check_error(rejected["error"], violations)
        assert accepted["status"] == "ok" and accepted["error"] is None, accepted["index"]

        compact = accepted["compact"]
        expected = {
            "factors": sorted(factor["algebra"] for factor in compact["gauge_group"]["factors"]),
            "u1": len(compact["gauge_group"]["u1_generators"]),
            "massless": compact["massless_count"],
            "tachyons": compact["tachyon_count"],
            "anomaly_free": compact["provenance"]["is_anomaly_free"],
        }
        assert compact["provenance"]["anomaly_status"] == "computed" and expected["anomaly_free"]
        if expected_control is not None:
            assert expected == expected_control, (expected, expected_control)
    return len(comparisons)


def z4_geometry():
    cases = json.loads((ROOT / "tests/python/model_inputs.json").read_text())
    generators = cases["non_susy_z6_ii"]["model"]["geometry"]["generators"]
    generators[1].update(order=4, rotation=ROTATION_Z4, twist=[0, "1/4", "1/4", "-1/2"])
    metric = [[int(i == j) for j in range(6)] for i in range(6)]
    return orbifolder.Geometry.from_data({"gram": metric, "generators": generators}, theory_name="non_susy")


def check_phase_safe_alias(geometry, legacy_model):
    model, = orbifolder.parse_legacy_models(legacy_model, geometry)
    control = equalize(geometry, embedding(model))
    lines = orbifolder.exact_data(control["wilson_lines"])
    lines[1][0] += 8
    lines[1][1] += 8
    assert lines[0] != lines[1]
    alternative = {**control, "wilson_lines": lines}
    assert not phase_violations(geometry, alternative)
    assert geometry.validate_embedding(**alternative)["status"] == "verified"
    assert terminal_feasible(geometry, alternative)

    expected = geometry.build_model(**control).compute().compact_spectrum().to_data()
    assert expected["massless_count"] == 822 and expected["provenance"]["is_anomaly_free"]
    result = geometry.build_model(**alternative).compute()
    assert result.compact_spectrum().to_data() == expected
    conjugated = conjugated_representatives(geometry, orbifolder.exact_data(result.to_data()), rotate_translation)
    assert conjugated.validate_embedding(**alternative)["status"] == "verified"
    assert conjugated.build_model(**alternative).compute().compact_spectrum().to_data() == expected


def check_conjugated_fixtures():
    cases = json.loads((ROOT / "tests/python/model_inputs.json").read_bytes())
    comparisons = 0
    for name, case in cases.items():
        data = case["model"]
        expected = orbifolder.Model.from_data(data).compute().compact_spectrum().to_data()
        geometry = orbifolder.exact_data(data["geometry"])
        rotations = [g["rotation"] for g in geometry["generators"]]
        transforms = [lambda e: translate_conjugation(e, 0, rotations)]
        for matrix in rotations:
            if any(x != (i == j) for i, row in enumerate(matrix) for j, x in enumerate(row)):
                transforms.append(lambda e, r=matrix: {
                    **e, "translation": [dot(axis, e["translation"]) for axis in r]
                })
        for transform in transforms:
            moved = dict(geometry)
            for key in ("representatives", "centralizer_presentations"):
                moved[key] = [[transform(e) for e in group] for group in geometry[key]]
            result = orbifolder.Model.from_data({**data, "geometry": moved}).compute()
            assert result.compact_spectrum().to_data() == expected, name
            comparisons += 1
    print(comparisons, "conjugated presentations reproduce the seven full compact spectra.")
    assert comparisons == 16


def catalog_models(path):
    """Optional C++ reference catalogue, supplied as data without importing a search adapter."""
    for case in json.loads(path.read_bytes())["cases"].values():
        for variant, row in case["models"].items():
            theory = "non_susy" if variant.startswith("non_susy_") else "susy"
            source = case["geometries"][theory]
            generators = [
                dict(order=order, rotation=rotation, twist=twist, translation=[0] * 6)
                for order, rotation, twist in zip(
                    source["orders"], source["rotations"], source["twists"], strict=True
                )
            ]
            geometry = orbifolder.Geometry.from_data(
                dict(gram=source["gram"], generators=generators), theory_name=theory
            )
            model, = orbifolder.parse_legacy_models(row["model"], geometry)
            yield geometry, embedding(model), row["expected"]


def gauge_models():
    for case in json.loads((ROOT / "tests/benchmark/audit_gauge_corpus.json").read_bytes()).values():
        for row in case["models"]:
            geometry = orbifolder.Geometry.from_data(case["geometry"], theory_name=row["model"]["theory"])
            yield geometry, row["model"], row["expected"]


def check_summaries(executor, models):
    batch = []
    for geometry, parameters, expected in models:
        assert geometry.embedding_profile()["geometry_support"]["status"] == "supported"
        assert not phase_violations(geometry, parameters)
        assert geometry.validate_embedding(**parameters)["status"] == "verified"
        batch.append((geometry.request(**parameters), expected))
    for start in range(0, len(batch), 16):
        requests, expectations = zip(*batch[start:start + 16])
        rows = executor.compute_summaries(requests, options=orbifolder.ComputeOptions())
        for row, expected in zip(rows, expectations, strict=True):
            assert row["status"] == "ok", row["error"]
            actual = {field: row["summary"][field] for field in expected}
            actual["gauge_factors"].sort()
            assert actual == expected, (actual, expected)
    print(len(batch), "reference summaries and independent phase checks passed.")
    return len(batch)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", type=Path, help="optional C++ pure_rotation_catalog.json")
    parser.add_argument("--threads", type=int, default=2)
    args = parser.parse_args()
    executor = orbifolder.Executor(threads=args.threads)
    z4 = json.loads((EVIDENCE / "z4_wilson_020.json").read_text())["sample"]
    geometry = z4_geometry()
    z4_count = check_cases(executor, geometry, [(row["model"], row["native_equalized"]) for row in z4])
    check_phase_safe_alias(geometry, z4[0]["model"])

    audit = json.loads((EVIDENCE / "non_susy_wilson_audit_020.json").read_text())
    remaining = 0
    for case in audit["cases"].values():
        geometry = orbifolder.Geometry.from_data(case["geometry"], theory_name="non_susy", rules=[])
        remaining += check_cases(executor, geometry, [(row["legacy_model"], None) for row in case["models"]])
    assert (z4_count, remaining) == (24, 14)
    print("38 originals excluded from the supported profile. 38 controls accepted.")
    print("The phase-safe unequal alias and its conjugate match the equalized spectrum exactly.")
    check_conjugated_fixtures()
    assert check_summaries(executor, gauge_models()) == 36
    if args.catalog:
        assert check_summaries(executor, catalog_models(args.catalog)) == 180


if __name__ == "__main__":
    main()
