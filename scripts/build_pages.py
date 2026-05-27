from __future__ import annotations

import json
import shutil
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE_DIR = ROOT / "_site"
DB_PATH = ROOT / "wiki_graph.db"


def export_graph() -> dict:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        nodes = [row["title"] for row in conn.execute("SELECT title FROM nodes ORDER BY title")]
        adjacency = {title: [] for title in nodes}

        for row in conn.execute("SELECT source, target FROM edges"):
            source = row["source"]
            target = row["target"]
            adjacency.setdefault(source, []).append(target)
            adjacency.setdefault(target, []).append(source)

        for title, neighbors in adjacency.items():
            adjacency[title] = sorted(set(neighbors))

        stats = {
            "total_nodes": conn.execute("SELECT COUNT(*) FROM nodes").fetchone()[0],
            "total_edges": conn.execute("SELECT COUNT(*) FROM edges").fetchone()[0],
            "crawled_nodes": conn.execute("SELECT COUNT(*) FROM nodes WHERE crawled=1").fetchone()[0],
        }
        return {"stats": stats, "nodes": nodes, "adjacency": adjacency}
    finally:
        conn.close()


def build_site() -> None:
    if SITE_DIR.exists():
        shutil.rmtree(SITE_DIR)

    (SITE_DIR / "assets").mkdir(parents=True)
    (SITE_DIR / "data").mkdir(parents=True)

    shutil.copy2(ROOT / "static" / "style.css", SITE_DIR / "assets" / "style.css")
    shutil.copy2(ROOT / "static" / "main.js", SITE_DIR / "assets" / "main.js")

    html = (ROOT / "templates" / "index.html").read_text(encoding="utf-8")
    html = html.replace("{{ url_for('static', filename='style.css') }}", "assets/style.css")
    html = html.replace("{{ url_for('static', filename='main.js') }}", "assets/main.js")
    html = html.replace(
        "</head>",
        "  <script>window.WIKI_BFS_STATIC_DEMO = true;</script>\n</head>",
        1,
    )
    (SITE_DIR / "index.html").write_text(html, encoding="utf-8")
    (SITE_DIR / ".nojekyll").write_text("", encoding="utf-8")

    graph = export_graph()
    with (SITE_DIR / "data" / "wiki_graph.json").open("w", encoding="utf-8") as f:
        json.dump(graph, f, ensure_ascii=False, separators=(",", ":"))

    print(f"Built GitHub Pages demo at {SITE_DIR}")
    print(f"Nodes: {graph['stats']['total_nodes']:,}")
    print(f"Edges: {graph['stats']['total_edges']:,}")


if __name__ == "__main__":
    build_site()
