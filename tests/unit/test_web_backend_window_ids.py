from eostudio.platform.display_backend import WindowConfig
from eostudio.platform.web_backend import WebBackend


def test_a_new_window_does_not_take_over_an_open_one():
    backend = WebBackend()
    first = backend.create_window(WindowConfig(width=100, height=100))
    second = backend.create_window(WindowConfig(width=200, height=200))
    backend.destroy_window(first)
    third = backend.create_window(WindowConfig(width=300, height=300))

    assert len({first, second, third}) == 3
    assert backend.get_window_size(second) == (200, 200)
    assert backend.get_window_size(third) == (300, 300)
