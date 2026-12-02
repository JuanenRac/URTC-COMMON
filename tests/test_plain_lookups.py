# =============================================================================
# URTC-COMMON - tests/test_plain_lookups.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Small pure lookups that the tests of the windows reach only where the graphical toolkit is installed: they are tried here with nothing but the standard library,
so a machine without the toolkit (the Linux runner) measures and checks them too."""
from __future__ import annotations

import pytest

from urtc_common import help_text as ht
from urtc_common import update_service as us


def test_the_guide_falls_back_to_english_for_an_unknown_language_and_is_empty_for_an_unknown_program():
    assert ht.guide("flasher", "klingon") == ht.GUIDES["flasher"]["english"]
    assert ht.guide("flasher", "") == ht.GUIDES["flasher"]["english"]
    assert ht.guide("nothing", "english") == ()
    for language in ht.LANGUAGES:
        assert ht.guide("tester", language) is ht.GUIDES["tester"][language]


def test_the_title_has_a_word_for_each_language_and_english_for_the_rest():
    assert {ht.title(language) for language in ht.LANGUAGES} == set(ht.TITLES.values())
    assert ht.title("klingon") == "Help" and ht.title("") == "Help" and ht.title("portuguese") == "Ajuda"


@pytest.mark.parametrize("text,expected", [("1", True), ("true", True), (" YES ", True), ("On", True), ("0", False), ("false", False), ("No", False), (" off", False),
                                           ("", None), ("maybe", None), ("2", None), ("tru", None)])
def test_an_environment_flag_is_on_off_or_not_decided(text, expected):
    assert us._env_flag({"X": text}, "X") is expected


def test_an_environment_flag_that_is_absent_is_not_decided():
    assert us._env_flag({}, "X") is None
