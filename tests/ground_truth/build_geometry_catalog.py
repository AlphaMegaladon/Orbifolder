"""Generate the portable geometry catalogue from the two legacy C++ oracles.

Build both oracles with build_probes.sh. The archived source files and runtime
copies must match. Only the exact geometry and summary claims are written to the
catalogue. Full C++ output is read from per-model temporary files.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory

from audit_affine import EVIDENCE, ROOT, digest, dot, element_key, exact, make_model

CATALOG = ROOT / "python/orbifolder/catalog.json"
THEORIES = {
    "susy_e8xe8": ("susy", "E8xE8"),
    "susy_spin32": ("susy", "Spin32"),
    "non_susy_so16xso16": ("non_susy", "E8xE8"),
}
VARIANTS = ("susy", "non_susy")
IDENTITY = [[int(i == j) for j in range(6)] for i in range(6)]
MODEL_BLOCK = re.compile(r"^begin model[ \t]*\n.*?^end model[ \t]*(?:\n|$)", re.M | re.S)
MODEL_GEOMETRY = re.compile(r"^SpaceGroup:Geometry/Geometry_(.+)\.txt[ \t]*$", re.M)
GEOMETRY_ID = re.compile(r"^(.+)_(\d+)_(\d+)$")

# The full probe also performs cubic analyses. The catalogue needs only the
# reference geometry, spectrum, and anomaly exports from that same probe.
CATALOG_PROBE = r'''
#define main full_oracle_main
#include "oracle.cpp"
#undef main

int main(int argc, char **argv) {
    if (argc != 4) return 2;
    std::cout.rdbuf(std::cerr.rdbuf());
    std::srand(0);
    try {
        std::ofstream out(argv[3]);
        if (std::string(argv[1]) == "geometry") {
            CSpaceGroup g;
            if (!g.LoadSpaceGroup(argv[2])) throw std::runtime_error("Geometry loading failed");
            geometry(out, g);
        } else {
            std::ifstream input(argv[2]);
            std::string program;
            COrbifoldGroup group;
            if (!input || !group.LoadOrbifoldGroup(input, program) ||
                group.GetOrbifoldGroup_CheckStatus() != CheckedAndGood)
                throw std::runtime_error("Model loading/validation failed");
            COrbifold model(group);
            if (model.GetCheckStatus() != CheckedAndGood) throw std::runtime_error("Orbifold construction failed");
            out << "{\"geometry\":";
            geometry(out, model.OrbifoldGroup.GetSpaceGroup());
            out << ",\"gauge_group\":";
            gauge(out, model.StandardConfig.SymmetryGroup);
            out << ",\"spectrum\":{\"field_count\":" << model.StandardConfig.Fields.size() << '}';
            size_t tachyons = 0;
#ifdef NON_SUSY
            tachyons = model.TachyonicStandardConfig.Fields.size();
#endif
            out << ",\"tachyonic_spectrum\":{\"field_count\":" << tachyons << "},\"anomalies\":";
            anomalies(out, model);
            out << '}';
        }
        out << '\n';
        if (!out) throw std::runtime_error("Could not write oracle result");
    } catch (const std::exception& error) {
        std::cerr << "Catalogue oracle: " << error.what() << '\n';
        return 1;
    }
}
'''


@dataclass(frozen=True)
class Source:
    geometry: Path
    geometry_sha256: str
    model: str
    model_source: Path
    model_source_sha256: str


def load_sources(root, runtime):
    """Match geometries and model blocks by the archived spatial ID."""
    files = {path.stem.removeprefix("Geometry_"): path for path in (root / "Geometry").glob("Geometry_*.txt")}
    if len(files) != 138:
        raise ValueError(f"{root}: expected 138 geometry files, got {len(files)}")
    if root.name == "susy_orbifolder":
        model_files = [root / "All138SpaceGroups.txt"]
    else:
        model_files = sorted((root / "Models").rglob("*.txt"))
    sources = {}
    for model_path in model_files:
        model_source_sha256 = digest(model_path)
        for match in MODEL_BLOCK.finditer(model_path.read_text(encoding="utf-8")):
            model = match[0]
            key = MODEL_GEOMETRY.search(model)
            if key is None or key[1] not in files:
                raise ValueError(f"{model_path}: missing or unknown geometry in model block")
            label = key[1]
            if label in sources:
                raise ValueError(f"{model_path}: duplicate standard embedding for {label}")
            model = model.strip() + "\n"
            geometry = files[label]
            original_hash = digest(geometry)
            if digest(runtime / "Geometry" / geometry.name) != original_hash:
                raise ValueError(f"{label}: C++ runtime geometry differs from the original archive")
            sources[label] = Source(geometry, original_hash, model, model_path, model_source_sha256)
    if sources.keys() != files.keys():
        raise ValueError(f"{root}: missing model inputs for {sorted(files.keys() - sources.keys())}")
    return sources


def compact_rational(x):
    return int(x) if x.denominator == 1 else str(x)


def section_rows(source, section):
    return [line.split() for line in source.split(f"begin {section}\n")[1]
            .split(f"end {section}")[0].splitlines() if line.strip()]


def extract_geometry(source, geometry, build_theory):
    # The archived Cartesian basis uses rounded decimals. Recover the nearest
    # integer Gram matrix only within the archive precision. Certify the
    # resulting rational geometry against the exact integral rotations.
    basis = [[exact(x) for plane in vec for x in plane] for vec in geometry["torus_basis"]]
    if len(basis) != 6 or any(len(row) != 6 for row in basis):
        raise ValueError("the legacy torus basis is not 6x6")
    products = [[dot(a, b) for b in basis] for a in basis]
    if any(abs(x - round(x)) > Fraction(1, 10**6) for row in products for x in row):
        raise ValueError("the rounded Cartesian basis does not recover an integer Gram matrix")
    gram = [[round(x) for x in row] for row in products]

    twists = [list(map(Fraction, row)) for row in section_rows(source, "twist")]
    shifts = section_rows(source, "twist space group generators")
    indices = 2 if build_theory == "susy" else 3
    archived_translations = {}
    for row in shifts:
        if len(row) != indices + 6:
            raise ValueError("wrong number of affine generator coordinates")
        factors = tuple(map(int, row[:indices])) + (0,) * (3 - indices)
        if sum(factors) != 1 or factors.count(1) != 1:
            raise ValueError("unexpected legacy generator factors")
        archived_translations[factors] = tuple(map(Fraction, row[indices:]))
    generators = [
        {"order": order, "rotation": IDENTITY, "translation": [0] * 6, "twist": [0] * 4}
        for order in geometry["orders"]
    ]
    seen = set()
    for action in geometry["rotation_actions"]:
        factors, translation = element_key(action["generator"])
        if factors in seen or archived_translations.get(factors) != translation:
            raise ValueError("C++ affine generator disagrees with source")
        seen.add(factors)
        index = factors.index(1)
        rotation = [[exact(x) for x in row] for row in action["matrix"]]
        if len(rotation) != 6 or any(len(row) != 6 or any(x.denominator != 1 for x in row) for row in rotation):
            raise ValueError("nonintegral or malformed torus rotation")
        rotation = [list(map(int, row)) for row in rotation]
        columns = list(zip(*rotation, strict=True))
        gram_rotated = [[sum(col[k] * gram[k][l] * other[l] for k in range(6) for l in range(6))
                         for other in columns] for col in columns]
        if gram_rotated != gram:
            raise ValueError("the recovered Gram matrix is not invariant under the rotation")
        generators[index] = {
            "order": geometry["orders"][index], "rotation": rotation,
            "translation": list(map(compact_rational, translation)),
            "twist": list(map(compact_rational, twists[index])),
        }
    if seen != archived_translations.keys() or len(seen) != sum(g["order"] > 1 for g in generators):
        raise ValueError("the oracle omitted active generators")
    return {"gram": gram, "generators": generators}


def extract_embedding(model, theory, lattice):
    lines = model.splitlines()
    start = lines.index("Shifts and Wilsonlines:") + 1
    end = lines.index("end model")
    rows = [list(map(compact_rational, map(Fraction, line.split()))) for line in lines[start:end] if line.strip()]
    shift_count = 2 if theory == "susy" else 3
    if len(rows) != shift_count + 6 or any(len(row) != 16 for row in rows):
        raise ValueError("malformed gauge embedding in standard model")
    label, = (line.removeprefix("Label:").strip() for line in lines if line.startswith("Label:"))
    return {
        "label": label,
        "lattice": lattice,
        "shifts": rows[:shift_count] + [[0] * 16] * (3 - shift_count),
        "wilson_lines": rows[shift_count:],
    }


def extract_summary(oracle):
    tachyon_count = oracle["tachyonic_spectrum"]["field_count"]
    massless_count = oracle["spectrum"]["field_count"] - tachyon_count
    if massless_count < 0:
        raise ValueError("invalid C++ massless field count")
    return {
        "gauge_factors": sorted(f["algebra"] for f in oracle["gauge_group"]["factors"]),
        "u1_count": len(oracle["gauge_group"]["u1_generators"]),
        "massless_count": massless_count,
        "tachyon_count": tachyon_count,
        "is_anomaly_free": oracle["anomalies"]["check_passed"],
    }


def link_probes(build_root, output, cxx):
    wrapper = output / "catalog_probe.cpp"
    wrapper.write_text(CATALOG_PROBE, encoding="utf-8")
    binaries = {}
    for variant in VARIANTS:
        work = build_root / variant
        code = work / "source/src"
        objects = work / "build/src"
        modules = ("orbifolder", "io", "linalg", "groupTheory")
        orbifolder = sorted(p for p in (objects / "orbifolder").glob("*.o") if p.name != "main.o")
        if not orbifolder:
            raise ValueError(f"{variant}: missing legacy objects, run build_legacy.sh first")
        binary = output / variant
        subprocess.run(
            [cxx, "-std=c++11", "-O2", "-fno-fast-math", "-I", ROOT / "tests/ground_truth/probes",
             *(arg for module in modules for arg in ("-I", code / module)),
             *(["-DNON_SUSY"] if variant == "non_susy" else []), wrapper, *orbifolder,
             *(objects / module / f"lib{module}.a" for module in ("groupTheory", "linalg", "io")),
             "-lgsl", "-lgslcblas", "-lm", "-lreadline", "-o", binary],
            check=True,
        )
        binaries[variant] = binary
    return binaries


def oracle_call(source, binary, model, timeout, *, full=False, geometry_text=None):
    with TemporaryDirectory(prefix="orbifolder-catalog-") as work:
        work = Path(work)
        path = work / "Geometry" / source.geometry.name
        path.parent.mkdir()
        if geometry_text is None:
            shutil.copyfile(source.geometry, path)
        else:
            path.write_text(geometry_text, encoding="utf-8", newline="\n")
        out = work / "oracle.json"
        if model is not None:
            inp = work / "model.txt"
            inp.write_text(model, encoding="utf-8", newline="\n")
        else:
            inp = path
        if full:
            shutil.copytree(source.geometry.parents[1] / "GaugeInvariance", work / "GaugeInvariance")
        mode = [] if full else ["geometry" if model is None else "model"]
        executed = subprocess.run([binary, *mode, inp, out], cwd=work,
                                  env={**os.environ, "LC_ALL": "C"}, stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT, timeout=timeout)
        if executed.returncode:
            detail = executed.stdout.decode(errors="replace").replace(str(work) + "/", "").strip().splitlines()
            detail = [line.strip() for line in detail if line.strip()][-3:]
            raise RuntimeError(f"C++ exit {executed.returncode}: {' / '.join(detail)}")
        payload = out.read_bytes()
        geometry_sha256 = digest(path)
    return json.loads(payload), sha256(payload).hexdigest(), geometry_sha256


def geometry_record(source, geometry, variant):
    return {
        "data": extract_geometry(source.geometry.read_text(encoding="utf-8"), geometry, variant),
        "source": str(source.geometry.relative_to(ROOT)),
        "source_sha256": source.geometry_sha256,
        "legacy_wilson_orders": geometry["wilson_line_orders"],
        "legacy_wilson_aliases": geometry["wilson_line_relations"],
        "geometry_source_status": "oracle_export",
    }


def paired_archive_geometry(source, counterpart, theory, reason):
    """Recover a damaged catalogue's spatial geometry from its intact counterpart.

    The malformed centralizers and constructing-element lists are not imported.
    Match the complete Cartesian lattice and geometric generators against the
    unmodified paired archive before trusting the counterpart's exact rotations.
    """
    content = source.geometry.read_text(encoding="utf-8")
    related = (ROOT / counterpart["source"]).read_text(encoding="utf-8")

    def lattice(text):
        body = text.split("begin lattice\n")[1].split("end lattice")[0]
        return [tuple(map(Fraction, row.split())) for row in body.split("next lattice vector")[1:]]

    def spatial_generators(text, variant):
        orders = list(map(int, text.split("point group\n")[1].split("\n\n")[0].split()))
        twists = [list(map(Fraction, row)) for row in section_rows(text, "twist")]
        actions = [list(map(Fraction, row)) for row in section_rows(text, "twist space group generators")]
        if variant == "non_susy":
            if (orders.pop(0) != 2 or twists.pop(0) != [0, 1, 1, 1]
                    or actions.pop(0) != [1] + [0] * 8 or any(row[0] for row in actions)):
                raise ValueError(f"{source.geometry}: malformed archived Witten lift")
            actions = [row[1:] for row in actions]
        return orders, twists, actions

    other_theory = "susy" if theory == "non_susy" else "non_susy"
    if lattice(content) != lattice(related) or spatial_generators(content, theory) != spatial_generators(related, other_theory):
        raise ValueError(f"{source.geometry}: cannot recover spatial generators from the paired C++ archive")

    related_data = counterpart["data"]
    if theory == "non_susy":
        extra = {"order": 2, "rotation": IDENTITY, "translation": [0] * 6, "twist": [0, 1, 1, 1]}
        generators = [extra, *related_data["generators"][:2]]
    else:
        extra = {"order": 1, "rotation": IDENTITY, "translation": [0] * 6, "twist": [0] * 4}
        generators = [*related_data["generators"][1:], extra]

    orders = content.split("allowed order of Wilson lines\n")[1].split("\n\n")[0].split()
    aliases = section_rows(content, "identical WLs")
    return {
        "data": {"gram": related_data["gram"], "generators": generators},
        "source": str(source.geometry.relative_to(ROOT)),
        "source_sha256": source.geometry_sha256,
        "legacy_wilson_orders": list(map(int, orders)),
        "legacy_wilson_aliases": [] if aliases == [["none"]] else [[int(x) - 1 for x in row] for row in aliases],
        "geometry_source_status": "paired_archive",
        "geometry_source_error": str(reason),
    }


def paired_presentations(related):
    """Lift the two geometric factors by the central Witten generator."""
    sector_rows = section_rows(related, "constructing elements")
    flat = [row for row in sector_rows if row != ["new", "sector"]]
    centers = related.split("begin centralizer elements\n")[1].split("end centralizer elements")[0]
    blocks = re.findall(r"^begin data\n(.*?)^end data", centers, re.M | re.S)
    if len(flat) != len(blocks) or any(len(row) != 8 for row in flat):
        raise ValueError("the paired archive has inconsistent constructing elements or centralizers")
    constructing_lines = []
    centralizer_lines = []
    for witten in (0, 1):
        for row in sector_rows:
            constructing_lines.append(
                "new sector" if row == ["new", "sector"] else f"{witten} " + " ".join(row)
            )
        for block in blocks:
            centralizer_lines.extend(("begin data", *(f"0 {line.strip()}" for line in block.splitlines() if line.strip()),
                                      "1 0 0 0 0 0 0 0 0", "end data"))
    return "\n".join(constructing_lines), "\n".join(centralizer_lines), 2 * len(flat)


def rotation_product(a, b):
    return [[dot(row, column) for column in zip(*b, strict=True)] for row in a]


def invalid_centralizer_entries(geometry, output):
    def affine(element):
        factors, translation = element_key(element)
        rotation = IDENTITY
        for exponent, generator in zip(factors, geometry["generators"], strict=True):
            for _ in range(exponent):
                rotation = rotation_product(rotation, generator["rotation"])
        return rotation, translation

    def compose_translation(rotation, origin, offset):
        return [x + dot(row, offset) for x, row in zip(origin, rotation, strict=True)]

    constructing = [element for sector in output["constructing_elements"] for element in sector]
    violations = 0
    for element, centralizer in zip(constructing, output["centralizers"], strict=True):
        rg, tg = affine(element)
        for h in centralizer:
            rh, th = affine(h)
            if (rotation_product(rg, rh) != rotation_product(rh, rg)
                    or compose_translation(rg, tg, th) != compose_translation(rh, th, tg)):
                violations += 1
    return len(constructing), violations


def reconstruct_reference(source, counterpart, geometry, binary, model, timeout):
    original = source.geometry.read_text(encoding="utf-8")
    paired = counterpart.geometry.read_text(encoding="utf-8")
    constructing, centralizers, count = paired_presentations(paired)

    def replace_sections(reps, centers):
        text = original
        for section, rows in (("constructing elements", reps), ("centralizer elements", centers)):
            body = f"create {section}\n" if rows is None else f"begin {section}\n{rows}\nend {section}\n"
            text, replaced = re.subn(rf"^begin {section}\n.*?^end {section}\n", body, text, flags=re.M | re.S)
            if replaced != 1:
                raise ValueError(f"{source.geometry}: missing or duplicate {section} section")
        return text

    def experiment(reps, centers):
        entered = replace_sections(reps, centers)
        oracle, raw_hash, geometry_hash = oracle_call(source, binary, model, timeout, geometry_text=entered)
        size, violations = invalid_centralizer_entries(geometry["data"], oracle["geometry"])
        return {
            "geometry_input_sha256": sha256(entered.encode()).hexdigest(),
            "geometry_result_sha256": geometry_hash, "oracle_sha256": raw_hash,
            "constructing_element_count": size, "noncommuting_centralizer_entries": violations,
        }, extract_summary(oracle)

    automatic, observed_automatic = experiment(None, None)
    mixed, observed_mixed = experiment(constructing, None)
    exact_reconstruction, expected = experiment(constructing, centralizers)
    if not (automatic["constructing_element_count"] < count
            and mixed["noncommuting_centralizer_entries"] > 0
            and exact_reconstruction["constructing_element_count"] == count
            and exact_reconstruction["noncommuting_centralizer_entries"] == 0):
        raise ValueError("the reconstructed case did not establish the expected comparison")
    if experiment(constructing, centralizers) != (exact_reconstruction, expected):
        raise ValueError("reconstructed reference is not deterministic")
    return {
        **exact_reconstruction,
        "method": "paired_susy_presentations_times_central_witten_generator",
        "paired_source": str(counterpart.geometry.relative_to(ROOT)),
        "paired_source_sha256": counterpart.geometry_sha256,
        "expected": expected,
    }, {
        "all_automatic": {**automatic, "observed": observed_automatic,
                          "reason": "omits constructing sectors"},
        "automatic_centralizers": {**mixed, "observed": observed_mixed,
                                   "reason": "includes elements that do not commute with the constructing element"},
    }


def verify_frozen(label, name, model, oracle, oracle_sha256, frozen, compare_hash):
    theory, lattice = THEORIES[name]
    case = frozen["models"][f"{label}_{theory}_{lattice}_zero"]
    legacy_geometry = frozen["geometry"][case["geometry_key"]]
    expected_geometry = {
        "gram": legacy_geometry["data"]["gram"],
        "generators": [{
            **gen, "twist": list(map(compact_rational, map(exact, gen["twist"]))),
            "translation": list(map(compact_rational, map(exact, gen["translation"]))),
        } for gen in legacy_geometry["data"]["generators"]],
    }
    metadata = oracle["geometry"]
    if (model != case["model"] or compare_hash and oracle_sha256 != case["oracle_sha256"]
            or metadata["wilson_line_orders"] != legacy_geometry["legacy_wilson_orders"]
            or metadata["wilson_line_relations"] != legacy_geometry["legacy_wilson_aliases"]):
        raise ValueError(f"{label}/{name}: differs from the frozen affine input or oracle")
    for field, value in extract_summary(oracle).items():
        key = "legacy_anomaly_bool" if field == "is_anomaly_free" else field
        if case["spectrum"][key] != value:
            raise ValueError(f"{label}/{name}: frozen {field} differs")
    return expected_geometry


def reference(label, sources, binaries, timeout):
    point_group, lattice_variant, affine_variant = GEOMETRY_ID.fullmatch(label).groups()
    geometries, models = {}, {}
    for name, (theory, lattice) in THEORIES.items():
        source = sources[theory][label]
        model = make_model(source.model, theory, lattice, {})
        embedding = extract_embedding(model, theory, lattice)
        try:
            oracle, oracle_sha256, _ = oracle_call(source, binaries[theory], model, timeout)
            geometry = geometry_record(source, oracle["geometry"], theory)
            expected = extract_summary(oracle)
        except (RuntimeError, subprocess.TimeoutExpired) as error:
            geometry, expected, oracle_sha256 = None, None, None
            reason = f"C++ oracle exceeded {timeout} seconds" if isinstance(error, subprocess.TimeoutExpired) else str(error)
        else:
            reason = None
            if geometries.setdefault(theory, geometry) != geometry:
                raise ValueError(f"{label}: the gauge lattice changed the torus")

        models[name] = {
            "theory": theory, "embedding": embedding,
            "model_source": str(source.model_source.relative_to(ROOT)),
            "model_source_sha256": source.model_source_sha256,
            "model_sha256": sha256(model.encode()).hexdigest(),
            "oracle_sha256": oracle_sha256, "expected": expected,
            "reference_status": "available" if expected is not None else "unavailable",
            "reference_error": reason,
        }
    for theory in VARIANTS:
        if theory not in geometries:
            source = sources[theory][label]
            try:
                oracle, _, _ = oracle_call(source, binaries[theory], None, timeout)
            except RuntimeError as error:
                if not geometries:
                    raise ValueError(f"{label}/{theory}: geometry-only oracle failed: {error}") from error
                geometries[theory] = paired_archive_geometry(source, next(iter(geometries.values())), theory, error)
            else:
                geometries[theory] = geometry_record(source, oracle, theory)
    if label == "Z2xZ2_2_3" and geometries["non_susy"]["geometry_source_status"] == "paired_archive":
        source = sources["non_susy"][label]
        reconstructed, diagnostics = reconstruct_reference(
            source, sources["susy"][label], geometries["non_susy"], binaries["non_susy"],
            make_model(source.model, "non_susy", "E8xE8", {}), timeout,
        )
        models["non_susy_so16xso16"]["reconstructed_reference"] = reconstructed
        models["non_susy_so16xso16"]["reconstruction_diagnostics"] = diagnostics
    susy_geom, nonsusy_geom = (geometries[theory]["data"] for theory in VARIANTS)
    if susy_geom["gram"] != nonsusy_geom["gram"] or susy_geom["generators"][:2] != nonsusy_geom["generators"][1:]:
        raise ValueError(f"{label}: spatial geometry depends on the theory")
    affine = any(any(g["translation"]) for g in susy_geom["generators"])
    return label, {
        "point_group": point_group, "lattice_variant": int(lattice_variant), "affine_variant": int(affine_variant),
        "affine": affine, "geometries": geometries, "models": models,
    }


def save_catalog(path, provenance, entries):
    def dump(value):
        return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)

    with TemporaryDirectory(dir=path.parent, prefix=".orbifolder-catalog-") as temp:
        output = Path(temp) / path.name
        # A compact, independently diffable line per spatial geometry.
        with output.open("w", encoding="utf-8", newline="\n") as out:
            out.write('{"schema_version":1,"provenance":' + dump(provenance) + ',"entries":{\n')
            for index, label in enumerate(sorted(entries)):
                if index:
                    out.write(",\n")
                out.write(dump(label) + ":" + dump(entries[label]))
            out.write("\n}}\n")
        output.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build-root", type=Path, default=ROOT / "tests/ground_truth/.build")
    parser.add_argument("--output", type=Path, default=CATALOG)
    parser.add_argument("--workers", type=int, choices=range(1, 5), default=3)
    parser.add_argument("--timeout", type=int, default=180, help="seconds per model")
    parser.add_argument("--cxx", default="g++", help="C++ compiler for the compact oracle")
    args = parser.parse_args()
    build_root = args.build_root.resolve()
    sources = {
        variant: load_sources(ROOT / "legacy_cpp" / f"{variant}_orbifolder", build_root / variant / "source")
        for variant in VARIANTS
    }
    if sources["susy"].keys() != sources["non_susy"].keys():
        raise ValueError("legacy catalogues do not share the same spatial IDs")
    frozen = json.loads(EVIDENCE.read_bytes())
    # Establish the affine reference cases before extending the calculation.
    anchor_labels = ("Z2xZ2_1_2", "Z2xZ2_10_2")
    full_binary_hashes = {v: digest(build_root / v / "oracle") for v in VARIANTS}
    for label in anchor_labels:
        for name, (theory, lattice) in THEORIES.items():
            source = sources[theory][label]
            model = make_model(source.model, theory, lattice, {})
            oracle, oracle_sha256, _ = oracle_call(source, build_root / theory / "oracle", model, args.timeout, full=True)
            compare_hash = full_binary_hashes[theory] == frozen["oracle_binary_sha256"][theory]
            geometry = verify_frozen(label, name, model, oracle, oracle_sha256, frozen, compare_hash)
            extracted = geometry_record(source, oracle["geometry"], theory)
            archived = frozen["geometry"][f"{label}_{theory}"]["source_sha256"]
            if extracted["data"] != geometry or source.geometry_sha256 != archived:
                raise ValueError(f"{label}/{name}: does not reproduce the frozen geometry")
    print("Both frozen affine geometry anchors reproduced in all three theory/lattice combinations.", flush=True)

    def evaluate(label):
        result = reference(label, sources, binaries, args.timeout)
        missing = [name for name, row in result[1]["models"].items() if row["expected"] is None]
        print(f"{label}: {len(THEORIES) - len(missing)}/{len(THEORIES)} examples available"
              + (f", missing {', '.join(missing)}" if missing else ""), flush=True)
        return result

    with TemporaryDirectory(prefix="orbifolder-catalog-probes-") as work:
        binaries = link_probes(build_root, Path(work), args.cxx)
        compact_hashes = {v: digest(path) for v, path in binaries.items()}
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            entries = dict(pool.map(evaluate, sorted(sources["susy"])))

    affine_count = sum(entry["affine"] for entry in entries.values())
    if (len(entries), affine_count, len({entry["point_group"] for entry in entries.values()})) != (138, 78, 17):
        raise ValueError("unexpected catalogue size or point-group coverage")
    provenance = {
        "oracle_source_sha256": digest(ROOT / "tests/ground_truth/probes/oracle.cpp"),
        "oracle_binary_sha256": compact_hashes,
        "oracle_wrapper_sha256": sha256(CATALOG_PROBE.encode()).hexdigest(),
        "full_oracle_binary_sha256": full_binary_hashes,
        "generator_sha256": digest(Path(__file__)),
        "frozen_affine_sha256": digest(EVIDENCE),
        "gram_convention": "nearest integer Gram products within 1e-6 from the rounded Cartesian basis, with exact isometry checks",
        "model_convention": "archived standard embeddings; Spin32 uses the same shift and Wilson coordinates in the D16+ parent lattice",
        "anomaly_convention": "legacy C++ CheckAnomaly boolean for the standard embedding only",
    }
    save_catalog(args.output, provenance, entries)
    available = sum(row["expected"] is not None for entry in entries.values() for row in entry["models"].values())
    print(f"{args.output}: {len(entries)} geometries, {available}/{len(entries) * len(THEORIES)} independent C++ summaries")


if __name__ == "__main__":
    main()
