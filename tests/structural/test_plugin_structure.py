"""Plugin manifest and directory layout tests."""

import json
import re

import pytest

from tests.conftest import PRODUCT_MARKETPLACE_JSONS, PRODUCT_PLUGIN_JSONS, REPO_ROOT
from tests.constants import PLUGIN_SKILLS, PLUGINS

EXPECTED_TOP_LEVEL_DIRS = {
    "honeycomb": {
        ".claude-plugin",
        ".cursor-plugin",
        ".codex-plugin",
        "skills",
        "agents",
        "commands",
        "hooks",
        "assets",
        "scripts",
    },
    "refinery": {
        ".claude-plugin",
        ".cursor-plugin",
        ".codex-plugin",
        "skills",
        "assets",
    },
}

# Each product reads MCP servers from its own file. Cursor reads `.mcp.json`
# before `mcp.json` when both exist, so its manifest must pin `mcp.json`.
PRODUCT_MCP_FILES = {
    "claude": "./.mcp.json",
    "cursor": "./mcp.json",
    "codex": "./.mcp.json",
}


@pytest.mark.parametrize("plugin_dir", PLUGINS)
def test_plugin_json(plugin_dir):
    """plugin.json exists, is valid, and has required fields."""
    path = REPO_ROOT / plugin_dir / ".claude-plugin" / "plugin.json"
    assert path.exists(), f"plugin.json not found at {path}"
    data = json.loads(path.read_text())
    assert data["name"] == PLUGINS[plugin_dir]
    for field in ("version", "description"):
        assert data.get(field), f"plugin.json field '{field}' is missing or empty"
    parts = data["version"].split(".")
    assert len(parts) == 3 and all(p.isdigit() for p in parts), (
        f"Version should be semver, got: {data['version']}"
    )


@pytest.mark.parametrize("plugin_dir,skill_name", PLUGIN_SKILLS)
def test_skill_layout(plugin_dir, skill_name):
    """Each skill has SKILL.md and a non-empty references/ directory."""
    skill_dir = REPO_ROOT / plugin_dir / "skills" / skill_name
    assert (skill_dir / "SKILL.md").is_file(), f"SKILL.md missing for: {skill_name}"
    refs = list((skill_dir / "references").glob("*.md"))
    assert refs, f"No reference files in {skill_name}/references/"


def test_agents_exist(agent_md_files):
    assert agent_md_files, "No agent .md files found"


def test_commands_exist(command_md_files):
    assert command_md_files, "No command .md files found"


@pytest.mark.parametrize("plugin_dir", PLUGINS)
def test_no_unexpected_top_level_dirs(plugin_dir):
    actual = {p.name for p in (REPO_ROOT / plugin_dir).iterdir() if p.is_dir()}
    unexpected = actual - EXPECTED_TOP_LEVEL_DIRS[plugin_dir]
    assert not unexpected, f"Unexpected top-level directories: {unexpected}"


@pytest.mark.parametrize("product,plugin_dir,path", PRODUCT_PLUGIN_JSONS)
def test_product_plugin_jsons(product, plugin_dir, path):
    """Each supported product has a valid manifest for each plugin root."""
    assert path.exists(), f"{product} plugin manifest not found at {path}"
    data = json.loads(path.read_text())
    assert data["name"] == PLUGINS[plugin_dir]
    for field in ("version", "description"):
        assert data.get(field), f"{product} plugin.json field '{field}' is missing or empty"


@pytest.mark.parametrize("product,plugin_dir,path", PRODUCT_PLUGIN_JSONS)
def test_product_manifest_points_at_its_mcp_file(product, plugin_dir, path):
    """Each product manifest names the MCP file that product reads."""
    data = json.loads(path.read_text())
    assert data.get("mcpServers") == PRODUCT_MCP_FILES[product]


@pytest.mark.parametrize("product,path", PRODUCT_MARKETPLACE_JSONS.items())
def test_product_marketplace_jsons(product, path):
    """Each supported product has a repo-level marketplace entry for every plugin."""
    assert path.exists(), f"{product} marketplace not found at {path}"
    data = json.loads(path.read_text())
    assert data["name"] == "honeycomb-plugins"
    assert isinstance(data["plugins"], list), f"{product} plugins must be a list"
    listed = {entry["name"] for entry in data["plugins"]}
    missing = set(PLUGINS.values()) - listed
    assert not missing, f"{product} marketplace is missing plugins: {missing}"


@pytest.mark.parametrize("plugin_dir", PLUGINS)
def test_codex_marketplace_entry_shape(plugin_dir):
    """Codex marketplace entries include install policy metadata."""
    data = json.loads(PRODUCT_MARKETPLACE_JSONS["codex"].read_text())
    entry = next(item for item in data["plugins"] if item["name"] == PLUGINS[plugin_dir])
    assert entry["source"] == {"source": "local", "path": f"./{plugin_dir}"}
    assert entry["policy"]["installation"] == "AVAILABLE"
    assert entry["policy"]["authentication"] == "ON_INSTALL"
    assert entry["category"]
    assert (REPO_ROOT / entry["source"]["path"]).resolve().is_dir()


@pytest.mark.parametrize("plugin_dir", PLUGINS)
def test_cursor_marketplace_source_shape(plugin_dir):
    """Cursor marketplace source is relative to the repo root."""
    data = json.loads(PRODUCT_MARKETPLACE_JSONS["cursor"].read_text())
    entry = next(item for item in data["plugins"] if item["name"] == PLUGINS[plugin_dir])
    assert entry["source"] == plugin_dir
    assert (REPO_ROOT / entry["source"]).resolve().is_dir()


@pytest.mark.parametrize("plugin_dir", PLUGINS)
def test_product_mcp_configs(plugin_dir):
    """Claude/Codex and Cursor load MCP from their product-specific filenames."""
    plugin_root = REPO_ROOT / plugin_dir
    claude_codex = json.loads((plugin_root / ".mcp.json").read_text())
    cursor = json.loads((plugin_root / "mcp.json").read_text())
    assert claude_codex["honeycomb"]["type"] == "http"
    assert claude_codex["honeycomb"]["url"].startswith("https://mcp.honeycomb.io/")
    assert cursor["mcpServers"]["honeycomb"] == claude_codex["honeycomb"]


@pytest.mark.parametrize("plugin_dir", [d for d in PLUGINS if d != "honeycomb"])
@pytest.mark.parametrize("mcp_file", [".mcp.json", "mcp.json"])
def test_plugins_declare_the_same_mcp_server(plugin_dir, mcp_file):
    """Every plugin declares the Honeycomb MCP server exactly as honeycomb/ does.

    Claude Code merges plugin servers with the same URL and Codex merges them by
    name, so identical declarations give users one connection and one login
    when they install more than one plugin.
    """
    expected = json.loads((REPO_ROOT / "honeycomb" / mcp_file).read_text())
    actual = json.loads((REPO_ROOT / plugin_dir / mcp_file).read_text())
    assert actual == expected


def test_marketplace_json_exists(marketplace_json_path):
    """marketplace.json exists at repo root."""
    assert marketplace_json_path.exists(), (
        f"marketplace.json not found at {marketplace_json_path}"
    )


def test_marketplace_json_valid(marketplace_json_path):
    """marketplace.json is valid JSON with required fields."""
    data = json.loads(marketplace_json_path.read_text())
    for field in ("name", "version", "owner", "plugins"):
        assert field in data, f"marketplace.json missing required field: {field}"
    assert isinstance(data["plugins"], list), "plugins must be a list"
    assert len(data["plugins"]) > 0, "plugins list must not be empty"


def test_marketplace_plugin_source_exists(marketplace_json_path):
    """Each plugin source path in marketplace.json points to an existing directory."""
    data = json.loads(marketplace_json_path.read_text())
    for plugin in data["plugins"]:
        source = plugin.get("source", "")
        repo_root = marketplace_json_path.parent.parent
        resolved = (repo_root / source).resolve()
        assert resolved.is_dir(), (
            f"Plugin source '{source}' does not resolve to a directory: {resolved}"
        )


@pytest.mark.parametrize("plugin_dir", PLUGINS)
def test_marketplace_plugin_entry_omits_version(marketplace_json_path, plugin_dir):
    """The plugin manifest is the only source of truth for the plugin version."""
    marketplace = json.loads(marketplace_json_path.read_text())
    entry = next(
        item for item in marketplace["plugins"] if item["name"] == PLUGINS[plugin_dir]
    )
    assert "version" not in entry, (
        "Do not duplicate the plugin version in marketplace.json; plugin.json wins "
        "silently and a stale value can mask releases."
    )


def test_codeowners_exists(codeowners_path):
    """CODEOWNERS file exists at .github/CODEOWNERS."""
    assert codeowners_path.exists(), f"CODEOWNERS not found at {codeowners_path}"


@pytest.mark.parametrize("plugin_dir,skill_name", PLUGIN_SKILLS)
def test_skill_has_codeowners_entry(codeowners_entries, plugin_dir, skill_name):
    """Every skill directory must have an entry in .github/CODEOWNERS."""
    pattern = f"{plugin_dir}/skills/{skill_name}/"
    assert any(line.startswith(pattern) for line in codeowners_entries), (
        f"No CODEOWNERS entry found for skill '{skill_name}'. "
        f"Add a line starting with '{pattern}' to .github/CODEOWNERS."
    )


def test_skill_reference_paths_use_plugin_root(skill_md_files):
    """All references/ paths in SKILL.md files must use ${CLAUDE_PLUGIN_ROOT} prefix."""
    bare_ref_pattern = re.compile(r"`references/")
    violations = []
    for path in skill_md_files:
        content = path.read_text()
        for lineno, line in enumerate(content.splitlines(), 1):
            if bare_ref_pattern.search(line):
                violations.append(f"{path.name}:{lineno}: {line.strip()}")
    assert not violations, (
        "Found bare references/ paths without ${CLAUDE_PLUGIN_ROOT} prefix:\n"
        + "\n".join(violations)
    )
