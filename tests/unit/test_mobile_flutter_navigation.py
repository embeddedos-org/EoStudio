"""Every screen of the mobile-flutter export can be reached."""

import re

from eostudio.codegen.mobile import MobileAppGenerator

GO_ROUTER = "import 'package:go_router/go_router.dart';"


def _generate(*names):
    return MobileAppGenerator("flutter").generate([{"name": n, "components": []} for n in names])


def test_buttons_open_the_registered_routes():
    files = _generate("Home", "Order details", "Settings")
    routes = re.findall(r"path: '([^']+)'", files["lib/main.dart"])
    assert routes == ["/", "/order_details", "/settings"]
    for own, name in zip(routes, ("home", "order_details", "settings")):
        source = files[f"lib/screens/{name}_screen.dart"]
        assert re.findall(r"context\.push\('([^']+)'\)", source) == [r for r in routes if r != own]
        assert GO_ROUTER in source


def test_single_screen_has_no_buttons():
    source = _generate("Home")["lib/screens/home_screen.dart"]
    assert "context.push" not in source
    assert GO_ROUTER not in source
