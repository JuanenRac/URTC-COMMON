<!--
=============================================================================
URTC-COMMON - docs/FAULT_SWEEPS.md
Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
GPL-3.0-or-later - see LICENSE
=============================================================================
-->

# Sweeps of the simulators: bus faults and physical sensitivity

Two tools run a whole family of simulated cases and write a report. Both are **off unless called**, **simulation only** (`evidence=simulator`: nothing here has run on a head, a rack or an iron) and **deterministic** (the same seed and the same file give the same report). Every number they use is in a JSON file next to the module, never in the code.

## Faults on the bus against the emergency stop (`urtc_common.fault_sweep`)

A scripted master (a stop, a release, heartbeats, a second stop, a bus-off, a last silence) sends its frames on `0x001` through `FaultyBus` (see `BUS_SCENARIOS.md`) to the stop-following rule of a head (`estop_follow.Node`). After every 5 ms an independent reader of the frames that were really delivered checks that a fault can only take safety away from the head, never give it:

| Rule | What it says |
|---|---|
| `stop_refused` | a stop (a trip, a heartbeat that says tripped, any malformed or short frame, a bus-off) latches the head at once |
| `silence_not_latched` | a ready head never outlives the silence of the master |
| `release_invented` | the head is ready only after a release the master really sent, never twice for one release, never from other bytes |
| `release_after_busoff` | after a bus-off, no release is accepted before a new heartbeat has been delivered |
| `release_without_heartbeat` | a release is never accepted when no heartbeat was delivered inside the timeout before it |

The sweep makes `count` scenarios for each fault kind (drop, duplicate, reorder, delay, burst loss, truncate, mute) and for the mix of all of them, and one run without faults that must reach ready and fall back to latched, or the sweep proves nothing. A scenario that breaks a rule is a **retained seed**: the report lists it and `--replay SEED --kinds KIND` runs it again.

```
python -m urtc_common.fault_sweep [--seed N] [--count N] [--kinds drop,mute] [--format md|csv|json] [--out FILE]
python -m urtc_common.fault_sweep --replay SEED --kinds truncate
```

The exit code is 0 when no rule was broken and the run without faults is alive, 1 when not, 2 for a bad argument. The timeline (when the stops, releases, bus-off and silence happen), the silence of the master (40 to 500 ms) and the default size are in `fault_sweep.json`. The tests also put a head that relaxes one rule in place of the real one (it does not latch on a malformed frame, never latches on silence, releases without a heartbeat, ignores a bus-off, accepts a release twice) and require the sweep to notice each one: a change that makes a head less safe after a fault fails the tests.

## Physical sensitivity of the simulated iron (`urtc_common.sensitivity_sweep`)

The plant is the one of `heater_sim`. The sweep heats it to a target and measures the time to reach the band, the overshoot, the error once settled and the highest temperature, for

* **one parameter at a time**: the heat capacity, the loss to the air (a tip in poor contact or a draught), the power of the element and the ambient temperature, each over its range;
* **the corners**: every combination of the two ends of the ranges, the answer to "can these tolerances add up";
* **a sensor that reads off** by some degrees, which is how a sensor that sits misaligned on the tip shows itself: the loop is right about what it reads and the tip is off by the same amount.

A case outside a limit of the file (`rise_s_max`, `overshoot_c_max`, `steady_error_c_max`, `peak_c_max`) is a **finding**, listed with its numbers. With the shipped ranges the sweep reports, among others, that a tip that loses twice the heat of the nominal one cannot reach 320 C with the modelled element, and that a sensor that reads 10 C low leaves the tip 10 C above the target.

```
python -m urtc_common.sensitivity_sweep [--target C] [--steps 2..9] [--format md|csv|json] [--out FILE] [--strict]
```

Findings are reported and the exit code is 0, unless `--strict` asks for 1. The figures are the estimates of a model for tests, not measurements; only a bench run with a real iron and a real sensor can say whether a limit is met.
