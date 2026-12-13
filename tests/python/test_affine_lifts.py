"""Affine power relations, section corrections, and gauge-lattice periods."""

from copy import deepcopy
from fractions import Fraction

import orbifolder
import pytest


def diagonal(entries):
    return [[value if i == j else 0 for j in range(len(entries))] for i, value in enumerate(entries)]


ROTATION_A = diagonal([1, 1, -1, -1, -1, -1])
TWIST_A = [0, 0, Fraction(1, 2), Fraction(-1, 2)]
IDENTITY = {"order": 1, "rotation": diagonal([1] * 6), "translation": [0] * 6, "twist": [0] * 4}
ROOT = [0] * 8 + [1, -1] + [0] * 6


def generator(order, rotation, translation, twist):
    return {"order": order, "rotation": rotation, "translation": translation, "twist": twist}


def standard_embedding(*twists):
    return {
        "label": "affine lift",
        "lattice": "E8xE8",
        "shifts": [twist[1:] + [0] * 13 for twist in twists] + [[0] * 16] * (3 - len(twists)),
        "wilson_lines": [[0] * 16 for _ in range(6)],
    }


def section_example(multiplier):
    quarter = Fraction(1, 4)
    twist_b = [0, Fraction(1, 2), 0, Fraction(-1, 2)]
    a = generator(2, ROTATION_A, [0, Fraction(1, 2), 0, 0, quarter, 0], TWIST_A)
    b = generator(2, diagonal([-1, -1, 1, 1, -1, -1]), [0, 0, 0, 0, quarter, 0], twist_b)
    geo = orbifolder.Geometry.from_data({"gram": diagonal([1] * 6), "generators": [a, b, IDENTITY]})
    data = standard_embedding(TWIST_A, twist_b)
    line = [multiplier * coordinate for coordinate in ROOT]
    data["wilson_lines"][4] = line
    # Keep both effective shifts equal to the spatial twists in the first E8.
    for index in (0, 1):
        data["shifts"][index] = [v - quarter * w for v, w in zip(data["shifts"][index], line, strict=True)]
    return geo, data


def terminal_feasible(geo, data, axis):
    terminal = data["wilson_lines"][axis]
    mask = geo.prepare_prefix_mask(
        embedding=data, slots=[3 + axis], alphabet=sorted(set(terminal)),
        coordinate_domains=[[value] for value in terminal],
    )
    return mask.is_feasible(terminal)


def assert_unsupported_lift(geo, data, relation, slots, scaled):
    verdict = geo.validate_embedding(**data)
    assert verdict["status"] == "unknown"
    error = orbifolder.exact_data(verdict["error"])
    assert error["category"] == "unsupported" and error["code"] == "unsupported_affine_lift"
    assert (error["relation"], error["slots"], error["scaled_vector"]) == (relation, slots, scaled)
    with pytest.raises(orbifolder.ModelError) as caught:
        geo.build_model(**data).compute()
    assert caught.value.code == error["code"] and caught.value.stage == "embedding"


def test_fractional_section_correction_can_exclude_an_embedding_with_valid_effective_shifts():
    geo, data = section_example(1)
    profile = orbifolder.exact_data(geo.embedding_profile())
    assert profile["affine_lift"]["section_corrections"] == [[0, 0, 0, 0, Fraction(-1, 2), 0]]
    assert_unsupported_lift(geo, data, 24, [7], [Fraction(-x, 2) for x in ROOT])
    assert not terminal_feasible(geo, data, 4)

    _, supported = section_example(2)
    assert geo.validate_embedding(**supported)["status"] == "verified"
    assert terminal_feasible(geo, supported, 4)


def test_affine_power_relation_can_hold_outside_the_supported_split_lift():
    # The first plane is A2. Its order-three Wilson vector is allowed by
    # the translation quotient, but the square of a shifts by 2 e1.
    gram = diagonal([2] * 6)
    for i, j in ((0, 1), (2, 3)):
        gram[i][j] = gram[j][i] = -1
    rotation_b = [
        [0, -1, 0, 0, 0, 0], [1, -1, 0, 0, 0, 0],
        [0, 0, 0, -1, 0, 0], [0, 0, 1, -1, 0, 0],
        [0, 0, 0, 0, 1, 0], [0, 0, 0, 0, 0, 1],
    ]
    twist_b = [0, Fraction(1, 3), Fraction(-1, 3), 0]
    a = generator(2, ROTATION_A, [1, 0, 0, 0, 0, 0], TWIST_A)
    b = generator(3, rotation_b, [0] * 6, twist_b)
    geo = orbifolder.Geometry.from_data({"gram": gram, "generators": [a, b, IDENTITY]})
    data = standard_embedding(TWIST_A, twist_b)
    third = Fraction(1, 3)
    line = [0] * 8 + [third, third, -2 * third] + [0] * 5
    profile = orbifolder.exact_data(geo.embedding_profile())
    assert profile["affine_lift"]["power_translations"][0] == [2, 0, 0, 0, 0, 0]
    assert profile["affine_lift"]["section_corrections"] == []
    # The genuine power relation is 2(V_a+W1)-2W1=2V_a, in E8.
    assert [2 * (v + w) - 2 * w for v, w in zip(data["shifts"][0], line, strict=True)] == [
        0, 1, -1, *([0] * 13)
    ]
    mask = geo.prepare_prefix_mask(
        embedding=data, slots=[3, 4], alphabet=[0, 1, 2, 3], basis=[line] + [[0] * 16] * 15,
        coordinate_domains=[[0, 1, 2, 3]] + [[0]] * 15,
    )
    assert mask.mask([]) == [True, False, False, True]
    for n in (0, 1, 2, 3):
        data["wilson_lines"][:2] = [[n * value for value in line] for _ in range(2)]
        if n in (1, 2):
            assert_unsupported_lift(geo, data, 21, [3], [2 * n * value for value in line])
        else:
            assert geo.validate_embedding(**data)["status"] == "verified"
        assert mask.is_feasible([n] + [0] * 15) == (n in (0, 3))


def test_affine_periods_preserve_the_compact_spectrum_with_nonzero_wilson_line():
    geo, data = section_example(2)
    periods = geo.embedding_profile()["gauge_lattice_periods"]
    # One lattice root is not necessarily a period when W enters a fractionally
    # translated section.
    moved = deepcopy(data)
    moved["wilson_lines"][4] = [3 * value for value in ROOT]
    assert geo.validate_embedding(**moved)["status"] != "verified"
    assert not terminal_feasible(geo, moved, 4)

    candidates = [data]
    for key, index, slot in (("shifts", 0, 0), ("wilson_lines", 4, 7)):
        assert isinstance(periods[slot], int) and periods[slot] > 0
        moved = deepcopy(data)
        moved[key][index] = [v + periods[slot] * w for v, w in zip(moved[key][index], ROOT, strict=True)]
        assert geo.validate_embedding(**moved)["status"] == "verified"
        assert terminal_feasible(geo, moved, 4)
        candidates.append(moved)

    original, shift_period, wilson_period = orbifolder.Executor(threads=2).compute_compact(
        [geo.request(**candidate) for candidate in candidates],
    )
    assert [row["status"] for row in (original, shift_period, wilson_period)] == ["ok"] * 3
    assert original["compact"] == shift_period["compact"] == wilson_period["compact"]
    assert original["compact"]["massless_count"] == 424


def test_free_torus_axes_have_no_gauge_lattice_period():
    a = generator(2, ROTATION_A, [0, 0, Fraction(1, 4), 0, 0, 0], TWIST_A)
    geo = orbifolder.Geometry.from_data({"gram": diagonal([1] * 6), "generators": [a, IDENTITY, IDENTITY]})
    profile = geo.embedding_profile()
    assert profile["wilson_orders"] == [None, None, 2, 2, 2, 2]
    assert [i for i, period in enumerate(profile["gauge_lattice_periods"]) if period is None] == [3, 4]
