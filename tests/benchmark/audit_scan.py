"""Exercise the API audit on stock 0.2.0 or a build with projection preflight."""
import argparse
import copy
from fractions import Fraction
from itertools import product
import json
from pathlib import Path
import random
import resource
import statistics
import time

import orbifolder

ROOT = Path(__file__).resolve().parents[2]


def load_inputs():
    return json.loads((ROOT / "tests/python/model_inputs.json").read_text())


def prepared(inputs, name):
    data = copy.deepcopy(inputs[name]["model"])
    data.pop("schema_version")
    geometry = orbifolder.Geometry.from_data(data.pop("geometry"), theory_name=data.pop("theory"))
    return geometry, data


def distribution(seconds):
    ordered = sorted(seconds)
    return {
        "median_ms": 1000 * statistics.median(ordered),
        "p95_nearest_rank_ms": 1000 * ordered[(95 * len(ordered) + 99) // 100 - 1],
    }


def scan_vectors(count, seed=20261211):
    rng = random.Random(seed)
    found = set()
    while len(found) < count:
        row = tuple(rng.choices(range(-1, 2), k=16))
        if row not in found:
            found.add(row)
            yield row


def valid_z3_shift(row):
    # For V=n/3 and vanishing Wilson lines: 3V is in D8 x D8
    # and 3(V^2-v^2) is even, with v^2=2/3.
    return not (sum(row[:8]) % 2 or sum(row[8:]) % 2 or sum(x * x for x in row) % 6)


def preflight(inputs):
    geometry, data = prepared(inputs, "susy_z3")
    candidates = list(scan_vectors(2048))
    mismatches = []
    accepted = 0
    elapsed = []
    for row in candidates:
        start = time.perf_counter()
        actual = geometry.validate_embedding(**{
            **data, "shifts": [[f"{x}/3" for x in row], [0] * 16, [0] * 16],
        })["status"] == "verified"
        elapsed.append(time.perf_counter() - start)
        accepted += actual
        if actual != valid_z3_shift(row):
            mismatches.append(row)
    assert not mismatches, mismatches[:5]
    return {"tested": len(candidates), "accepted": accepted, **distribution(elapsed)}


def prefix_differential(inputs):
    rng = random.Random(20261211)
    actions = [Fraction(-1, 3), Fraction(0), Fraction(1, 3)]
    terminals = list(product(actions, repeat=4))
    terminal_count = mask_count = solution_count = 0
    for name in ("susy_z3", "susy_z6_ii", "susy_z3xz3_wl"):
        geometry, defaults = prepared(inputs, name)
        for lattice, slots in (
            ("E8xE8", [0]), ("Spin32", [0]), ("E8xE8", [3, 4]),
        ):
            data = {**defaults, "lattice": lattice}
            basis = [[0] * 16 for _ in range(16)]
            for row in basis[:4]:
                for index in rng.sample(range(16), 5):
                    row[index] = rng.choice([-1, 1])
            domains = [actions] * 4 + [[Fraction(0)]] * 12
            masker = geometry.prepare_prefix_mask(
                embedding=data, slots=slots, alphabet=actions, coordinate_domains=domains, basis=basis,
            )
            originals = orbifolder.exact_data(data["shifts"] + data["wilson_lines"])
            feasible = set()
            for terminal in terminals:
                rows = [row.copy() for row in originals]
                for slot in slots:
                    rows[slot] = [
                        center + sum(coefficient * basis[i][col] for i, coefficient in enumerate(terminal))
                        for col, center in enumerate(rows[slot])
                    ]
                expected = geometry.validate_embedding(
                    **{**data, "shifts": rows[:3], "wilson_lines": rows[3:]}
                )["status"] == "verified"
                assert masker.is_feasible(terminal + (Fraction(0),) * 12) == expected
                terminal_count += 1
                if expected:
                    feasible.add(terminal)
            solution_count += len(feasible)
            for depth in range(5):
                for prefix in product(actions, repeat=depth):
                    expected = [
                        any(row[:depth + 1] == prefix + (action,) for row in feasible)
                        if depth < 4 else (not action and prefix in feasible)
                        for action in actions
                    ]
                    assert masker.mask(prefix) == expected, (name, lattice, slots, prefix)
                    mask_count += 1
    return {"terminals": terminal_count, "prefix_masks": mask_count, "accepted": solution_count}


def unsupported_input(geometry, parameters, code):
    preflight = geometry.validate_embedding(**parameters)
    assert preflight["status"] == "unknown" and preflight["error"]["code"] == code
    try:
        geometry.build_model(**parameters).compute()
    except orbifolder.ModelError as error:
        assert error.code == code and error.stage == "embedding"
        assert error.provenance["is_tachyon_free"] is None
        return {"code": error.code, "proof": error.provenance}
    raise AssertionError(f"expected {code}")


def api_probes(inputs):
    geometry, data = prepared(inputs, "non_susy_tachyonic")
    native = geometry.build_model(**data).compute()
    guarded = "geometry_support" in geometry.embedding_profile()
    keys = ("theory", "is_tachyon_free", "massless_count", "tachyon_count", "fi")
    def snapshot(result):
        return {**{key: result.summary()[key] for key in keys}, "proof": result.provenance()}

    override = dict(data, theory_name="susy")
    output = {
        "theory_override": {
            "normal": snapshot(native),
            "override": (unsupported_input(geometry, override, "unsupported_theory_geometry")
                         if guarded else snapshot(geometry.build_model(**override).compute())),
        },
        "theory_override_preflight": geometry.validate_embedding(**override)["status"],
    }
    torus, nonsusy = prepared(inputs, "non_susy_z3xz3_wl")
    torsion = [[0] * 9 for _ in range(9)]
    torsion[1][2], torsion[2][1] = "1/3", "-1/3"
    requested = dict(nonsusy, torsion=torsion)
    if guarded:
        output["non_susy_torsion"] = unsupported_input(torus, requested, "unsupported_torsion_projection")
    else:
        with_torsion = torus.build_model(**requested).compute()
        without_torsion = torus.build_model(**nonsusy).compute()
        output["non_susy_torsion"] = {
            "preflight": torus.validate_embedding(**requested)["status"],
            "identical_full_json": with_torsion.to_json() == without_torsion.to_json(),
            "provenance_keys": sorted(with_torsion.provenance()),
        }
    geometry, data = prepared(inputs, "susy_z3")
    reference = geometry.build_model(**data).compute()
    huge = copy.deepcopy(data)
    huge["shifts"][0] = orbifolder.exact_data(huge["shifts"][0])
    huge["shifts"][0][0] += 2**256
    result = geometry.build_model(**huge).compute()
    assert result.to_data()["spectrum"] == reference.to_data()["spectrum"]
    assert result.compact_spectrum().to_data() == reference.compact_spectrum().to_data()
    output["bigint_shift_compact_identical"] = True

    good = geometry.request(**data)
    malformed = geometry.request(**{**data, "shifts": []})
    invalid_data = copy.deepcopy(data)
    invalid_data["shifts"][0][0] = "1/7"
    invalid = geometry.request(**invalid_data)
    options = orbifolder.ComputeOptions()
    batch = [good, malformed, invalid, object(), good] * 3
    serial = orbifolder.Executor().compute_summaries(batch, options=options)
    assert serial == orbifolder.Executor(threads=4).compute_summaries(batch, options=options)
    assert [row["status"] for row in serial] == ["ok", "error", "error", "error", "ok"] * 3
    output["mixed_batch_identical"] = len(serial)
    limited, = orbifolder.Executor().compute_summaries(
        [good], options=orbifolder.ComputeOptions(search_nodes=0),
    )
    assert limited["error"]["category"] == "resource_limit"

    # A valid finite alphabet can still exceed the masker's fixed-width residue representation.
    denominator = 2**70 + 3
    try:
        geometry.prepare_prefix_mask(embedding=data, slots=[0], alphabet=[0, Fraction(1, denominator)])
    except orbifolder.ExecutionError as error:
        output["large_modulus_prefix"] = {"error": str(error), "category": error.category}
    else:
        output["large_modulus_prefix"] = {"status": "ok"}

    chiral = [f.id for f in reference.fields if f.to_data()["multiplet"] ==
              {"family": "susy", "kind": "LeftChiral"}]
    assert len(chiral) >= 83
    try:
        reference.superpotential(chiral[:83])
    except orbifolder.InputError as error:
        output["coupling_limit"] = {"fields": 83, "error": str(error)}
    else:
        output["coupling_limit"] = {"status": "ok"}
    return output


def throughput(inputs, count, repeats):
    geometry, data = prepared(inputs, "susy_z3")
    shifts = (row for row in scan_vectors(100_000) if valid_z3_shift(row))
    request_start = time.perf_counter()
    candidates = [
        geometry.request(**{
            **data, "label": f"audit-{index}", "shifts": [[f"{x}/3" for x in next(shifts)], [0] * 16, [0] * 16],
        })
        for index in range(count)
    ]
    construction = time.perf_counter() - request_start
    measurements = []
    reference = None
    for threads in (None, 2, 4, 8, 16):
        executor = orbifolder.Executor(threads=threads)
        rates = []
        chunks = []
        for _ in range(repeats):
            began = time.perf_counter()
            rows = []
            for offset in range(0, count, 16):
                start = time.perf_counter()
                rows.extend(executor.compute_summaries(candidates[offset:offset + 16]))
                chunks.append(time.perf_counter() - start)
            rates.append(count / (time.perf_counter() - began))
            assert all(row["status"] == "ok" for row in rows), [row for row in rows if row["status"] != "ok"]
            if reference is None:
                reference = rows
            assert rows == reference
        measurements.append({
            "threads": executor.threads, "raw_models_per_s": rates,
            "median_models_per_s": statistics.median(rates), "chunks": distribution(chunks),
        })
    return {
        "count": count, "chunk": 16, "request_ms_per_candidate": 1000 * construction / count,
        "anomaly_failed": sum(not row["summary"]["is_anomaly_free"] for row in reference),
        "measurements": measurements,
    }


def projection(inputs, mode, count, threads):
    geometry, data = prepared(inputs, "susy_z3xz3_wl")
    request = geometry.request(**data)
    executor = orbifolder.Executor(threads=threads)
    job = getattr(executor, f"compute_{mode}")
    begin = time.perf_counter()
    result = job([request] * count)
    elapsed = time.perf_counter() - begin
    assert len(result) == count
    assert all(row.ok if mode == "many" else row["status"] == "ok" for row in result)
    return {
        "mode": mode, "count": count, "threads": executor.threads,
        "seconds": elapsed, "max_rss_kib_linux": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    }


def filters(inputs, repeats):
    results = {}
    for name in ("non_susy_tachyonic", "non_susy_z3", "non_susy_z6_ii", "non_susy_z3xz3_wl"):
        geometry, data = prepared(inputs, name)
        model = geometry.build_model(**data)
        modes = (orbifolder.ComputeOptions(), orbifolder.ComputeOptions(stop_on_tachyon=True))
        samples = [[], []]
        for repeat in range(repeats + 1):
            views = [None, None]
            for index in (repeat % 2, 1 - repeat % 2):
                begin = time.perf_counter()
                views[index] = model.compute(options=modes[index])
                if repeat:
                    samples[index].append(time.perf_counter() - begin)
            if views[0].tachyon_count:
                assert views[1].reason == "tachyon" and not views[1].provenance()["is_tachyon_free"]
            else:
                assert views[0].summary() == views[1].summary()
        results[name] = dict(zip(("full", "prefilter"), map(distribution, samples), strict=True))
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("verify", "throughput", "many", "compact", "summaries", "filters"))
    parser.add_argument("--count", type=int, default=64)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--threads", type=int, default=4)
    arguments = parser.parse_args()
    inputs = load_inputs()
    if arguments.mode == "verify":
        report = {"api": api_probes(inputs), "preflight": preflight(inputs), "prefix": prefix_differential(inputs)}
    elif arguments.mode == "throughput":
        report = throughput(inputs, arguments.count, arguments.repeats)
    elif arguments.mode == "filters":
        report = filters(inputs, arguments.repeats)
    else:
        report = projection(inputs, arguments.mode, arguments.count, arguments.threads)
    print(json.dumps({"orbifolder": orbifolder.__version__, **report}, indent=2))


if __name__ == "__main__":
    main()
