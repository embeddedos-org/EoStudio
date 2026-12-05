"""SimulationModel.run() must start every run from a fresh state.

A scope records one sample per step and a PID block accumulates an integral.
Before this fix neither was cleared between runs, so a second run() returned
the first run's samples followed by its own, and the PID started from the
first run's integral.
"""

import random
import unittest

from eostudio.core.simulation.engine import (
    GainBlock,
    PIDBlock,
    ScopeBlock,
    SimulationModel,
    SourceBlock,
    SumBlock,
)


def _closed_loop(kp: float, ki: float, kd: float, dt: float, duration: float) -> SimulationModel:
    """Step reference -> sum(+, -) -> PID -> gain (plant) -> scope, fed back into the sum."""
    model = SimulationModel(dt=dt, duration=duration)
    model.add_block(SourceBlock(block_id="ref", name="Ref", signal_type="step", amplitude=1.0))
    model.add_block(SumBlock(block_id="err", name="Err", signs=["+", "-"]))
    model.add_block(PIDBlock(block_id="pid", name="PID", Kp=kp, Ki=ki, Kd=kd))
    model.add_block(GainBlock(block_id="plant", name="Plant", gain=0.5))
    model.add_block(ScopeBlock(block_id="out", name="Out"))
    model.add_block(ScopeBlock(block_id="u", name="Control"))
    model.connect("ref", "err")
    model.connect("out", "err")
    model.connect("err", "pid")
    model.connect("pid", "plant")
    model.connect("pid", "u")
    model.connect("plant", "out")
    return model


class TestSimulationRerun(unittest.TestCase):
    def test_second_run_has_one_run_of_samples(self) -> None:
        model = _closed_loop(1.0, 0.5, 0.0, dt=0.01, duration=2.0)
        first = model.run()
        n = first["Out"].num_samples()
        second = model.run()
        self.assertEqual(second["Out"].num_samples(), n)
        self.assertEqual(second["Out"].times, first["Out"].times)

    def test_second_run_repeats_the_first(self) -> None:
        model = _closed_loop(1.0, 2.0, 0.002, dt=0.01, duration=3.0)
        first = model.run()
        first_out = list(first["Out"].values)
        first_u = list(first["Control"].values)
        second = model.run()
        self.assertEqual(second["Out"].values, first_out)
        self.assertEqual(second["Control"].values, first_u)

    def test_first_results_are_not_changed_by_a_later_run(self) -> None:
        model = _closed_loop(1.0, 0.5, 0.0, dt=0.01, duration=1.0)
        first = model.run()
        snapshot = list(first["Out"].values)
        model.run()
        self.assertEqual(first["Out"].values, snapshot)

    def test_random_models_rerun_identically(self) -> None:
        for seed in range(100):
            rng = random.Random(seed)
            dt = rng.choice([0.005, 0.01, 0.02])
            # Gains kept in the range where this one-step-delay loop is stable.
            kp, ki, kd = rng.uniform(0, 1.5), rng.uniform(0, 2), rng.uniform(0, 0.2 * dt)
            duration = rng.uniform(1.2, 3.0)
            model = _closed_loop(kp, ki, kd, dt, duration)
            runs = [list(model.run()["Out"].values) for _ in range(3)]
            fresh = list(_closed_loop(kp, ki, kd, dt, duration).run()["Out"].values)
            self.assertTrue(all(abs(v) < 10 for v in fresh), f"seed {seed}: unstable loop")
            for i, values in enumerate(runs):
                self.assertEqual(values, fresh, f"seed {seed}, run {i + 1}")


if __name__ == "__main__":
    unittest.main()
