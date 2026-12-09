"""TechSpec.from_dict reads back everything TechSpec.to_dict writes."""

from eostudio.core.specs.spec_engine import SpecEngine
from eostudio.core.specs.tech_spec import TechAPI, TechComponent, TechDataModel, TechSpec


def _spec() -> TechSpec:
    spec = TechSpec(project_name="Shop", architecture_overview="API and web client")
    spec.components.append(
        TechComponent(
            name="api",
            description="REST backend",
            tech_stack=["fastapi"],
            responsibilities=["orders"],
            dependencies=["db"],
            apis=[
                TechAPI(
                    method="POST",
                    path="/orders",
                    description="Create an order",
                    request_body={"item": "str"},
                    response={"id": "int"},
                    auth_required=False,
                )
            ],
            data_models=[
                TechDataModel(
                    name="Order",
                    fields=[{"name": "id", "type": "int", "description": "key"}],
                    relationships=["belongs to User"],
                    description="A placed order",
                )
            ],
            file_structure=["api/main.py"],
        )
    )
    return spec


def test_round_trip_keeps_component_dependencies_apis_and_models():
    data = _spec().to_dict()
    assert TechSpec.from_dict(data).to_dict() == data


def test_from_dict_builds_api_and_model_objects():
    comp = TechSpec.from_dict(_spec().to_dict()).components[0]
    assert comp.dependencies == ["db"]
    assert [type(a) for a in comp.apis] == [TechAPI]
    assert comp.apis[0].auth_required is False
    assert [type(m) for m in comp.data_models] == [TechDataModel]
    assert comp.data_models[0].relationships == ["belongs to User"]


def test_component_without_apis_or_models_still_loads():
    spec = TechSpec.from_dict({"project_name": "P", "components": [{"name": "web"}]})
    comp = spec.components[0]
    assert (comp.dependencies, comp.apis, comp.data_models) == ([], [], [])


def test_export_markdown_lists_apis_and_data_models():
    md = SpecEngine().export_markdown({"tech_spec": _spec().to_dict()})
    assert "`POST /orders` — Create an order (Public)" in md
    assert "#### Order" in md


def _spec_with_extra_keys() -> dict:
    data = _spec().to_dict()
    comp = data["components"][0]
    comp["apis"][0]["summary"] = "an extra key"
    comp["data_models"][0]["table"] = "orders"
    return data


def test_extra_keys_in_apis_and_models_are_ignored():
    comp = TechSpec.from_dict(_spec_with_extra_keys()).components[0]
    assert comp.apis[0].path == "/orders"
    assert comp.data_models[0].name == "Order"
    assert TechSpec.from_dict(_spec_with_extra_keys()).to_dict() == _spec().to_dict()


def test_malformed_apis_and_models_are_skipped():
    data = _spec().to_dict()
    comp = data["components"][0]
    comp["apis"] += ["GET /x", {"method": "GET"}, {"path": "/y"}]
    comp["data_models"] += [None, {"fields": []}]
    loaded = TechSpec.from_dict(data).components[0]
    assert [a.path for a in loaded.apis] == ["/orders"]
    assert [m.name for m in loaded.data_models] == ["Order"]


def test_export_markdown_with_extra_keys_does_not_raise():
    md = SpecEngine().export_markdown({"tech_spec": _spec_with_extra_keys()})
    assert "`POST /orders` — Create an order (Public)" in md


class _FakeClient:
    def __init__(self, reply: str) -> None:
        self.reply = reply

    def chat(self, messages):
        return self.reply


def test_generate_tech_spec_keeps_a_reply_with_extra_keys():
    import json

    from eostudio.core.specs.design_spec import DesignSpec

    data = _spec_with_extra_keys()
    engine = SpecEngine(llm_client=_FakeClient(json.dumps(data)))
    spec = engine.generate_tech_spec(DesignSpec(project_name="Shop"))
    assert spec.architecture_overview == "API and web client"
    assert [c.name for c in spec.components] == ["api"]
    assert spec.components[0].apis[0].path == "/orders"
