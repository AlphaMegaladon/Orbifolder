"""Recompute the release coverage from installed data with no C++ dependency."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from importlib.resources import files
import json
from pathlib import Path
import time

import orbifolder as orb

PROFILES = ("susy_e8xe8", "susy_spin32", "non_susy_so16xso16")
ROOT = Path(__file__).resolve().parents[2]
DATA = files("orbifolder")
FIELDS = ("gauge_factors", "u1_count", "massless_count", "tachyon_count", "is_anomaly_free")


def compare(key, entry, name):
    """Compare the public ID loader to an independently built explicit request."""
    model = entry["models"][name]
    source = entry["geometries"][model["theory"]]
    kwargs = orb.catalog.standard_embedding(key, profile=name)
    assert kwargs == dict(model["embedding"], theory_name=model["theory"])
    geo = orb.catalog.geometry(key, profile=name)
    explicit = orb.Geometry.from_data(source["data"], theory_name=model["theory"])
    assert geo.to_data() == explicit.to_data()
    profile = geo.embedding_profile()
    assert profile["geometry_support"]["status"] == "supported"
    assert profile == explicit.embedding_profile()
    wilson_match = all(profile[k] == source["legacy_" + k] for k in ("wilson_aliases", "wilson_orders"))
    verdict = geo.validate_embedding(**kwargs)
    assert verdict["status"] == "verified" and len(verdict["checks"]) == 45, (key, name, verdict)
    preflight = geo.gauge_algebra(**kwargs)
    direct = geo.build_model(**kwargs).compute().summary()
    assert direct["anomaly_status"] == "computed"
    assert preflight == {**{k: direct[k] for k in ("gauge_factors", "u1_count")}, "status": "verified"}
    observed = {k: direct[k] for k in FIELDS}
    observed["gauge_factors"] = sorted(observed["gauge_factors"])
    reconstruction = model.get("reconstructed_reference")
    if reconstruction:
        assert model["expected"] is None and model["reference_error"]
        assert reconstruction["noncommuting_centralizer_entries"] == 0
    expected = reconstruction["expected"] if reconstruction else model["expected"]
    assert expected == observed, (key, name, expected, observed)
    proof = dict(geometry="verified", embedding="verified", spectrum="verified",
                 comparison="reconstructed" if reconstruction else "original",
                 wilson_metadata_matches=wilson_match)
    if reconstruction:
        proof["reconstructed_oracle_sha256"] = reconstruction["oracle_sha256"]
    return direct, explicit.request(**model["embedding"]), proof


def verify(threads):
    raw = DATA.joinpath("catalog.json").read_bytes()
    source = json.loads(raw)
    entries = source["entries"]
    assert len(entries) == 138 and len({e["point_group"] for e in entries.values()}) == 17
    assert sum(e["affine"] for e in entries.values()) == 78
    results = {key: {} for key in entries}
    pairs = []
    for key, entry in entries.items():
        assert key == f'{entry["point_group"]}_{entry["lattice_variant"]}_{entry["affine_variant"]}'
        assert set(entry["models"]) == set(PROFILES)
        a, b = [entry["geometries"][t]["data"] for t in ("susy", "non_susy")]
        assert a["gram"] == b["gram"] and a["generators"][:2] == b["generators"][1:]
        assert entry["affine"] == any(any(g["translation"]) for g in a["generators"])
        pairs.extend((key, name) for name in PROFILES)
    executor = orb.Executor(threads=threads)
    start = time.monotonic()
    with ThreadPoolExecutor(max_workers=threads) as pool:
        for i in range(0, len(pairs), 24):
            chunk = pairs[i:i + 24]
            group = [pool.submit(compare, key, entries[key], name) for key, name in chunk]
            direct, requests, proofs = zip(*(task.result() for task in group), strict=True)
            rows = executor.compute_summaries(requests)
            for index, ((key, name), row, expected, proof) in enumerate(zip(chunk, rows, direct, proofs, strict=True)):
                assert row["index"] == index and row["status"] == "ok" and row["summary"] == expected, (key, name, row)
                results[key][name] = proof
            print(f"{i + len(chunk)}/{len(pairs)} verified in {time.monotonic() - start:.1f} s", flush=True)
    stats = Counter(v["comparison"] for r in results.values() for v in r.values())
    differences = [k for k, r in results.items() if not all(v["wilson_metadata_matches"] for v in r.values())]
    print(dict(stats), "Wilson metadata differences", differences)
    return dict(schema_version=1, catalog_sha256=sha256(raw).hexdigest(),
                engine_version=orb.__version__, entries=results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--write", action="store_true", help="Update the coverage file in the source package")
    args = parser.parse_args()
    result = verify(args.threads)
    if args.write:
        path = ROOT / "python/orbifolder/catalog_coverage.json"
        assert sha256(path.with_name("catalog.json").read_bytes()).hexdigest() == result["catalog_sha256"]
        path.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    else:
        assert result == json.loads(DATA.joinpath("catalog_coverage.json").read_bytes())
        assert len(orb.catalog.entries(verified="spectrum")) == 138


if __name__ == "__main__":
    main()
