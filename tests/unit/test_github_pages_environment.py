"""The generated GitHub Pages workflow satisfies actions/deploy-pages."""

from __future__ import annotations

from eostudio.core.deploy.deployer import DeployConfig, Deployer, DeployTarget


def test_pages_job_deploys_to_the_github_pages_environment():
    result = Deployer().deploy(DeployConfig(target=DeployTarget.GITHUB_PAGES))
    workflow = result.files_generated[".github/workflows/deploy.yml"]

    assert (
        "    environment:\n"
        "      name: github-pages\n"
        "      url: ${{ steps.deployment.outputs.page_url }}\n"
    ) in workflow
    assert "      - uses: actions/deploy-pages@v4\n        id: deployment\n" in workflow
