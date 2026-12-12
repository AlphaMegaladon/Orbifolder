"""Physical preflight, projection and search must agree for arbitrary callers."""

from copy import deepcopy
from fractions import Fraction

import orbifolder
import pytest


def prepared(inputs, name):
    data = deepcopy(inputs[name]["model"])
    data.pop("schema_version")
    geometry = orbifolder.Geometry.from_data(data.pop("geometry"), theory_name=data.pop("theory"))
    return geometry, data


def check_unsupported(geometry, parameters, code):
    verdict = geometry.validate_embedding(**parameters)
    assert verdict["status"] == "unknown"
    assert verdict["error"]["category"] == "unsupported"
    assert verdict["error"]["code"] == code
    with pytest.raises(orbifolder.ModelError) as caught:
        geometry.prepare_prefix_mask(embedding=parameters, slots=[3], alphabet=[0])
    assert caught.value.code == code and caught.value.scan_category == "unsupported"

    model = geometry.build_model(**parameters)
    restored = orbifolder.Model.from_data(model.to_data())
    with pytest.raises(orbifolder.ModelError) as caught:
        restored.compute()
    assert caught.value.category == "model" and caught.value.scan_category == "unsupported"
    assert caught.value.code == code and caught.value.stage == "embedding"
    proof = caught.value.provenance
    assert proof["preserved_supercharge_count"] is None
    assert proof["is_tachyon_free"] is None and proof["tachyon_status"] != "excluded_by_theory"
    assert proof["anomaly_status"] == "not_reached" and proof["is_anomaly_free"] is None
    assert not proof["massless_sectors_solved"]

    legacy, = geometry.evaluate_batch_summaries([model], threads=1)
    assert legacy["summary"] is None and legacy["error"]["code"] == code
    assert legacy["error"]["scan_category"] == "unsupported"
    executor = orbifolder.Executor(threads=2)
    batch = [model, geometry.request(**parameters)]
    options = orbifolder.ComputeOptions(stop_on_tachyon=True, stop_on_anomaly=True)
    for method, key in [(executor.compute_summaries, "summary"), (executor.compute_compact, "compact")]:
        for row in method(batch, options=options):
            assert row["status"] == "error" and row[key] is None
            assert row["error"]["category"] == "unsupported" and row["error"]["code"] == code
            assert row["error"]["provenance"] == proof
    for item in executor.compute_many(batch, options=options):
        assert item.status == "error" and item.error["code"] == code
        assert item.error["provenance"] == proof


@pytest.mark.parametrize("name,override", [
    ("non_susy_tachyonic", "susy"),
    ("susy_z3", "non_susy"),
])
def test_theory_override_cannot_fabricate_a_physics_result(inputs, name, override):
    geometry, parameters = prepared(inputs, name)
    assert geometry.validate_embedding(**parameters)["status"] == "verified"
    assert geometry.embedding_profile()["invariant_supercharges"] == (0 if override == "susy" else 1)
    assert geometry.embedding_profile()["geometry_support"]["status"] == "supported"
    incompatible = orbifolder.Geometry.from_data(geometry.to_data(), theory_name=override)
    support = incompatible.embedding_profile()["geometry_support"]
    assert support["status"] == "unsupported" and support["theory"] == override
    assert support["error"]["code"] == "unsupported_theory_geometry"
    check_unsupported(geometry, dict(parameters, theory_name=override), "unsupported_theory_geometry")


def test_non_susy_torsion_distinguishes_invalid_unsupported_and_trivial(inputs):
    geometry, parameters = prepared(inputs, "non_susy_z3xz3_wl")
    matrix = [[0] * 9 for _ in range(9)]
    parameters["torsion"] = matrix
    matrix[1][2], matrix[2][1] = "1/3", "-1/3"
    check_unsupported(geometry, parameters, "unsupported_torsion_projection")
    matrix[1][2], matrix[2][1] = "1/5", "-1/5"
    invalid = geometry.validate_embedding(**parameters)
    assert invalid["status"] == "failed" and invalid["error"]["code"] == "invalid_torsion"
    for n in (0, 1):
        matrix[1][2], matrix[2][1] = n, -n
        assert geometry.validate_embedding(**parameters)["status"] == "verified"


@pytest.mark.parametrize("lattice", ["E8xE8", "Spin32"])
def test_wilson_phase_against_another_line_and_all_mask_completions(inputs, lattice):
    geometry, parameters = prepared(inputs, "susy_z3")
    profile = geometry.embedding_profile()
    assert profile["wilson_phase_pairing"] == {
        "relation_source": "wilson_relations", "slots": list(range(9)), "modulus": 2,
    }
    parameters["lattice"] = lattice
    root = [0] * 8 + [1, -1] + [0] * 6
    lines = parameters["wilson_lines"]
    lines[2] = lines[3] = [0] * 8 + [Fraction(x, 3) for x in (1, -1, 1, 1, 1, 1, 0, 0)]
    # W2 = n*root differs from W1 by a lattice element for every n.
    # The relation paired with W3 gives 2n/3. All shift pairings vanish.
    alphabet = [0, 1, 2, 3]
    masker = geometry.prepare_prefix_mask(
        embedding=parameters, slots=[4], alphabet=alphabet,
        basis=[root] + [[0] * 16] * 15, coordinate_domains=[alphabet] + [[0]] * 15,
    )
    assert masker.mask([]) == [True, False, False, True]
    for n in alphabet:
        lines[1] = [n * x for x in root]
        verdict = geometry.validate_embedding(**parameters)
        accepted = n % 3 == 0
        assert masker.is_feasible([n] + [0] * 15) == accepted
        if accepted:
            assert verdict["status"] == "verified"
            continue
        assert verdict["status"] == "unknown"
        error = orbifolder.exact_data(verdict["error"])
        assert error["code"] == "unsupported_wilson_phase"
        assert (error["relation"], error["slot"], error["slots"]) == (0, 5, [3, 4, 5])
        assert error["scaled_vector"] == lines[1] and error["value"] == Fraction(2 * n, 3)
        with pytest.raises(orbifolder.ModelError) as caught:
            geometry.build_model(**parameters).compute()
        assert caught.value.code == error["code"] and caught.value.slot == error["slot"]
        assert orbifolder.exact_data(caught.value.value) == error["value"]
