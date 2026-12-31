"""A double tap needs two taps on the same target."""

from eostudio.core.prototyping.gestures import GestureRecognizer


def _gestures(*targets):
    recognizer = GestureRecognizer()
    for x, target in enumerate(targets):
        recognizer.on_touch_start(x * 80, 0, target)
        recognizer.on_touch_end(x * 80, 0, target)
    return [(event.gesture_type.value, event.target_id) for event in recognizer.get_recent_gestures()]


def test_quick_taps_on_different_keys_are_taps():
    assert _gestures("key_1", "key_2", "key_3") == [("tap", "key_1"), ("tap", "key_2"), ("tap", "key_3")]


def test_two_quick_taps_on_one_key_are_a_double_tap():
    assert _gestures("key_1", "key_1") == [("tap", "key_1"), ("double_tap", "key_1")]


def test_taps_without_a_target_still_pair_up():
    assert _gestures("", "") == [("tap", ""), ("double_tap", "")]


def test_a_tap_elsewhere_breaks_the_pair():
    assert _gestures("a", "b", "a")[-1] == ("tap", "a")
