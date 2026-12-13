"""Reproduce the two affine C++ references, or audit their frozen data with a wheel."""
import argparse
from collections import Counter
from fractions import Fraction
from hashlib import sha256
from itertools import combinations, combinations_with_replacement, product
import json
from math import gcd
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "docs/evidence/affine_z2xz2_cpp_020.json"
GEOMETRIES = ("Z2xZ2_1_2", "Z2xZ2_10_2")
WILSON_HALF = ["0"] * 12 + ["1/2"] * 4
WILSON_QUARTER = ["0"] * 8 + ["1/2"] + ["1/4"] * 4 + ["0"] * 3
WILSON_ORDER_ONE = ["0"] * 12 + ["1"] * 4


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def exact(value):
    if isinstance(value, dict):
        return Fraction(value["num"], value["den"])
    return Fraction(str(value))


def element_key(element):
    return tuple(element["factors"]), tuple(map(exact, element["translation"]))


def dot(a, b):
    return sum(x * y for x, y in zip(a, b, strict=True))


def weighted_sum(coefficients, vectors, width):
    result = [Fraction(0)] * width
    for coefficient, vector in zip(coefficients, vectors, strict=True):
        result = [x + coefficient * v for x, v in zip(result, vector, strict=True)]
    return result


def import_geometry(source, geometry):
    basis = [[exact(x) for plane in vec for x in plane] for vec in geometry["torus_basis"]]
    gram = [[dot(a, b) for b in basis] for a in basis]
    assert all(x.denominator == 1 for row in gram for x in row)
    twist_lines = source.split("begin twist\n")[1].split("end twist")[0].strip().splitlines()
    twists = [list(map(str, map(Fraction, line.split()))) for line in twist_lines]
    identity = [[int(i == j) for j in range(6)] for i in range(6)]
    generators = [
        {"order": 1, "rotation": identity, "translation": [0] * 6, "twist": [0] * 4}
        for _ in range(3)
    ]
    for action in geometry["rotation_actions"]:
        factors, translation = element_key(action["generator"])
        assert sum(factors) == 1
        i = factors.index(1)
        rotation = [[exact(x) for x in row] for row in action["matrix"]]
        assert all(x.denominator == 1 for row in rotation for x in row)
        generators[i] = {
            "order": geometry["orders"][i], "twist": twists[i],
            "translation": list(map(str, translation)), "rotation": [list(map(int, row)) for row in rotation],
        }
    representatives = {
        tuple(sector[0]["factors"]): sector
        for sector in geometry["constructing_elements"] if sector
    }
    return {
        "gram": [list(map(int, row)) for row in gram], "generators": generators,
        "representatives": [
            representatives.get(factors, []) for factors in product(*(range(k) for k in geometry["orders"]))
        ],
        "centralizer_presentations": geometry["centralizers"],
    }


def phase_evidence(oracle, geometry, theory):
    group = oracle["orbifold_group"]
    shifts = [list(map(exact, row)) for row in group["shifts"]]
    twists = [list(map(exact, generator["twist"])) for generator in geometry["generators"]]
    wilsons = [list(map(exact, row)) for row in group["wilson_lines"]]
    shifts += [[Fraction(0)] * 16] * (3 - len(shifts))

    def local(record):
        factors, translation = element_key(record["element"])
        shift = [a + b for a, b in zip(
            weighted_sum(factors, shifts, 16), weighted_sum(translation, wilsons, 16), strict=True
        )]
        twist = weighted_sum(factors, twists, 4)
        assert shift == list(map(exact, record["shift"])), record
        assert twist == list(map(exact, record["twist"])), record
        return shift, twist

    def oscillator(modes, indices, twist):
        total = Fraction(0)
        for index in indices:
            mode = modes[index]
            sign = -1 if mode["complex_conjugate"] else 1
            if mode["direction"] < len(twist):
                total += sign * twist[mode["direction"]]
        return total

    left_checks = right_checks = projections = 0
    witnesses = []
    transitions = set()
    for sector in oracle["sectors"]:
        for mover in sector["right_movers"]:
            solution = sector["right_solutions"][mover["solution_index"]]
            for i in mover["weight_indices"]:
                weight = list(map(exact, solution["weights"][i]))
                for twist, phase in zip(twists[:len(mover["eigenphases"])], mover["eigenphases"], strict=True):
                    sign = 1 if theory == "susy" else -1
                    calculated = dot(weight, twist) + sign * oscillator(
                        sector["right_oscillators"], solution["excitation"]["oscillators"], twist
                    )
                    assert calculated % 1 == exact(phase), (weight, twist, phase)
                    right_checks += 1
        for brane in sector["fixed_branes"]:
            index = brane["constructing_index"]
            g = group["elements"][index]
            g_shift, g_twist = local(g)
            centralizers = group["centralizers"][index]
            locals_h = list(map(local, centralizers))
            for mover in brane["left_movers"]:
                solution = brane["left_solutions"][mover["solution_index"]]
                if not mover["weight_indices"]:
                    continue
                for i in mover["weight_indices"]:
                    weight = list(map(exact, solution["weights"][i]))
                    for h, (h_shift, h_twist), phase in zip(
                        centralizers, locals_h, mover["eigenphases"][:len(centralizers)], strict=True
                    ):
                        osci = oscillator(sector["left_oscillators"], solution["excitation"]["oscillators"], h_twist)
                        calculated = dot(weight, h_shift) - (dot(g_shift, h_shift) - dot(g_twist, h_twist)) / 2 + osci
                        assert calculated % 1 == exact(phase), (g, h, phase, calculated)
                        left_checks += 1
                        # Find representative examples in which the geometric fractions
                        # contribute to a local shift and change the left phase.
                        h_factors, h_translation = element_key(h["element"])
                        base = weighted_sum(h_factors, shifts, 16)
                        delta = dot([a - b / 2 for a, b in zip(weight, g_shift, strict=True)],
                                    [a - b for a, b in zip(h_shift, base, strict=True)]) % 1
                        pair = (tuple(sector["factors"]), h_factors)
                        if delta and any(x.denominator > 1 for x in h_translation) and pair not in transitions:
                            transitions.add(pair)
                            witnesses.append({
                                "g": g["element"], "h": h["element"], "p_shifted": list(map(str, weight)),
                                "V_g": list(map(str, g_shift)), "V_h": list(map(str, h_shift)),
                                "oscillator_phase": str(osci), "left_phase": str(calculated % 1),
                                "delta_if_including_W_h": str(delta),
                            })
            for state in brane["states"]:
                right = list(map(exact, state["right"]["eigenphases"]))
                for h, left in zip(centralizers, state["left"]["eigenphases"][:len(centralizers)], strict=True):
                    factors = h["element"]["factors"][:len(right)]
                    assert (dot(right, factors) - exact(left)) % 1 == 0
                    projections += 1
    return {
        "left_phase_comparisons": left_checks, "right_phase_comparisons": right_checks,
        "projected_state_comparisons": projections, "wilson_phase_witnesses": witnesses,
        "local_shift_comparisons": len(group["elements"]) + sum(map(len, group["centralizers"])),
    }


def local_shift_snapshot(oracle):
    """Preserve exact half-integer legacy shifts and the indexed presentation."""
    group = oracle["orbifold_group"]
    return {
        "constructing": [list(map(str, map(exact, row["shift"]))) for row in group["elements"]],
        "centralizers": [
            [list(map(str, map(exact, row["shift"]))) for row in rows] for rows in group["centralizers"]
        ],
    }


def spectrum_evidence(oracle):
    multiplets = oracle["conventions"]["multiplets"]
    factors = [factor["algebra"] for factor in oracle["gauge_group"]["factors"]]
    histogram = Counter()
    for field in oracle["spectrum"]["fields"]:
        # Native C++ factor order and conjugation labels differ from Rust.
        row = tuple(sorted((factor, abs(rep["dimension"])) for factor, rep in
                           zip(factors, field["representations"], strict=True)))
        histogram[(multiplets[field["multiplet"]], row)] += 1
    return {
        "massless_count": oracle["spectrum"]["field_count"],
        "tachyon_count": oracle["tachyonic_spectrum"]["field_count"],
        "gauge_factors": sorted(factors),
        "u1_count": len(oracle["gauge_group"]["u1_generators"]),
        "legacy_anomaly_bool": oracle["anomalies"]["check_passed"],
        "multiplet_dimension_histogram": [[kind, dims, n] for (kind, dims), n in sorted(histogram.items())],
    }


def make_model(original, variant, lattice, edits):
    lines = original.replace("Lattice:E8xE8", f"Lattice:{lattice}").splitlines()
    start = lines.index("Shifts and Wilsonlines:") + (3 if variant == "susy" else 4)
    for index, row in edits.items():
        lines[start + index] = " ".join(row)
    return "\n".join(lines) + "\n"


def make_reference(build_root, output, timeout):
    evidence = {"schema_version": 1, "geometry": {}, "models": {}, "negative_models": {}}
    evidence["oracle_source_sha256"] = digest(ROOT / "tests/ground_truth/probes/oracle.cpp")
    evidence["oracle_binary_sha256"] = {v: digest(build_root / v / "oracle") for v in ("susy", "non_susy")}
    for label in GEOMETRIES:
        for variant in ("susy", "non_susy"):
            build = build_root / variant
            source_root = ROOT / "legacy_cpp" / f"{variant}_orbifolder"
            source = source_root / "Geometry" / f"Geometry_{label}.txt"
            assert digest(source) == digest(build / "source/Geometry" / source.name)
            model_path = (source_root / "All138SpaceGroups.txt" if variant == "susy"
                          else source_root / "Models/ZNxZM_models" / f"model{label}.txt")
            original = re.search(
                rf"^begin model\nLabel:{label}\n.*?^end model(?:\n|$)",
                model_path.read_text(), re.M | re.S,
            )[0]
            key = f"{label}_{variant}"
            for lattice in ("E8xE8", "Spin32") if variant == "susy" else ("E8xE8",):
                cases = [("zero", {}, True)]
                if label == GEOMETRIES[1]:
                    cases += [("wl", {i: WILSON_HALF for i in range(3)}, True),
                              ("broken_alias", {i: WILSON_HALF for i in range(2)}, False)]
                    if variant == "susy" and lattice == "E8xE8":
                        cases += [("affine_commutator", {i: WILSON_QUARTER for i in range(3)}, False)]
                elif variant == "susy" and lattice == "E8xE8":
                    cases += [("order_one_violation", {1: WILSON_HALF}, False),
                              ("order_one_lift", {1: WILSON_ORDER_ONE}, True)]
                for profile, edits, positive in cases:
                    name = f"{key}_{lattice}_{profile}"
                    model = make_model(original, variant, lattice, edits)
                    record = {
                        "geometry_id": label, "geometry_key": key, "variant": variant, "lattice": lattice,
                        "profile": profile, "model": model, "model_sha256": sha256(model.encode()).hexdigest(),
                        "model_source": str(model_path.relative_to(ROOT)), "model_source_sha256": digest(model_path),
                    }
                    with TemporaryDirectory(prefix="orbifolder-affine-") as work:
                        path = Path(work)
                        inp, out = path / "model.txt", path / "oracle.json"
                        inp.write_text(model, encoding="utf-8", newline="\n")
                        raw = []
                        for _ in range(2):
                            result = subprocess.run(
                                [build / "oracle", inp, out], cwd=build / "source", capture_output=True,
                                timeout=timeout,
                            )
                            if positive:
                                assert result.returncode == 0, (name, result.stderr.decode())
                                raw.append(out.read_bytes())
                            else:
                                assert result.returncode == 1 and not out.exists(), (name, result.returncode)
                                assert b"Relations between Wilson lines not fulfilled" in result.stderr, result.stderr
                        if not positive:
                            evidence["negative_models"][name] = {**record, "legacy_error": "wilson_relations"}
                            continue
                        assert raw[0] == raw[1], f"non-deterministic C++ result for {name}"
                        oracle = json.loads(raw[0])
                    geo = import_geometry(source.read_text(), oracle["geometry"])
                    catalog = {
                        "source": str(source.relative_to(ROOT)), "source_sha256": digest(source),
                        "data": geo, "legacy_wilson_orders": oracle["geometry"]["wilson_line_orders"],
                        "legacy_wilson_aliases": oracle["geometry"]["wilson_line_relations"],
                    }
                    assert evidence["geometry"].setdefault(key, catalog) == catalog
                    evidence["models"][name] = {
                        **record, "oracle_sha256": sha256(raw[0]).hexdigest(),
                        "spectrum": spectrum_evidence(oracle),
                        "phases": phase_evidence(oracle, geo, variant),
                        "local_shifts": local_shift_snapshot(oracle),
                    }
                    print(name, evidence["models"][name]["spectrum"]["massless_count"], flush=True)
    output.write_text(json.dumps(evidence, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8")


def verify_scratch_snapshot(result, row):
    snapshot = result.to_data()
    group = snapshot["orbifold_group"]
    expected_shifts = row["local_shifts"]
    assert [list(map(str, map(exact, e["shift"]))) for e in group["elements"]] == expected_shifts["constructing"]
    assert [[list(map(str, map(exact, e["shift"]))) for e in c] for c in group["centralizers"]] == expected_shifts["centralizers"]
    legacy_names = {
        "ConjugateVector": "VectorCC", "HalfHyper": "Halfhyper",
        "ConjugateGravity": "GravityCC", "LeftModulus": "LCModulus", "RightModulus": "RCModulus",
        "ConjugateGauge": "bGauge", "ConjugateScalar": "bScalar",
        "LeftFermion": "LeftFermi", "RightFermion": "RightFermi",
        "Modulus": "moduli", "ConjugateModulus": "bmoduli",
    }
    histogram = Counter()
    for field in snapshot["spectrum"]["fields"]:
        kind = field["multiplet"]["kind"]
        dims = tuple(sorted((rep["algebra"], rep["dimension"]) for rep in field["representations"]))
        histogram[(legacy_names.get(kind, kind), dims)] += 1
    expected_histogram = {(kind, tuple(map(tuple, dims))): count
                          for kind, dims, count in row["spectrum"]["multiplet_dimension_histogram"]}
    assert histogram == expected_histogram, (row["geometry_id"], histogram - expected_histogram)

    for witness in row["phases"]["wilson_phase_witnesses"]:
        index = next(i for i, g in enumerate(group["elements"])
                     if element_key(g["element"]) == element_key(witness["g"]))
        h_index = next(i for i, h in enumerate(group["centralizers"][index])
                       if element_key(h["element"]) == element_key(witness["h"]))
        sector = next(s for s in snapshot["sectors"] if s["factors"] == witness["g"]["factors"])
        brane = next(b for b in sector["branes"] if element_key(b["element"]) == element_key(witness["g"]))
        expected_weight = list(map(exact, witness["p_shifted"]))
        expected_phase = exact(witness["left_phase"])
        assert any(
            exact(mover["state"]["phases"][h_index]) == expected_phase
            and any(list(map(exact, brane["left_shells"][mover["state"]["shell"]]["weights"][i])) == expected_weight
                    for i in mover["state"]["weight_indices"])
            for mover in brane["left_movers"]
        ), witness


def vector_add(left, right):
    return [a + b for a, b in zip(left, right, strict=True)]


def vector_subtract(left, right):
    return [a - b for a, b in zip(left, right, strict=True)]


def rotate(matrix, vector):
    return [dot(row, vector) for row in matrix]


def translation_relations(generators):
    """Derive the rotation and commutator columns in the torus basis."""
    units = [[int(i == j) for i in range(6)] for j in range(6)]
    rotations = [
        vector_subtract(rotate(generator["rotation"], unit), unit)
        for generator in generators for unit in units
    ]
    commutators = []
    for left, right in combinations(generators, 2):
        a = list(map(exact, left["translation"]))
        b = list(map(exact, right["translation"]))
        commutators.append(vector_subtract(
            vector_add(a, rotate(left["rotation"], b)),
            vector_add(b, rotate(right["rotation"], a)),
        ))
    return rotations + commutators


def contains_gauge_lattice(vector, lattice):
    width = 8 if lattice == "E8xE8" else 16
    for offset in range(0, 16, width):
        block = vector[offset:offset + width]
        coset = block[0] % 1
        if coset not in (0, Fraction(1, 2)) or any(x % 1 != coset for x in block):
            return False
        if sum(block) % 2:
            return False
    return True


def effective_modular_checks(generators, data, wilson_orders, *, effective=True):
    shifts = [list(map(exact, row)) for row in data["shifts"]]
    lines = [list(map(exact, row)) for row in data["wilson_lines"]]
    twists = [list(map(exact, generator["twist"])) for generator in generators] + [[0] * 4] * 6
    if effective:
        shifts = [
            vector_add(shift, weighted_sum(map(exact, generator["translation"]), lines, 16))
            for shift, generator in zip(shifts, generators, strict=True)
        ]
    rows = shifts + lines
    orders = [generator["order"] for generator in generators] + wilson_orders
    return [
        ((i, j), gcd(orders[i], orders[j]),
         gcd(orders[i], orders[j]) * (dot(rows[i], rows[j]) - dot(twists[i], twists[j])))
        for i, j in combinations_with_replacement(range(9), 2)
    ]


def check_section_products(generators, data):
    """Check all actual section products for lattice and vacuum-phase defects."""
    shifts = [list(map(exact, row)) for row in data["shifts"]]
    lines = [list(map(exact, row)) for row in data["wilson_lines"]]
    twists = [list(map(exact, generator["twist"])) for generator in generators]
    orders = [generator["order"] for generator in generators]

    def local(factors, translation):
        return (
            vector_add(weighted_sum(factors, shifts, 16), weighted_sum(translation, lines, 16)),
            weighted_sum(factors, twists, 4),
        )

    sections = {}
    for factors in product(*(range(order) for order in orders)):
        translation = [0] * 6
        for exponent, generator in reversed(tuple(zip(factors, generators, strict=True))):
            for _ in range(exponent):
                translation = vector_add(
                    list(map(exact, generator["translation"])),
                    rotate(generator["rotation"], translation),
                )
        sections[factors] = translation
    images = {factors: local(factors, translation) for factors, translation in sections.items()}
    for relation in translation_relations(generators):
        image = weighted_sum(relation, lines, 16)
        assert contains_gauge_lattice(image, data["lattice"])
        assert all(dot(image, v) % 2 == 0 for v, _ in images.values())
        assert all(dot(image, line) % 2 == 0 for line in lines)
    for (factors, translation), (other_factors, other_translation) in product(sections.items(), repeat=2):
        rotated = other_translation
        for exponent, generator in zip(factors, generators, strict=True):
            for _ in range(exponent):
                rotated = rotate(generator["rotation"], rotated)
        combined = tuple(
            (a + b) % order for a, b, order in zip(factors, other_factors, orders, strict=True)
        )
        product_image = local(combined, vector_add(translation, rotated))
        (v_a, t_a), (v_b, t_b) = images[factors], images[other_factors]
        shift_defect = vector_subtract(product_image[0], vector_add(v_a, v_b))
        twist_defect = vector_subtract(product_image[1], vector_add(t_a, t_b))
        assert contains_gauge_lattice(shift_defect, data["lattice"])
        assert all(value.denominator == 1 for value in twist_defect) and sum(twist_defect) % 2 == 0
        assert all((dot(shift_defect, v) - dot(twist_defect, t)) % 2 == 0 for v, t in images.values())
        assert all(dot(shift_defect, line) % 2 == 0 for line in lines)


def affine_relations(geometry, data):
    """Test the affine power and commutator in these two Z2 x Z2 examples."""
    identity = [[int(i == j) for j in range(6)] for i in range(6)]
    a, b = [g for g in geometry["generators"] if g["order"] == 2 and
            g["rotation"] != identity]
    ta, tb = [list(map(exact, g["translation"])) for g in (a, b)]
    assert not any(tb)

    def rotate(g):
        return [dot(row, ta) for row in g["rotation"]]

    square = [x + y for x, y in zip(ta, rotate(a), strict=True)]
    commutator = [x - y for x, y in zip(ta, rotate(b), strict=True)]
    assert square == commutator == [2 * x for x in ta]

    wilsons = [list(map(exact, row)) for row in data["wilson_lines"]]
    va = list(map(exact, data["shifts"][geometry["generators"].index(a)]))
    wa = weighted_sum(ta, wilsons, 16)
    w_square = weighted_sum(square, wilsons, 16)
    power_difference = [2 * (v + w) - w2 for v, w, w2 in zip(va, wa, w_square, strict=True)]
    commutator_shift = weighted_sum(commutator, wilsons, 16)

    return tuple(
        contains_gauge_lattice(vector, data["lattice"])
        for vector in (power_difference, commutator_shift)
    )


def check_affine_guard(geo, model):
    import orbifolder

    profile = geo.embedding_profile()
    support = profile["geometry_support"]
    assert support["status"] == "unsupported" and support["error"]["code"] == "unsupported_embedding"
    data = model.to_data()
    verdict = geo.validate_embedding(**data)
    assert verdict["status"] == "unknown" and verdict["error"]["code"] == "unsupported_embedding"
    try:
        geo.prepare_prefix_mask(embedding=data, slots=[3], alphabet=[0])
    except orbifolder.ModelError as error:
        assert error.code == "unsupported_embedding"
    else:
        raise AssertionError("an affine geometry exposed a rotation-only prefix mask")
    row, = orbifolder.Executor(threads=1).compute_summaries([model], options=orbifolder.ComputeOptions())
    assert row["summary"] is None and row["error"]["code"] == "unsupported_embedding"
    assert row["error"]["provenance"]["is_tachyon_free"] is None


def check_reference_spectrum(result, row):
    summary = result.summary()
    expected = row["spectrum"]
    summary["gauge_factors"].sort()
    for key in ("massless_count", "tachyon_count", "gauge_factors", "u1_count"):
        assert summary[key] == expected[key], (row["geometry_id"], key, summary[key], expected[key])
    assert summary["is_anomaly_free"] is True
    verify_scratch_snapshot(result, row)


def check_affine_profile(geo, catalog):
    generators = catalog["data"]["generators"]
    relations = translation_relations(generators)
    profile = geo.embedding_profile()
    assert profile["geometry_support"]["status"] == "supported", profile["geometry_support"]
    assert profile["modular_shift_basis"] == "effective"
    assert profile["wilson_orders"] == catalog["legacy_wilson_orders"]
    assert profile["wilson_aliases"] == catalog["legacy_wilson_aliases"]
    assert [list(map(exact, row)) for row in profile["generator_translations"]] == [
        list(map(exact, gen["translation"])) for gen in generators
    ]
    assert [list(map(exact, row)) for row in profile["wilson_relations"]] == relations
    return relations


def check_modular_report(geo, data, catalog):
    expected = effective_modular_checks(
        catalog["data"]["generators"], data, catalog["legacy_wilson_orders"],
    )
    assert len(expected) == 45 and all(value % 2 == 0 for _, _, value in expected)
    verdict = geo.validate_embedding(**data)
    assert verdict["status"] == "verified", verdict
    returned = [(tuple(row["indices"]), row["prefactor"], exact(row["value"]))
                for row in verdict["checks"]]
    assert returned == expected


def check_terminal(geo, data, generators, expected):
    slot = next(j for g in generators for j, t in enumerate(g["translation"]) if exact(t))
    values = list(map(exact, data["wilson_lines"][slot]))
    mask = geo.prepare_prefix_mask(
        embedding=data, slots=[3 + slot], alphabet=sorted(set(values)),
        coordinate_domains=[[value] for value in values],
    )
    assert mask.is_feasible(values) == expected


def check_equivalent_effective_shift(geo, model, catalog):
    """Keep U_a fixed while changing V_a and the order-one W2 by a root."""
    data = model.to_data()
    generators = catalog["data"]["generators"]
    orders = catalog["legacy_wilson_orders"]
    lift = [0] * 8 + [1, -1] + [0] * 6
    assert list(map(exact, generators[0]["translation"])) == [0, Fraction(1, 2), 0, 0, 0, 0]
    assert orders[1] == 1 and contains_gauge_lattice(lift, data["lattice"])
    data["shifts"][0] = [exact(v) - Fraction(d, 2) for v, d in zip(data["shifts"][0], lift, strict=True)]
    data["wilson_lines"][1] = lift
    raw = effective_modular_checks(generators, data, orders, effective=False)
    assert {pair: value for pair, _, value in raw if value % 2} == {(0, 0): 1, (0, 4): -1}
    check_modular_report(geo, data, catalog)
    check_section_products(generators, data)

    template = {**data, "wilson_lines": [[0] * 16 for _ in range(6)]}
    mask = geo.prepare_prefix_mask(
        embedding=template, slots=[4], alphabet=[0, 1, 2], basis=[lift] + [[0] * 16] * 15,
        coordinate_domains=[[0, 1, 2]] + [[0]] * 15,
    )
    assert mask.mask([]) == [False, True, False]
    for n in (0, 1, 2):
        trial = {**template, "wilson_lines": [line.copy() for line in template["wilson_lines"]]}
        trial["wilson_lines"][1] = [n * value for value in lift]
        assert mask.is_feasible([n] + [0] * 15) == (n == 1)
        assert (geo.validate_embedding(**trial)["status"] == "verified") == (n == 1)

    original = model.compute()
    alternate = geo.build_model(**{
        key: data[key] for key in ("label", "lattice", "shifts", "wilson_lines")
    }).compute()
    assert alternate.massless_count == original.massless_count == 424
    assert alternate.compact_spectrum().to_data() == original.compact_spectrum().to_data()
    standard, lifted = original.to_data(), alternate.to_data()
    assert standard["sectors"] == lifted["sectors"]
    before = standard["orbifold_group"]
    after = lifted["orbifold_group"]
    assert before["centralizers"] != after["centralizers"]
    for old_group, new_group in zip(
        [before["elements"]] + before["centralizers"],
        [after["elements"]] + after["centralizers"], strict=True,
    ):
        for old, new in zip(old_group, new_group, strict=True):
            factors, translation = element_key(old["element"])
            assert (factors, translation) == element_key(new["element"])
            expected = [(translation[1] - Fraction(factors[0], 2)) * v for v in lift]
            assert vector_subtract(list(map(exact, new["shift"])), list(map(exact, old["shift"]))) == expected
    print("order-one affine lift keeps the 424 fields and all projected states with adjusted raw shift", flush=True)


def verify_supported(evidence, orbifolder):
    executor = orbifolder.Executor(threads=1)
    for group in ("models", "negative_models"):
        for name, row in evidence[group].items():
            assert sha256(row["model"].encode()).hexdigest() == row["model_sha256"]
            catalog = evidence["geometry"][row["geometry_key"]]
            generators = catalog["data"]["generators"]
            geo = orbifolder.Geometry.from_data(catalog["data"], theory_name=row["variant"])
            relations = check_affine_profile(geo, catalog)
            model, = orbifolder.parse_legacy_models(row["model"], geo)
            data = model.to_data()
            lines = [list(map(exact, line)) for line in data["wilson_lines"]]
            invalid = []
            for relation in relations:
                gauge_image = weighted_sum(relation, lines, 16)
                if not contains_gauge_lattice(gauge_image, data["lattice"]):
                    invalid.append(([3 + i for i, x in enumerate(relation) if x], gauge_image))

            accepted = group == "models"
            assert bool(invalid) != accepted
            check_terminal(geo, data, generators, accepted)
            if accepted:
                check_modular_report(geo, data, catalog)
                check_section_products(generators, data)
                check_reference_spectrum(model.compute(), row)
                if name == "Z2xZ2_1_2_susy_E8xE8_zero":
                    check_equivalent_effective_shift(geo, model, catalog)
                print(name, "reference spectrum summary and affine phases match", flush=True)
            else:
                verdict = geo.validate_embedding(**data)
                assert verdict["status"] == "failed", verdict
                assert verdict["error"]["code"] == "wilson_relation", verdict
                assert (verdict["error"]["slots"], list(map(exact, verdict["error"]["scaled_vector"]))) in invalid
                batch, = executor.compute_summaries([model], options=orbifolder.ComputeOptions())
                assert batch["status"] == "error" and batch["summary"] is None, batch
                assert batch["error"]["code"] == "wilson_relation" and batch["error"]["stage"] == "embedding", batch
                print(name, "affine Wilson relation rejected before spectrum", flush=True)


def verify_rust(path, mode):
    import orbifolder

    evidence = json.loads(path.read_bytes())
    if mode == "supported":
        verify_supported(evidence, orbifolder)
        return
    for name, row in evidence["models"].items():
        assert sha256(row["model"].encode()).hexdigest() == row["model_sha256"]
        catalog = evidence["geometry"][row["geometry_key"]]
        geo = orbifolder.Geometry.from_data(catalog["data"], theory_name=row["variant"])
        model, = orbifolder.parse_legacy_models(row["model"], geo)
        data = model.to_data()
        assert affine_relations(catalog["data"], data) == (True, True)
        proof = geo.validate_embedding(**{key: data[key] for key in ("label", "lattice", "shifts", "wilson_lines")})
        profile = geo.embedding_profile()
        expected_rotation_orders = [2] * 6 if row["geometry_id"] == GEOMETRIES[0] else [4, 4, 4, 2, 2, 2]
        assert profile["wilson_orders"] == expected_rotation_orders
        if mode == "guard":
            check_affine_guard(geo, model)
            print(name, "affine guard confirmed", flush=True)
        elif mode != "stock":
            assert proof["status"] == "verified"
            if mode == "guard-removed" and row["profile"] == "order_one_lift":
                status, = orbifolder.Executor().compute_summaries([model], options=orbifolder.ComputeOptions())
                assert status["error"]["stage"] == "representations", status
                assert status["error"]["message"] == "Physics(Math(NonIntegral))", status
                print(name, "guard-only model fails when assembling representations", flush=True)
                continue
            check_reference_spectrum(model.compute(), row)
            print(name, "reference spectrum summary matches", flush=True)
        else:
            assert proof["status"] == "unknown" and proof["error"]["code"] == "unsupported_embedding"
            status, = orbifolder.Executor().compute_summaries([model], options=orbifolder.ComputeOptions())
            assert status["error"]["category"] == "unsupported"
            assert status["error"]["code"] == "unsupported_embedding"
            print(name, "geometry accepted; affine embedding explicitly unsupported", flush=True)
    for name, row in evidence["negative_models"].items():
        assert sha256(row["model"].encode()).hexdigest() == row["model_sha256"]
        catalog = evidence["geometry"][row["geometry_key"]]["data"]
        geo = orbifolder.Geometry.from_data(catalog, theory_name=row["variant"])
        model, = orbifolder.parse_legacy_models(row["model"], geo)
        data = model.to_data()
        assert affine_relations(catalog, data) == (True, row["profile"] == "broken_alias")
        if mode == "guard":
            check_affine_guard(geo, model)
            print(name, "affine guard confirmed for negative control", flush=True)
        if mode == "guard-removed":
            proof = geo.validate_embedding(**{key: data[key] for key in ("label", "lattice", "shifts", "wilson_lines")})
            expected = "failed" if row["profile"] == "broken_alias" else "verified"
            assert proof["status"] == expected, (name, proof)
            if expected == "verified":
                order_one = row["profile"] == "order_one_violation"
                slots = [4] if order_one else [3, 4, 5]
                coefficients = WILSON_HALF if order_one else WILSON_QUARTER
                embedding = {key: data[key] for key in ("label", "lattice", "shifts", "wilson_lines")}
                mask = geo.prepare_prefix_mask(embedding=embedding, slots=slots,
                                               alphabet=sorted(set(coefficients)),
                                               coordinate_domains=[[value] for value in coefficients])
                assert mask.is_feasible(coefficients)
                summary = model.compute().summary()
                assert summary["massless_count"] == (234 if order_one else 144)
                assert summary["is_anomaly_free"] is order_one
            print(name, "guard-only validation", proof["status"], flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, default=EVIDENCE)
    parser.add_argument("--build-root", type=Path, help="rerun the two built C++ oracles and write --evidence")
    parser.add_argument("--timeout", type=int, default=120, help="seconds per C++ model")
    parser.add_argument(
        "--mode", choices=("supported", "stock", "guard", "guard-removed", "effective-roots"), default="supported",
        help="supported affine profile, stock 0.2.0/0.2.1 guard, or one of the two historical experiments",
    )
    args = parser.parse_args()
    if args.build_root:
        make_reference(args.build_root.resolve(), args.evidence, args.timeout)
    else:
        verify_rust(args.evidence, args.mode)


if __name__ == "__main__":
    main()
