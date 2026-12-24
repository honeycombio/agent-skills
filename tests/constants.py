"""Canonical constants for Honeycomb MCP plugin structural testing.

Single source of truth for plugin structure expectations.
"""

# Plugin directory -> the plugin name its manifests and marketplace entries use
PLUGINS = {
    "honeycomb": "honeycomb",
    "refinery": "honeycomb-refinery",
}

# Plugin directory -> the skill directories it must contain
REQUIRED_SKILLS = {
    "honeycomb": [
        "query-patterns",
        "production-investigation",
        "slos-and-triggers",
        "otel-instrumentation",
        "beeline-migration",
        "observability-fundamentals",
        "otel-migration",
        "create-honeycomb-board",
        "otel-genai-instrumentation",
        "metrics-queries",
    ],
    "refinery": [
        "refinery-config-review",
    ],
}

# (plugin directory, skill directory) pairs, for parametrizing per-skill tests
PLUGIN_SKILLS = [
    (plugin_dir, skill)
    for plugin_dir, skills in REQUIRED_SKILLS.items()
    for skill in skills
]
