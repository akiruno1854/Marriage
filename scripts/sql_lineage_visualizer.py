#!/usr/bin/env python3
"""SQL temporary table lineage visualizer.

Parses SQL files that contain statements like:
  - CREATE [TEMP|TEMPORARY] TABLE ... AS SELECT ...
  - CREATE TABLE ... AS SELECT ...
  - INSERT INTO ... SELECT ...

Then emits a dependency graph between source tables and produced tables as
Mermaid or Graphviz DOT.
"""

from __future__ import annotations

import argparse
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

COMMENT_BLOCK_RE = re.compile(r"/\*.*?\*/", re.S)
COMMENT_LINE_RE = re.compile(r"--[^\n]*")

# Capture CREATE TABLE target + body until semicolon.
CREATE_AS_RE = re.compile(
    r"""
    (?P<full>
      create\s+(?:temp(?:orary)?\s+)?table\s+
      (?P<target>[`\"\[]?[\w\.]+[`\"\]]?)\s+
      as\s+(?P<select>.*?)
      ;
    )
    """,
    re.I | re.S | re.X,
)

INSERT_RE = re.compile(
    r"""
    (?P<full>
      insert\s+into\s+(?P<target>[`\"\[]?[\w\.]+[`\"\]]?)
      (?:\s*\([^)]*\))?\s*
      (?P<select>select.*?)
      ;
    )
    """,
    re.I | re.S | re.X,
)

# FROM / JOIN references including schema.table and quoted identifiers.
SOURCE_RE = re.compile(
    r"""
    \b(?:from|join)\s+
    (?P<src>
      (?:[`\"]?[A-Za-z_][\w$]*[`\"]?\.)?
      [`\"]?[A-Za-z_][\w$]*[`\"]?
    )
    """,
    re.I | re.X,
)

CTE_NAME_RE = re.compile(r"([A-Za-z_][\w$]*)\s+as\s*\(", re.I)


@dataclass
class NodeMeta:
    produced_by: list[str] = field(default_factory=list)


def normalize_identifier(name: str) -> str:
    """Normalize SQL identifier for display and de-duplication."""
    cleaned = name.strip()
    if cleaned.startswith("[") and cleaned.endswith("]"):
        cleaned = cleaned[1:-1]
    cleaned = cleaned.strip('`"')
    return cleaned.lower()


def strip_comments(sql: str) -> str:
    no_block = COMMENT_BLOCK_RE.sub("", sql)
    return COMMENT_LINE_RE.sub("", no_block)


def extract_cte_names(select_sql: str) -> set[str]:
    """Extract CTE aliases from WITH clause to avoid treating them as source tables."""
    lowered = select_sql.lower()
    if "with" not in lowered:
        return set()
    # Heuristic: collect aliases before AS( in WITH blocks.
    return {normalize_identifier(m.group(1)) for m in CTE_NAME_RE.finditer(select_sql)}


def extract_sources(select_sql: str) -> set[str]:
    cte_names = extract_cte_names(select_sql)
    sources: set[str] = set()
    for m in SOURCE_RE.finditer(select_sql):
        src = normalize_identifier(m.group("src"))
        if src in cte_names:
            continue
        # Skip subquery alias markers like FROM (
        if src in {"select", "("}:
            continue
        sources.add(src)
    return sources


def parse_dependencies(sql_text: str) -> tuple[set[tuple[str, str]], dict[str, NodeMeta]]:
    sql = strip_comments(sql_text)
    edges: set[tuple[str, str]] = set()
    node_meta: dict[str, NodeMeta] = {}

    for matcher, kind in ((CREATE_AS_RE, "create"), (INSERT_RE, "insert")):
        for m in matcher.finditer(sql):
            target = normalize_identifier(m.group("target"))
            select_sql = m.group("select")
            sources = extract_sources(select_sql)
            node_meta.setdefault(target, NodeMeta()).produced_by.append(kind)
            for src in sources:
                edges.add((src, target))
                node_meta.setdefault(src, NodeMeta())

    return edges, node_meta


def to_mermaid(edges: Iterable[tuple[str, str]]) -> str:
    lines = ["flowchart LR"]
    for src, dst in sorted(edges):
        lines.append(f"  {escape_node(src)}[{src}] --> {escape_node(dst)}[{dst}]")
    return "\n".join(lines)


def to_dot(edges: Iterable[tuple[str, str]]) -> str:
    lines = ["digraph sql_lineage {", "  rankdir=LR;"]
    for src, dst in sorted(edges):
        lines.append(f'  "{src}" -> "{dst}";')
    lines.append("}")
    return "\n".join(lines)


def escape_node(identifier: str) -> str:
    return re.sub(r"[^A-Za-z0-9_]", "_", identifier)


def main() -> None:
    parser = argparse.ArgumentParser(description="Visualize SQL table dependencies")
    parser.add_argument("sql_file", type=Path, help="Path to SQL file")
    parser.add_argument(
        "--format",
        choices=["mermaid", "dot"],
        default="mermaid",
        help="Output graph format",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Optional output file. If omitted, prints to stdout.",
    )

    args = parser.parse_args()
    sql_text = args.sql_file.read_text(encoding="utf-8")
    edges, _ = parse_dependencies(sql_text)

    if not edges:
        raise SystemExit("No table dependencies found. Check SQL syntax/terminating semicolons.")

    graph_text = to_mermaid(edges) if args.format == "mermaid" else to_dot(edges)

    if args.output:
        args.output.write_text(graph_text + "\n", encoding="utf-8")
        print(f"Wrote {args.format} graph to {args.output}")
    else:
        print(graph_text)


if __name__ == "__main__":
    main()
