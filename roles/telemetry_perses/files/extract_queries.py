#!/usr/bin/env python3
"""Extract PromQL queries from a PersesDashboard spec JSON.

Reads the dashboard spec from stdin, extracts all PromQL queries,
substitutes template variables with default or label_values-derived
values, and prints one JSON object per line:

    {"dashboard": "<name>", "panel": "<title>", "query": "<promql>"}

Usage:
    oc get persesdashboard <name> -n openstack \
        -o jsonpath='{.spec}' | python3 extract_queries.py <name>
"""
import json
import re
import sys


def extract_variables(spec):
    """Build a variable substitution map from the dashboard spec."""
    subs = {}
    for var in spec.get("variables", []):
        var_spec = var.get("spec", {})
        name = var_spec.get("name", var.get("name", ""))
        if not name:
            continue

        plugin = var_spec.get("plugin", {})
        plugin_spec = plugin.get("spec", {})

        default_value = var_spec.get("defaultValue")
        if default_value:
            subs[name] = default_value
        elif plugin_spec.get("capturingRegexp"):
            subs[name] = ".*"
        else:
            subs[name] = ".*"
    return subs


def substitute_variables(query, subs):
    """Replace $var and ${var} references with concrete values."""
    result = query
    for name, value in subs.items():
        result = result.replace("${" + name + "}", value)
        pattern = r'\$' + re.escape(name) + r'(?![a-zA-Z0-9_])'
        result = re.sub(pattern, value, result)
    result = re.sub(r'\$\{?\w+\}?', '.*', result)
    return result


def extract_queries_from_panels(panels, subs, dashboard_name):
    """Recursively extract queries from panel definitions."""
    results = []
    if not panels:
        return results

    for panel in panels:
        panel_spec = panel.get("spec", {})
        panel_name = panel_spec.get("display", {}).get("name", "unknown")
        plugin = panel_spec.get("plugin", {})
        plugin_spec = plugin.get("spec", {})

        queries = plugin_spec.get("queries", [])
        for q in queries:
            q_spec = q.get("spec", {})
            q_plugin = q_spec.get("plugin", {})
            q_plugin_spec = q_plugin.get("spec", {})

            raw_query = q_plugin_spec.get("query", "")
            if raw_query:
                substituted = substitute_variables(raw_query, subs)
                results.append({
                    "dashboard": dashboard_name,
                    "panel": panel_name,
                    "query": substituted,
                    "raw_query": raw_query,
                })

    return results


def main():
    dashboard_name = sys.argv[1] if len(sys.argv) > 1 else "unknown"
    spec = json.load(sys.stdin)

    subs = extract_variables(spec)
    panels = spec.get("panels", {})

    all_queries = []
    if isinstance(panels, dict):
        for _key, panel in panels.items():
            all_queries.extend(
                extract_queries_from_panels([panel], subs, dashboard_name)
            )
    elif isinstance(panels, list):
        all_queries.extend(
            extract_queries_from_panels(panels, subs, dashboard_name)
        )

    for entry in all_queries:
        print(json.dumps(entry))


if __name__ == "__main__":
    main()
