"""VideoCompositor.create_layer must give every live layer its own id."""

import random

from eostudio.core.video.compositor import Layer, LayerType, VideoCompositor


def _ids(comp):
    return [layer.id for layer in comp.layers]


class TestCompositorLayerIds:
    def test_ids_still_start_at_layer_0(self):
        comp = VideoCompositor()
        a = comp.create_layer("A", LayerType.TEXT)
        b = comp.add_text_layer("B")
        assert (a.id, b.id) == ("layer_0", "layer_1")

    def test_create_after_remove_gets_a_new_id(self):
        comp = VideoCompositor()
        first = comp.create_layer("A", LayerType.TEXT)
        second = comp.create_layer("B", LayerType.TEXT)
        comp.remove_layer(first.id)
        third = comp.create_layer("C", LayerType.TEXT)
        assert third.id != second.id
        assert len(set(_ids(comp))) == len(comp.layers) == 2

    def test_remove_layer_removes_only_that_layer(self):
        comp = VideoCompositor()
        first = comp.add_text_layer("Title")
        second = comp.add_text_layer("Subtitle")
        comp.remove_layer(first.id)
        third = comp.add_text_layer("Footer")
        comp.remove_layer(third.id)
        assert comp.layers == [second]

    def test_move_layer_moves_the_named_layer(self):
        comp = VideoCompositor()
        first = comp.create_layer("A", LayerType.TEXT)
        comp.create_layer("B", LayerType.TEXT)
        comp.remove_layer(first.id)
        third = comp.create_layer("C", LayerType.TEXT)
        comp.move_layer(third.id, 0)
        assert comp.layers[0] is third

    def test_id_of_an_added_layer_is_not_reused(self):
        comp = VideoCompositor()
        comp.add_layer(Layer(id="layer_1", name="custom", layer_type=LayerType.IMAGE))
        made = [comp.create_layer(f"L{i}", LayerType.TEXT) for i in range(3)]
        assert "layer_1" not in [m.id for m in made]
        assert len(set(_ids(comp))) == len(comp.layers) == 4

    def test_random_create_remove_sequences_keep_ids_unique(self):
        for seed in range(200):
            rng = random.Random(seed)
            comp = VideoCompositor()
            for _ in range(rng.randint(1, 40)):
                if comp.layers and rng.random() < 0.4:
                    comp.remove_layer(rng.choice(comp.layers).id)
                else:
                    comp.create_layer("L", rng.choice(list(LayerType)))
                ids = _ids(comp)
                assert len(ids) == len(set(ids)), f"seed {seed}: duplicate ids {ids}"
