"""The generated Express backend must have the TypeScript config its own scripts rely on."""

import json
import posixpath

from eostudio.codegen.webapp import WebAppGenerator


def _files():
    return WebAppGenerator(backend="express").generate([], "Shop")


def test_build_writes_the_file_that_start_runs():
    files = _files()
    package = json.loads(files["backend/package.json"])
    assert package["scripts"]["build"] == "tsc"
    assert "backend/tsconfig.json" in files, "tsc has no project to compile"
    options = json.loads(files["backend/tsconfig.json"])["compilerOptions"]

    source = posixpath.relpath("src/index.ts", options["rootDir"])
    built = posixpath.join(options["outDir"], source.replace(".ts", ".js"))
    assert package["scripts"]["start"] == f"node {built}"


def test_config_fits_the_source():
    files = _files()
    options = json.loads(files["backend/tsconfig.json"])["compilerOptions"]

    # "import express from 'express'" and process.env need these.
    assert "import express from 'express';" in files["backend/src/index.ts"]
    assert options["esModuleInterop"] is True
    assert options["module"] == "commonjs"
    assert "@types/node" in json.loads(files["backend/package.json"])["devDependencies"]
