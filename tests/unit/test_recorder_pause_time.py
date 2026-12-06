"""ScreenRecorder must not count time spent paused as recording time."""

import random

import pytest

from eostudio.core.video import recorder as recorder_module
from eostudio.core.video.recorder import RecordingConfig, RecordingState, ScreenRecorder


class FakeClock:
    def __init__(self, now: float = 1000.0) -> None:
        self.now = now

    def time(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


@pytest.fixture
def clock(monkeypatch):
    fake = FakeClock()
    monkeypatch.setattr(recorder_module.time, "time", fake.time)
    return fake


class TestRecorderPauseTime:
    def test_unpaused_timestamps_unchanged(self, clock):
        rec = ScreenRecorder()
        rec.start()
        clock.advance(1.5)
        assert rec.capture_frame({}).timestamp == pytest.approx(1.5)

    def test_timestamps_skip_the_pause(self, clock):
        rec = ScreenRecorder()
        rec.start()
        clock.advance(2.0)
        rec.capture_frame({})
        rec.pause()
        clock.advance(30.0)
        rec.resume()
        clock.advance(1.0)
        frame = rec.capture_frame({})
        assert frame.timestamp == pytest.approx(3.0)
        assert rec.duration == pytest.approx(1.0)

    def test_long_pause_does_not_hit_max_duration(self, clock):
        rec = ScreenRecorder(RecordingConfig(max_duration=60.0))
        rec.start()
        clock.advance(10.0)
        rec.capture_frame({})
        rec.pause()
        clock.advance(120.0)
        rec.resume()
        clock.advance(1.0)
        frame = rec.capture_frame({})
        assert frame is not None
        assert rec.state == RecordingState.RECORDING

    def test_max_duration_still_counts_recorded_time(self, clock):
        rec = ScreenRecorder(RecordingConfig(max_duration=60.0))
        rec.start()
        rec.pause()
        clock.advance(5.0)
        rec.resume()
        clock.advance(61.0)
        assert rec.capture_frame({}) is None
        assert rec.state == RecordingState.STOPPED

    def test_restart_forgets_earlier_pauses(self, clock):
        rec = ScreenRecorder()
        rec.start()
        rec.pause()
        clock.advance(50.0)
        rec.resume()
        rec.stop()
        rec.start()
        clock.advance(2.0)
        assert rec.capture_frame({}).timestamp == pytest.approx(2.0)

    def test_random_pause_patterns(self, clock):
        for seed in range(200):
            rng = random.Random(seed)
            rec = ScreenRecorder(RecordingConfig(max_duration=1e9))
            rec.start()
            recorded = 0.0
            for _ in range(rng.randint(1, 30)):
                step = rng.uniform(0.0, 5.0)
                if rng.random() < 0.3:
                    rec.pause()
                    clock.advance(step)
                    rec.resume()
                else:
                    clock.advance(step)
                    recorded += step
                    frame = rec.capture_frame({})
                    assert frame.timestamp == pytest.approx(recorded), f"seed {seed}"
