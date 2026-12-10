# =============================================================================
# URTC-COMMON - tests/test_downgrade_order.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The signed downgrade order: what it allows, what it refuses, how it travels. The seeds are throwaway test values."""
from __future__ import annotations

import hashlib

import pytest

from urtc_common import downgrade_order as dg
from urtc_common import ed25519, protocol

SEED = hashlib.sha256(b"urtc host test downgrade key v1").digest()
OTHER = hashlib.sha256(b"urtc host test downgrade other key v1").digest()
KEY = ed25519.public_key(SEED)
HW = 0x0303CC01
DIGEST = hashlib.sha256(b"an image").digest()


def test_an_order_for_any_board_allows_its_image_on_every_serial():
    order = dg.make_order(SEED, HW, DIGEST)
    assert len(order) == dg.ORDER_SIZE
    assert dg.allows(order, HW, 1, DIGEST, [KEY])
    assert dg.allows(order, HW, 0xDEADBEEF, DIGEST, [KEY])


def test_an_order_for_one_board_allows_that_board_only():
    order = dg.make_order(SEED, HW, DIGEST, target=0x1234)
    assert dg.allows(order, HW, 0x1234, DIGEST, [KEY])
    assert not dg.allows(order, HW, 0x1235, DIGEST, [KEY])


@pytest.mark.parametrize("hardware, digest, keys", [
    (HW, hashlib.sha256(b"another image").digest(), [KEY]),
    (0x0303CB01, DIGEST, [KEY]),
    (HW, DIGEST, [ed25519.public_key(OTHER)]),
    (HW, DIGEST, []),
])
def test_another_image_board_or_key_is_refused(hardware, digest, keys):
    assert not dg.allows(dg.make_order(SEED, HW, DIGEST), hardware, 7, digest, keys)


def test_the_target_cannot_be_changed_after_signing():
    order = dg.make_order(SEED, HW, DIGEST, target=0x1234)
    widened = bytes(4) + order[4:]
    assert not dg.allows(widened, HW, 0x9999, DIGEST, [KEY])


def test_the_fixed_four_bytes_of_the_earlier_bootloaders_are_not_an_order():
    assert not dg.allows(dg.MAGIC, HW, 1, DIGEST, [KEY])
    assert dg.MAGIC == protocol.MAGIC_AUTHORIZE_DOWNGRADE
    assert dg.CAN_ID == protocol.CAN_ID_AUTHORIZE_DOWNGRADE


def test_the_frames_carry_the_whole_order_in_order():
    order = dg.make_order(SEED, HW, DIGEST)
    frames = dg.chunks(order)
    assert [f[0] for f in frames] == list(range(dg.CHUNKS))
    assert all(len(f) == 8 for f in frames)
    assert b"".join(f[1:] for f in frames)[:dg.ORDER_SIZE] == order


def test_the_file_round_trips_and_refuses_anything_else():
    order = dg.make_order(SEED, HW, DIGEST)
    assert dg.decode_file(dg.encode_file(order)) == order
    for wrong in ("", "00", "zz" * dg.ORDER_SIZE, dg.encode_file(order)[:-3], " ".join(["00"] * dg.ORDER_SIZE)):
        with pytest.raises(dg.OrderError):
            dg.decode_file(wrong)
