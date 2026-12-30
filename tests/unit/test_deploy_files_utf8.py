"""Deployment files must be UTF-8 whatever the platform's default encoding is."""

import builtins

import pytest

from eostudio.core.deploy import deployer
from eostudio.core.deploy.deployer import DeployConfig, Deployer, DeployTarget


@pytest.mark.parametrize("project_name", ["my-app", "магазин"])
@pytest.mark.parametrize("target", list(DeployTarget))
def test_files_are_written_as_utf8(monkeypatch, tmp_path, target, project_name):
    def windows_open(file, mode="r", *args, encoding=None, **kwargs):
        return builtins.open(file, mode, *args, encoding=encoding or "cp1252", **kwargs)

    monkeypatch.setattr(deployer, "open", windows_open, raising=False)
    result = Deployer().deploy(DeployConfig(target=target, project_name=project_name))

    written = Deployer().write_files(result, str(tmp_path))

    assert len(written) == len(result.files_generated)
    for name, content in result.files_generated.items():
        assert (tmp_path / name).read_bytes().decode("utf-8").replace("\r\n", "\n") == content
