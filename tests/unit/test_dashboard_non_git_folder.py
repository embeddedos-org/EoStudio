"""The dashboards report no git state for a folder outside a repository."""

from eostudio.core.ui.dashboard import TerminalDashboard, WebDashboard


def test_web_dashboard_counts_no_changes(tmp_path, monkeypatch):
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path.parent))
    data = WebDashboard._get_health_data(str(tmp_path))
    assert (data["branch"], data["changes"]) == ("unknown", 0)


def test_terminal_dashboard_says_git_is_not_available(tmp_path, monkeypatch):
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path.parent))
    panel = TerminalDashboard(workspace=str(tmp_path))._render_git_status()
    assert "Git not available" in panel
    assert "Clean" not in panel
