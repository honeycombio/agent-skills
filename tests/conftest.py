"""Shared fixtures for Honeycomb plugin structural tests."""

import pathlib

import pytest

from tests.constants import PLUGINS

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
# The honeycomb/ plugin, which alone has agents, commands, and hooks
PLUGIN_ROOT = REPO_ROOT / "honeycomb"
AGENTS_DIR = PLUGIN_ROOT / "agents"
COMMANDS_DIR = PLUGIN_ROOT / "commands"
MARKETPLACE_JSON = REPO_ROOT / ".claude-plugin" / "marketplace.json"
PRODUCT_MANIFEST_DIRS = {
    "claude": ".claude-plugin",
    "cursor": ".cursor-plugin",
    "codex": ".codex-plugin",
}
# (product, plugin directory, manifest path) for every plugin in the repo
PRODUCT_PLUGIN_JSONS = [
    (product, plugin_dir, REPO_ROOT / plugin_dir / manifest_dir / "plugin.json")
    for plugin_dir in PLUGINS
    for product, manifest_dir in PRODUCT_MANIFEST_DIRS.items()
]
PRODUCT_MARKETPLACE_JSONS = {
    "claude": REPO_ROOT / ".claude-plugin" / "marketplace.json",
    "cursor": REPO_ROOT / ".cursor-plugin" / "marketplace.json",
    "codex": REPO_ROOT / ".agents" / "plugins" / "marketplace.json",
}
CODEOWNERS = REPO_ROOT / ".github" / "CODEOWNERS"


@pytest.fixture
def marketplace_json_path():
    return MARKETPLACE_JSON


@pytest.fixture
def skill_md_files():
    """Return all SKILL.md files in every plugin."""
    return sorted(
        path
        for plugin_dir in PLUGINS
        for path in (REPO_ROOT / plugin_dir / "skills").glob("*/SKILL.md")
    )


@pytest.fixture
def agent_md_files():
    """Return all agent .md files."""
    return sorted(AGENTS_DIR.glob("*.md"))


@pytest.fixture
def command_md_files():
    """Return all command .md files."""
    return sorted(COMMANDS_DIR.glob("*.md"))


@pytest.fixture
def codeowners_path():
    """Return path to .github/CODEOWNERS."""
    return CODEOWNERS


@pytest.fixture(scope="session")
def codeowners_entries():
    """Return non-comment lines from CODEOWNERS as a list of stripped strings.

    Session-scoped because CODEOWNERS is a static file that does not change
    between tests.
    """
    return [
        line.strip()
        for line in CODEOWNERS.read_text().splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]


def parse_frontmatter(path: pathlib.Path) -> dict | None:
    """Parse YAML frontmatter from a markdown file.

    Returns the parsed dict, or None if no frontmatter found.
    """
    import yaml

    text = path.read_text()
    if not text.startswith("---"):
        return None
    end = text.index("---", 3)
    return yaml.safe_load(text[3:end])
