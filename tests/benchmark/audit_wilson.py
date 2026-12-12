"""Replay the non-SUSY Wilson-line evidence with the installed Orbifolder 0.2.0."""

import argparse
from collections import Counter, defaultdict
from copy import deepcopy
from fractions import Fraction as F
from functools import cache
import hashlib
import json
from math import lcm
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory

import orbifolder

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "docs" / "evidence"
ROTATION_Z4 = [[0, -1, 0, 0, 0, 0], [1, 0, 0, 0, 0, 0],
               [0, 0, 0, -1, 0, 0], [0, 0, 1, 0, 0, 0],
               [0, 0, 0, 0, -1, 0], [0, 0, 0, 0, 0, -1]]


def embedding(model):
    data = model.to_data()
    return {key: data[key] for key in ("label", "lattice", "shifts", "wilson_lines", "rules", "torsion")}


def e8_pair(vector):
    """E8 + E8 in the orthonormal coordinates used by the inputs."""
    for start in (0, 8):
        block = vector[start:start + 8]
        if block[0] % 1 not in (0, F(1, 2)):
            return False
        if any((value - block[0]) % 1 for value in block) or sum(block) % 2:
            return False
    return True


def subtract(left, right):
    return tuple(a - b for a, b in zip(left, right, strict=True))


def dot(left, right):
    return sum(a * b for a, b in zip(left, right, strict=True))


def result_evidence(result):
    summary = result.summary()
    compact = result.compact_spectrum().to_data()
    report = result.anomalies()
    actual = dict(factors=sorted(summary["gauge_factors"]), u1=summary["u1_count"],
                  massless=summary["massless_count"], tachyons=summary["tachyon_count"],
                  anomaly_free=summary["is_anomaly_free"])
    assert sorted(f["algebra"] for f in compact["gauge_group"]["factors"]) == actual["factors"]
    assert compact["massless_count"] == actual["massless"]
    assert compact["tachyon_count"] == actual["tachyons"]
    assert summary["anomaly_status"] == compact["provenance"]["anomaly_status"] == report["status"] == "computed"
    assert compact["provenance"]["is_anomaly_free"] == report["is_anomaly_free"] == actual["anomaly_free"]
    assert summary["provenance"] == compact["provenance"]
    failed = sorted({entry["check"]["kind"] for entry in report["checks"]
                     if entry["result"]["status"] == "computed" and entry["result"]["value"] is False})
    return actual, failed


def local_vector(element, rows):
    coefficients = element["factors"] + element["translation"]
    return tuple(dot(coefficients, coordinate) for coordinate in zip(*rows, strict=True))


def oscillator_contribution(shell, modes, twist):
    return sum((-1 if mode["conjugate"] else 1) * twist[mode["direction"]]
               for mode in (modes[i] for i in shell["excitation"]["oscillators"]))


def rotate_translation(element):
    return {**element, "translation": [dot(axis, element["translation"]) for axis in ROTATION_Z4]}


def conjugated_representatives(geometry, snapshot, transform):
    representatives = [
        [transform(brane["element"]) for brane in sector["branes"]]
        for sector in snapshot["geometry"]["sectors"]
    ]
    presentations = [
        [transform(element) for element in brane["centralizer_presentation"]]
        for sector in snapshot["geometry"]["sectors"] for brane in sector["branes"]
    ]
    return orbifolder.Geometry.from_data(
        {**geometry.to_data(), "representatives": representatives, "centralizer_presentations": presentations},
        theory_name="non_susy",
    )


def witten_parity(geometry, inp):
    """Odd V_Witten dot W(R e_j - e_j) makes the Witten phase ambiguous."""
    rows = orbifolder.exact_data(inp["shifts"] + inp["wilson_lines"])
    spatial_generators = orbifolder.exact_data(geometry.to_data())["generators"][1:]
    issues = []
    for generator_number, generator in enumerate(spatial_generators, 1):
        for axis, column in enumerate(zip(*generator["rotation"])):
            relation = [value - (coordinate == axis) for coordinate, value in enumerate(column)]
            shift = local_vector({"factors": [0, 0, 0], "translation": relation}, rows)
            assert e8_pair(shift)
            residue = dot(rows[0], shift)
            if residue % 2:
                issues.append((generator_number, axis, residue))
    return issues


def equalize(geometry, inp):
    control = deepcopy(inp)
    lines = control["wilson_lines"]
    original = orbifolder.exact_data(lines)
    for group in geometry.embedding_profile()["wilson_aliases"]:
        base = group[0]
        for index in group[1:]:
            assert e8_pair(subtract(original[base], original[index]))
            lines[index] = lines[base]
    return control


def projected_pairs(data, rows):
    """Reconstruct massless projection using Fraction and the published phase convention."""
    flat = 0
    generators = [entry["twist"] for entry in data["geometry"]["generators"]]
    result = {}
    for sector in data["sectors"]:
        for brane in sector["branes"]:
            element = brane["element"]
            centralizer = data["orbifold_group"]["centralizers"][flat]
            shifts = [local_vector(item["element"], rows) for item in centralizer]
            right_twists = [local_vector(item["element"], generators + [[0] * 4] * 6) for item in centralizer]
            local_shift = local_vector(element, rows)
            assert local_shift == tuple(data["orbifold_group"]["elements"][flat]["shift"])
            assert shifts == [tuple(item["shift"]) for item in centralizer]
            assert right_twists == [tuple(item["twist"]) for item in centralizer]
            flat += 1
            right = defaultdict(set)
            for shell in sector["right_shells"]:
                oscillator = [oscillator_contribution(shell, sector["right_modes"], h) for h in right_twists]
                for index, momentum in enumerate(shell["weights"]):
                    phase = tuple((dot(momentum, h) - osc) % 1 for h, osc in zip(right_twists, oscillator))
                    right[phase].add((shell["id"], index))
            expected = set()
            phases = {}
            for shell in brane["left_shells"]:
                offsets = [(-dot(local_shift, shift) + dot(sector["twist"], twist)) / 2
                           + oscillator_contribution(shell, sector["left_modes"], twist)
                           for shift, twist in zip(shifts, right_twists, strict=True)]
                for momentum in shell["weights"]:
                    phase = tuple((dot(momentum, shift) + off) % 1 for shift, off in zip(shifts, offsets))
                    left = (shell["id"], tuple(momentum))
                    phases[left] = phase
                    expected.update((left, match) for match in right.get(phase, ()))
            actual = {
                ((left["shell"], tuple(brane["left_shells"][left["shell"]]["weights"][li])), (r["shell"], ri))
                for state in brane["states"] for left, r in [(state["left"], state["right"])]
                for li in left["weight_indices"] for ri in r["weight_indices"]
            }
            assert actual == expected, (sector["factors"], brane["id"])
            key = (tuple(sector["factors"]), brane["id"])
            result[key] = (element, [item["element"] for item in centralizer], phases, actual)
    return result


def phase_change(vg, vh, delta_g, delta_h):
    """Residual after relabelling the unshifted gauge lattice momentum."""
    return ((dot(vg, delta_h) - dot(delta_g, vh) - dot(delta_g, delta_h)) / 2) % 1


def conjugation_witness(sectors, rows):
    """Compare the phase character on conjugate (g,h) pairs for the Z4 rotation."""
    for element, centralizer, _, pairs in sectors.values():
        if not pairs:
            continue
        vg = local_vector(element, rows)
        delta_g = subtract(local_vector(rotate_translation(element), rows), vg)
        assert e8_pair(delta_g)
        for h in centralizer:
            vh = local_vector(h, rows)
            delta_h = subtract(local_vector(rotate_translation(h), rows), vh)
            assert e8_pair(delta_h)
            delta = phase_change(vg, vh, delta_g, delta_h)
            if delta:
                return {"g": element, "h": h, "rotated_g": rotate_translation(element), "rotated_h": rotate_translation(h),
                        "V_g_delta_V_h": dot(vg, delta_h), "delta_V_g_V_h": dot(delta_g, vh),
                        "delta_V_g_delta_V_h": dot(delta_g, delta_h), "delta": delta}
    return None


def compare_phases(original, control, rows_a, rows_b):
    phase_a = projected_pairs(orbifolder.exact_data(original.to_data()), rows_a)
    phase_b = projected_pairs(orbifolder.exact_data(control.to_data()), rows_b)
    changes = Counter()
    witness = None
    for key, (element, hs, left_a, pairs_a) in phase_a.items():
        _, _, left_b, pairs_b = phase_b[key]
        assert left_a.keys() == left_b.keys()
        vg = local_vector(element, rows_a)
        delta_g = subtract(local_vector(element, rows_b), vg)
        assert e8_pair(delta_g)
        expected = []
        for h in hs:
            vh = local_vector(h, rows_a)
            delta_h = subtract(local_vector(h, rows_b), vh)
            assert e8_pair(delta_h)
            expected.append(phase_change(vg, vh, delta_g, delta_h))
        for left, old in left_a.items():
            assert tuple((new - prev) % 1 for new, prev in zip(left_b[left], old)) == tuple(expected)
        changes[key[0], "original"] += len(pairs_a)
        changes[key[0], "control"] += len(pairs_b)
        changes[key[0], "only_original"] += len(pairs_a - pairs_b)
        changes[key[0], "only_control"] += len(pairs_b - pairs_a)
        if witness is None and key[0][1] and pairs_b - pairs_a:
            for index, h in enumerate(hs):
                if not any(h["factors"]) and expected[index]:
                    left, right = min(pairs_b - pairs_a)
                    witness = {"sector": key[0], "brane": key[1], "g": element, "h": h,
                               "p_sh": left[1], "left_shell": left[0], "right": right,
                               "original_phase": left_a[left][index], "control_phase": left_b[left][index],
                               "delta": expected[index]}
                    break
    return dict(changes), witness, [conjugation_witness(phase_a, rows_a), conjugation_witness(phase_b, rows_b)]


def audit_z4():
    data = json.loads((EVIDENCE / "z4_wilson_020.json").read_text())
    template = json.loads((ROOT / "tests/python/model_inputs.json").read_text())["non_susy_z6_ii"]["model"]
    geometry = template["geometry"]
    geometry = {"gram": [[int(i == j) for j in range(6)] for i in range(6)],
                "generators": geometry["generators"]}
    geometry["generators"][1].update(order=4, rotation=ROTATION_Z4, twist=[0, "1/4", "1/4", "-1/2"])
    geo = orbifolder.Geometry.from_data(geometry, theory_name="non_susy")
    counts = Counter()
    phase_statuses = set()
    for number, row in enumerate(data["sample"]):
        model, = orbifolder.parse_legacy_models(row["model"], geo)
        inp = embedding(model)
        original = model.compute()
        evidence, failed = result_evidence(original)
        assert geo.validate_embedding(**inp)["status"] == "verified"
        assert evidence == row["archived"], row["key"]
        assert evidence["anomaly_free"] == (not failed)
        comparison = row["cpp_relations_omitted"]
        for key in ("factors", "u1", "massless", "tachyons"):
            assert evidence[key] == comparison[key], (row["key"], key)
        counts["recorded_cpp_boolean_disagrees"] += evidence["anomaly_free"] != comparison["anomaly_free"]

        control_input = equalize(geo, inp)
        parity = witten_parity(geo, inp)
        counts["odd_witten_pairing_passed_anomalies" if evidence["anomaly_free"]
               else "odd_witten_pairing_failed_anomalies"] += bool(parity)
        assert not witten_parity(geo, control_input)
        assert geo.validate_embedding(**control_input)["status"] == "verified"
        control = geo.build_model(**control_input).compute()
        control_evidence, control_failed = result_evidence(control)
        assert control_evidence == row["native_equalized"]
        assert control_evidence["anomaly_free"] and not control_failed
        counts["controls_shifted_massless_count"] += evidence["massless"] != control_evidence["massless"]
        counts["original_anomaly_failed"] += not evidence["anomaly_free"]
        counts["cases"] += 1

        # Use the first recorded passing and failed examples.
        if evidence["anomaly_free"] not in phase_statuses:
            phase_statuses.add(evidence["anomaly_free"])
            deltas, witness, conjugation = compare_phases(
                original, control, orbifolder.exact_data(inp["shifts"] + inp["wilson_lines"]),
                orbifolder.exact_data(control_input["shifts"] + control_input["wilson_lines"]),
            )
            print("Z4 phase case", row["key"], evidence, control_evidence, failed, flush=True)
            assert bool(witness) == bool(conjugation[0]) == (not evidence["anomaly_free"])
            assert conjugation[1] is None
            if witness:
                assert witness["original_phase"] == F(1, 2) and witness["control_phase"] == 0
            else:
                assert not any(n for (_, name), n in deltas.items() if name.startswith("only_"))
            print("  phase witness", witness, flush=True)
            print("  conjugation witnesses", conjugation, flush=True)
            print("  projected pairs by sector", deltas, flush=True)
        if number in (0, 1, 23):
            rotated = conjugated_representatives(geo, orbifolder.exact_data(original.to_data()), rotate_translation)
            assert rotated.validate_embedding(**inp)["status"] == "verified"
            changed = rotated.build_model(**inp).compute().summary()
            expected_counts = {0: 582, 1: 778, 23: 416}
            assert changed["massless_count"] == expected_counts[number]
            assert changed["is_anomaly_free"] == evidence["anomaly_free"]
            print("Z4 identical classes, rotated representatives", row["key"],
                  evidence["massless"], "->", changed["massless_count"], flush=True)
    assert counts == {
        "cases": 24, "original_anomaly_failed": 12, "controls_shifted_massless_count": 13,
        "recorded_cpp_boolean_disagrees": 11,
        "odd_witten_pairing_passed_anomalies": 1, "odd_witten_pairing_failed_anomalies": 12,
    }
    print("Z4", dict(counts), flush=True)


def translate_conjugation(element, axis, rotations):
    unit = [int(i == axis) for i in range(6)]
    rotated = unit
    for exponent, matrix in zip(element["factors"], rotations, strict=True):
        for _ in range(exponent):
            rotated = [dot(row, rotated) for row in matrix]
    return {**element, "translation": [
        coordinate + shift for coordinate, shift in zip(element["translation"], subtract(unit, rotated), strict=True)
    ]}


def phase_descent_witness(data, rows):
    """Check each spatial generator and torus unit translation on (g,h) pairs with surviving states."""
    rotations = []
    for entry in orbifolder.exact_data(data["geometry"]["generators"]):
        matrix = entry["rotation"]
        assert all(value.denominator == 1 for row in matrix for value in row)
        rotations.append([[int(value) for value in row] for row in matrix])
    denominator = lcm(*(value.denominator for row in rows for value in row))
    scaled_rows = [tuple(int(value * denominator) for value in coordinate) for coordinate in zip(*rows)]
    modulus = 2 * denominator**2

    @cache
    def shift(coefficients):
        return tuple(dot(coefficients, coordinate) for coordinate in scaled_rows)

    def coefficients(element):
        assert all(coordinate.denominator == 1 for coordinate in element["translation"])
        return tuple(element["factors"]) + tuple(int(coordinate) for coordinate in element["translation"])

    conjugators = [
        (("rotation", i), lambda element, matrix=matrix: {
            **element, "translation": [dot(row, element["translation"]) for row in matrix]
        })
        for i, matrix in enumerate(rotations)
        if any(value != int(j == k) for j, row in enumerate(matrix) for k, value in enumerate(row))
    ] + [
        (("translation", i), lambda element, i=i: translate_conjugation(element, i, rotations))
        for i in range(6)
    ]
    for geo_sector, sector in zip(data["geometry"]["sectors"], data["sectors"], strict=True):
        for brane, solved in zip(geo_sector["branes"], sector["branes"], strict=True):
            if not solved["states"]:
                continue
            g = orbifolder.exact_data(brane["element"])
            vg = shift(coefficients(g))
            for h in orbifolder.exact_data(brane["centralizer_presentation"]):
                vh = shift(coefficients(h))
                for label, conjugate in conjugators:
                    delta_g = subtract(shift(coefficients(conjugate(g))), vg)
                    delta_h = subtract(shift(coefficients(conjugate(h))), vh)
                    residual = (dot(vg, delta_h) - dot(delta_g, vh) - dot(delta_g, delta_h)) % modulus
                    if residual:
                        assert e8_pair(tuple(F(value, denominator) for value in delta_g))
                        assert e8_pair(tuple(F(value, denominator) for value in delta_h))
                        return label, g, h, F(residual, modulus)
    return None


def audit_rl():
    data = json.loads((EVIDENCE / "non_susy_wilson_audit_020.json").read_text())
    assert orbifolder.__version__ == data["engine"]
    counts = Counter()
    for name, case in data["cases"].items():
        geo = orbifolder.Geometry.from_data(case["geometry"], theory_name="non_susy", rules=[])
        for index, row in enumerate(case["models"]):
            model, = orbifolder.parse_legacy_models(row["legacy_model"], geo)
            inp = embedding(model)
            assert geo.validate_embedding(**inp)["status"] == row["embedding_status"] == "verified"
            original = model.compute()
            evidence, failed = result_evidence(original)
            assert not evidence["anomaly_free"] and failed == row["failed_check_kinds"], (name, failed)
            assert evidence["massless"] == row["massless_count"]
            assert evidence["factors"] == sorted(row["gauge_factors"])
            assert row["rl_consistency_status"] == "unknown"
            outcome = model.compute(options=orbifolder.ComputeOptions(stop_on_anomaly=True))
            assert outcome.status == "filtered" and outcome.reason == "anomaly"
            assert outcome.provenance()["is_anomaly_free"] is False
            control_input = equalize(geo, inp)
            assert geo.validate_embedding(**control_input)["status"] == "verified"
            control = geo.build_model(**control_input).compute()
            assert control.summary()["is_anomaly_free"] is True
            counts["control_massless_count_changed"] += control.massless_count != evidence["massless"]
            snapshot = original.to_data()
            witness = phase_descent_witness(snapshot, orbifolder.exact_data(inp["shifts"] + inp["wilson_lines"]))
            control_witness = phase_descent_witness(
                control.to_data(), orbifolder.exact_data(control_input["shifts"] + control_input["wilson_lines"])
            )
            assert control_witness is None
            counts["conjugation_phase_changed"] += witness is not None
            direct_probes = {"Z3xZ3_1_1": (4, 402, 752), "Z3xZ3_2_1": (0, 168, 664)}
            if index == 0 and name in direct_probes:
                axis, expected, control_expected = direct_probes[name]
                assert witness[0] == ("translation", axis) and witness[3] == F(1, 3)
                rotations = [row["rotation"] for row in orbifolder.exact_data(geo.to_data()["generators"])]
                translated = conjugated_representatives(
                    geo, orbifolder.exact_data(snapshot), lambda e: translate_conjugation(e, axis, rotations)
                )
                assert translated.validate_embedding(**inp)["status"] == "verified"
                assert translated.build_model(**inp).compute().massless_count == expected
                assert translated.build_model(**control_input).compute().massless_count == control.massless_count
                assert control.massless_count == control_expected
                print("RL non-SUSY", name, "conjugation by torus axis", axis + 1,
                      evidence["massless"], "->", expected, "control", control_expected, witness, flush=True)
            counts["odd_witten_pairing"] += bool(witten_parity(geo, inp))
            counts.update(failed)
            counts["cases"] += 1
    assert counts["cases"] == counts["control_massless_count_changed"] == 14
    assert counts["odd_witten_pairing"] == 1 and counts["conjugation_phase_changed"] == 10
    print("RL non-SUSY", dict(counts), flush=True)


def cpp_trace(report, label):
    match = re.search(r"^\s*" + re.escape(label) + r"\s*=\s*(-?\d+(?:/\d+)?)", report, re.M)
    assert match, label
    return F(match[1])


def audit_cpp(build):
    data = json.loads((EVIDENCE / "z4_wilson_020.json").read_text())
    source, oracle = build / "source", build / "oracle"
    filename = Path("Geometry/Geometry_Z4_1_1.txt")
    stock = (source / filename).read_bytes()
    diagnostic = re.sub(rb"(?<=begin identical WLs\r\n).*?(?=end identical WLs)",
                        b"none\r\n", stock, flags=re.S)
    assert hashlib.sha256(stock).hexdigest() == data["protocol"]["geometry_sha256"]
    assert hashlib.sha256(diagnostic).hexdigest() == data["protocol"]["diagnostic_geometry_sha256"]
    print("C++ oracle SHA-256", hashlib.sha256(oracle.read_bytes()).hexdigest(), flush=True)
    with TemporaryDirectory(prefix="orbifolder-z4-cpp-") as directory:
        work = Path(directory)
        (work / "Geometry").mkdir()
        shutil.copytree(source / "GaugeInvariance", work / "GaugeInvariance")
        for row in data["sample"]:
            lines = row["model"].splitlines()
            start = lines.index("Shifts and Wilsonlines:") + 4
            lines[start + 1], lines[start + 3] = lines[start], lines[start + 2]
            equalized = "\n".join(lines) + "\n"
            for key, model, geometry in (
                ("cpp_original", row["model"], stock),
                ("cpp_relations_omitted", row["model"], diagnostic),
                ("cpp_equalized", equalized, stock),
            ):
                model_path, output_path = work / "model.txt", work / "out.json"
                model_path.write_text(model, encoding="utf-8")
                (work / filename).write_bytes(geometry)
                output_path.unlink(missing_ok=True)
                result = subprocess.run([oracle, model_path, output_path], cwd=work, capture_output=True,
                                        timeout=30, text=True, check=False)
                if key == "cpp_original":
                    assert result.returncode and "Relations between Wilson lines not fulfilled" in result.stderr
                    continue
                assert not result.returncode, result.stderr
                result_data = json.loads(output_path.read_text(), parse_float=F)
                gauge = result_data["gauge_group"]
                anomalies = result_data["anomalies"]
                assert row[key] == {
                    "status": "calculated", "factors": sorted(f["algebra"] for f in gauge["factors"]),
                    "u1": len(gauge["u1_generators"]), "massless": result_data["spectrum"]["field_count"],
                    "tachyons": result_data["tachyonic_spectrum"]["field_count"],
                    "anomaly_free": anomalies["check_passed"],
                }
                expected_rows = [list(map(F, value.split())) for value in model.splitlines()[start - 3:start + 6]]
                actual_rows = result_data["orbifold_group"]
                assert expected_rows == actual_rows["shifts"] + actual_rows["wilson_lines"]
                if key == "cpp_relations_omitted":
                    for kind, witness in row["cpp_trace_witnesses"].items():
                        label = witness["label"]
                        value = cpp_trace(anomalies["report"], label)
                        assert value == F(witness.get("doublets", witness.get("trace")))
                        if kind == "mixed_universal":
                            gravity = cpp_trace(anomalies["report"], "tr Q_" + label.split(" Q_")[1])
                            assert gravity == F(witness["gravity"]) and 12 * value != gravity
                        elif kind == "witten":
                            assert value % 2
                        else:
                            assert value
    print("C++ replays", len(data["sample"]), "stock rejections,",
          2 * len(data["sample"]), "successful controls with archived results", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cpp-build", type=lambda arg: Path(arg).resolve(),
                        help="optional non-SUSY build directory containing oracle and source")
    parser.add_argument("--cpp-only", action="store_true", help="skip the native wheel comparisons")
    args = parser.parse_args()
    if args.cpp_only and args.cpp_build is None:
        parser.error("--cpp-only requires --cpp-build")
    if not args.cpp_only:
        audit_z4()
        audit_rl()
    if args.cpp_build:
        audit_cpp(args.cpp_build)
