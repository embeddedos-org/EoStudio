"""A saved API collection loads back with its requests' descriptions."""

import json

from eostudio.core.devtools.api_client import APIClient, APICollection, APIRequest, HTTPMethod


def _collection() -> APICollection:
    return APICollection(
        name="Shop",
        requests=[
            APIRequest(
                method=HTTPMethod.POST,
                url="https://api.example.com/orders",
                headers={"Accept": "application/json"},
                body={"item": 1},
                name="Create order",
                description="Places an order for the signed-in user.",
            ),
            APIRequest(url="https://api.example.com/health", name="Health"),
        ],
    )


def test_round_trip_keeps_request_descriptions():
    data = _collection().to_dict()
    loaded = APICollection.from_dict(data)
    assert [r.description for r in loaded.requests] == [
        "Places an order for the signed-in user.",
        "",
    ]
    assert loaded.to_dict() == data


def test_old_files_without_description_still_load():
    data = _collection().to_dict()
    for r in data["requests"]:
        r.pop("description", None)
    loaded = APICollection.from_dict(data)
    assert [r.description for r in loaded.requests] == ["", ""]


def test_openapi_descriptions_survive_save_and_load(tmp_path):
    spec = {
        "openapi": "3.0.0",
        "info": {"title": "Shop"},
        "servers": [{"url": "https://api.example.com"}],
        "paths": {"/orders": {"post": {"summary": "Create order", "description": "Places an order."}}},
    }
    spec_path = tmp_path / "openapi.json"
    spec_path.write_text(json.dumps(spec))
    client = APIClient()
    col = client.import_openapi(str(spec_path))
    saved = tmp_path / "shop.json"
    client.save_collection(col, str(saved))
    assert client.load_collection(str(saved)).requests[0].description == "Places an order."
