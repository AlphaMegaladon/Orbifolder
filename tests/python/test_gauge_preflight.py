"""The cheap gauge calculation uses the same validated roots as the spectrum."""

from copy import deepcopy
from fractions import Fraction

import orbifolder
import pytest


def prepared(inputs, name):
    data = deepcopy(inputs[name]["model"])
    geometry = orbifolder.Geometry.from_data(data.pop("geometry"), theory_name=data["theory"])
    return geometry, data


def test_gauge_preflight_matches_reference_spectra(inputs, results):
    for name, result in results.items():
        geometry, embedding = prepared(inputs, name)
        summary = result.summary()
        assert geometry.gauge_algebra(**embedding) == {
            "status": "verified",
            "gauge_factors": summary["gauge_factors"],
            "u1_count": summary["u1_count"],
        }, name


def test_gauge_preflight_keeps_embedding_errors_and_exact_witnesses(inputs):
    geometry, embedding = prepared(inputs, "susy_z3")
    invalid_shifts = [["1/3", "1/3"] + [0] * 14, [0] * 16, [0] * 16]
    for bad, status, code in (
        (dict(embedding, theory_name="non_susy"), "unknown", "unsupported_theory_geometry"),
        (dict(embedding, lattice="D8xD8"), "unknown", "unsupported_lattice"),
        (dict(embedding, shifts=invalid_shifts), "failed", "modular_invariance"),
    ):
        outcome = geometry.gauge_algebra(**bad)
        assert outcome == geometry.validate_embedding(**bad)
        assert outcome["status"] == status and outcome["error"]["code"] == code

    lines = embedding["wilson_lines"]
    lines[1] = [0] * 8 + [1, -1] + [0] * 6
    lines[2] = lines[3] = [0] * 8 + [Fraction(x, 3) for x in (1, -1, 1, 1, 1, 1, 0, 0)]
    expected = geometry.validate_embedding(**embedding)
    assert expected["error"]["code"] == "unsupported_wilson_phase"
    assert orbifolder.exact_data(expected["error"]["value"]) == Fraction(2, 3)
    assert geometry.gauge_algebra(**embedding) == expected

    with pytest.raises(orbifolder.InputError):
        geometry.gauge_algebra(**dict(embedding, shifts=[]))


def test_affine_order_one_wilson_line_changes_gauge_algebra():
    def diagonal(entries):
        return [[value if i == j else 0 for j in range(6)] for i, value in enumerate(entries)]

    identity = diagonal([1] * 6)
    geometry = orbifolder.Geometry.from_data({
        "gram": identity,
        "generators": [
            {"order": 2, "rotation": diagonal([1, 1, -1, -1, -1, -1]),
             "translation": [0, "1/2", 0, 0, 0, 0], "twist": [0, 0, "1/2", "-1/2"]},
            {"order": 2, "rotation": diagonal([-1, -1, 1, 1, -1, -1]),
             "translation": [0] * 6, "twist": [0, "1/2", 0, "-1/2"]},
            {"order": 1, "rotation": identity, "translation": [0] * 6, "twist": [0] * 4},
        ],
    })
    assert geometry.embedding_profile()["wilson_orders"][1] == 1
    parameters = {
        "label": "affine_Z2xZ2",
        "lattice": "E8xE8",
        "shifts": [[0, "1/2", "-1/2"] + [0] * 13, ["1/2", 0, "-1/2"] + [0] * 13, [0] * 16],
        "wilson_lines": [[0] * 16 for _ in range(6)],
    }
    for line, factors, fields in (
        ([0] * 16, ["E6", "E8"], 424),
        ([0] * 12 + [1] * 4, ["D8", "E6"], 266),
    ):
        parameters["wilson_lines"][1] = line
        outcome = geometry.gauge_algebra(**parameters)
        summary = geometry.build_model(**parameters).compute().summary()
        assert outcome == {
            "status": "verified",
            "gauge_factors": summary["gauge_factors"],
            "u1_count": 2,
        }
        assert sorted(outcome["gauge_factors"]) == factors
        assert summary["massless_count"] == fields
