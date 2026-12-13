"""Exhaust small coupled shift/Wilson domains on every translated catalog lift."""

from collections import Counter
from fractions import Fraction
from itertools import product

import orbifolder


ACTIONS = tuple(Fraction(i, 2) for i in (-1, 0, 1, 2))
# Overlapping directions exercise the quadratic cross term.
BASIS = [[0] * 12 + [1] * 4, [0] * 11 + [1, -1] + [0] * 3] + [[0] * 16] * 14
DOMAINS = [ACTIONS] * 2 + [[0]] * 14


def check(geometry, parameters, slots, stats):
    masker = geometry.prepare_prefix_mask(
        embedding=parameters, slots=slots, alphabet=ACTIONS,
        basis=BASIS, coordinate_domains=DOMAINS,
    )
    centers = [[Fraction(x) for x in row] for row in parameters["shifts"] + parameters["wilson_lines"]]
    accepted = set()
    for a, b in product(ACTIONS, repeat=2):
        delta = [a * x + b * y for x, y in zip(*BASIS[:2], strict=True)]
        rows = centers.copy()
        for index in slots:
            rows[index] = [x + y for x, y in zip(centers[index], delta, strict=True)]
        verdict = geometry.validate_embedding(**{
            **parameters, "shifts": rows[:3], "wilson_lines": rows[3:],
        })
        stats[verdict["status"]] += 1
        stats["terminals"] += 1
        valid = verdict["status"] == "verified"
        assert masker.is_feasible([a, b] + [0] * 14) == valid, (parameters["label"], slots, a, b, verdict)
        if valid:
            accepted.add((a, b, 0))
    assert (0, 0, 0) in accepted
    # At depth two only action zero may remain, and only on a valid path.
    for depth in range(3):
        for prefix in product(ACTIONS, repeat=depth):
            expected = [any(row[:depth + 1] == prefix + (x,) for row in accepted) for x in ACTIONS]
            assert masker.mask(prefix) == expected, (parameters["label"], slots, prefix)
            stats["masks"] += 1


def main():
    stats = Counter()
    for entry in orbifolder.catalog.entries(affine=True):
        for profile in entry["coverage"]:
            geometry = orbifolder.catalog.geometry(entry["id"], profile=profile)
            parameters = orbifolder.catalog.standard_embedding(entry["id"], profile=profile)
            translations = orbifolder.exact_data(geometry.embedding_profile()["generator_translations"])
            shift = next(i for i, t in enumerate(translations) if any(t))
            lines = [3 + j for j in range(6) if any(t[j] for t in translations)]
            check(geometry, parameters, lines, stats)
            check(geometry, parameters, [shift, lines[0]], stats)
            stats["models"] += 1
    print(dict(stats))
    assert stats == {"models": 234, "terminals": 7488, "masks": 9828,
                     "failed": 5969, "verified": 1197, "unknown": 322}


if __name__ == "__main__":
    main()
