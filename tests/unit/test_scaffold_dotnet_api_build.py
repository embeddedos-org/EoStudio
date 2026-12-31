"""The dotnet-api template keeps its xUnit test out of the web project."""

from __future__ import annotations

import xml.etree.ElementTree as ET

from eostudio.core.scaffold import TemplateRegistry

FILES = TemplateRegistry().get("dotnet-api").files


def test_web_project_leaves_the_tests_out_and_has_implicit_usings():
    project = ET.fromstring(FILES["{{project_slug}}.csproj"])
    assert [node.get("Remove") for node in project.iter("Compile")] == ["Tests/**"]
    # Program.cs uses WebApplication without a using directive
    assert "using" not in FILES["Program.cs"]
    assert project.findtext(".//ImplicitUsings") == "enable"


def test_test_project_references_xunit():
    project = ET.fromstring(FILES["Tests/Tests.csproj"])
    assert "using Xunit;" in FILES["Tests/ApiTests.cs"]
    references = {node.get("Include") for node in project.iter("PackageReference")}
    assert references == {"Microsoft.NET.Test.Sdk", "xunit", "xunit.runner.visualstudio"}
