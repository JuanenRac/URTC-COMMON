# =============================================================================
# URTC-COMMON - a master that restarts counts its sequence from zero again
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""With the option on, a stop of a new epoch lets the new sequence in; it never releases by itself and it is off by default."""
from __future__ import annotations

from urtc_common import estop_follow as ef


def _after_restart(**options):
    node = ef.Node(**options)
    node.on_frame(0, ef.encode(ef.KIND_TRIP, 1, ef.SOURCE_BRAIN, 1, 0))
    node.on_frame(10, ef.encode(ef.KIND_ALIVE, ef.ALIVE_OK, ef.SOURCE_BRAIN, 1, 18000))
    node.on_frame(20, ef.encode(ef.KIND_ALIVE, ef.ALIVE_TRIPPED, ef.SOURCE_BRAIN, 2, 1))    # the master restarted
    return node


def test_by_default_the_old_sequence_still_rules():
    node = _after_restart()
    assert node.latched
    assert not node.on_frame(30, ef.encode(ef.KIND_RELEASE, 0, ef.SOURCE_BRAIN, 2, 2)).released


def test_with_the_option_the_new_master_can_release_after_its_heartbeat():
    node = _after_restart(resync_on_new_epoch=True)
    assert node.latched
    assert node.on_frame(30, ef.encode(ef.KIND_RELEASE, 0, ef.SOURCE_BRAIN, 2, 2)).released


def test_a_trip_of_a_new_epoch_forgets_the_old_heartbeat_too():
    node = ef.Node(resync_on_new_epoch=True)
    node.on_frame(0, ef.encode(ef.KIND_TRIP, 1, ef.SOURCE_BRAIN, 1, 0))
    node.on_frame(10, ef.encode(ef.KIND_ALIVE, ef.ALIVE_OK, ef.SOURCE_BRAIN, 1, 18000))
    node.on_frame(20, ef.encode(ef.KIND_TRIP, 1, ef.SOURCE_BRAIN, 2, 0))
    assert not node.on_frame(30, ef.encode(ef.KIND_RELEASE, 0, ef.SOURCE_BRAIN, 2, 1)).released


def test_the_same_epoch_never_resynchronises():
    node = ef.Node(resync_on_new_epoch=True)
    node.on_frame(0, ef.encode(ef.KIND_TRIP, 1, ef.SOURCE_BRAIN, 1, 0))
    node.on_frame(10, ef.encode(ef.KIND_ALIVE, ef.ALIVE_OK, ef.SOURCE_BRAIN, 1, 18000))
    node.on_frame(20, ef.encode(ef.KIND_TRIP, 1, ef.SOURCE_BRAIN, 1, 0))
    assert not node.on_frame(30, ef.encode(ef.KIND_RELEASE, 0, ef.SOURCE_BRAIN, 1, 5)).released
