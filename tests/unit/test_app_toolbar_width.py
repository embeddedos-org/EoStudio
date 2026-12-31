from eostudio.gui.app import EoStudioApp


class RecordingBackend:
    """Records rectangles instead of drawing them, so no display is needed."""

    def __init__(self, width, height):
        self.size = width, height
        self.rectangles = []

    def get_window_size(self, window_id):
        return self.size

    def draw_rect(self, window_id, x, y, w, h, color, filled=True):
        self.rectangles.append((x, y, w, h))

    def draw_text(self, *args, **kwargs):
        pass


def test_the_toolbar_is_as_wide_as_the_window():
    for width in (800, 1280, 1920):
        app = EoStudioApp()
        app._backend = RecordingBackend(width, 700)
        app._draw_toolbar()
        assert app._backend.rectangles[0] == (0, 0, width, 40)
