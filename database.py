"""
database.py - Quản lý SQLite để lưu trữ đồ thị Wikipedia
Dùng SQLite vì nó built-in trong Python, không cần cài thêm gì.
"""

import sqlite3
import json
import os

DB_PATH = "wiki_graph.db"


def get_connection():
    """Tạo kết nối tới SQLite database."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # Trả về dict thay vì tuple
    return conn


def init_db():
    """Khởi tạo database và tạo các bảng nếu chưa có."""
    conn = get_connection()
    cursor = conn.cursor()

    # Bảng lưu các node (nhân vật / bài viết Wikipedia)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS nodes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT UNIQUE NOT NULL,         -- Tên bài Wikipedia (VD: "Albert Einstein")
            url TEXT,                           -- URL đầy đủ
            summary TEXT,                       -- Mô tả ngắn
            crawled INTEGER DEFAULT 0           -- Đã crawl link chưa (0/1)
        )
    """)

    # Bảng lưu các edge (liên kết giữa 2 bài viết)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS edges (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source TEXT NOT NULL,               -- Tên bài nguồn
            target TEXT NOT NULL,               -- Tên bài đích
            UNIQUE(source, target)              -- Không trùng lặp
        )
    """)

    # Index để tìm kiếm nhanh hơn
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_edges_source ON edges(source)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_edges_target ON edges(target)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_nodes_title ON nodes(title)")

    conn.commit()
    conn.close()
    print("[DB] Database đã được khởi tạo.")


def add_node(title: str, url: str = "", summary: str = "", crawled: int = 0):
    """Thêm một node vào database (bỏ qua nếu đã tồn tại)."""
    conn = get_connection()
    try:
        conn.execute(
            "INSERT OR IGNORE INTO nodes (title, url, summary, crawled) VALUES (?, ?, ?, ?)",
            (title, url, summary, crawled)
        )
        conn.commit()
    finally:
        conn.close()


def add_edge(source: str, target: str):
    """Thêm một cạnh (liên kết) giữa 2 bài viết."""
    conn = get_connection()
    try:
        conn.execute(
            "INSERT OR IGNORE INTO edges (source, target) VALUES (?, ?)",
            (source, target)
        )
        conn.commit()
    except Exception as e:
        print(f"[DB] Lỗi khi thêm edge {source} -> {target}: {e}")
    finally:
        conn.close()


def add_edges_bulk(source: str, targets: list):
    """Thêm nhiều cạnh cùng lúc (hiệu quả hơn cho crawling)."""
    if not targets:
        return
    conn = get_connection()
    try:
        data = [(source, t) for t in targets]
        conn.executemany(
            "INSERT OR IGNORE INTO edges (source, target) VALUES (?, ?)",
            data
        )
        conn.commit()
    finally:
        conn.close()


def mark_crawled(title: str):
    """Đánh dấu một node là đã crawl xong."""
    conn = get_connection()
    try:
        conn.execute("UPDATE nodes SET crawled = 1 WHERE title = ?", (title,))
        conn.commit()
    finally:
        conn.close()


def get_neighbors(title: str) -> list:
    """Lấy danh sách tất cả node kề với node đã cho."""
    conn = get_connection()
    try:
        # Lấy cả 2 chiều (source -> target và target -> source)
        cursor = conn.execute(
            "SELECT target FROM edges WHERE source = ? "
            "UNION "
            "SELECT source FROM edges WHERE target = ?",
            (title, title)
        )
        return [row["target"] for row in cursor.fetchall()]
    finally:
        conn.close()


def node_exists(title: str) -> bool:
    """Kiểm tra xem một node đã tồn tại chưa."""
    conn = get_connection()
    try:
        cursor = conn.execute("SELECT 1 FROM nodes WHERE title = ?", (title,))
        return cursor.fetchone() is not None
    finally:
        conn.close()


def is_crawled(title: str) -> bool:
    """Kiểm tra xem một node đã được crawl link chưa."""
    conn = get_connection()
    try:
        cursor = conn.execute("SELECT crawled FROM nodes WHERE title = ?", (title,))
        row = cursor.fetchone()
        return row is not None and row["crawled"] == 1
    finally:
        conn.close()


def get_node_info(title: str) -> dict:
    """Lấy thông tin chi tiết của một node."""
    conn = get_connection()
    try:
        cursor = conn.execute("SELECT * FROM nodes WHERE title = ?", (title,))
        row = cursor.fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def get_all_nodes() -> list:
    """Lấy tất cả node trong database."""
    conn = get_connection()
    try:
        cursor = conn.execute("SELECT title FROM nodes ORDER BY title")
        return [row["title"] for row in cursor.fetchall()]
    finally:
        conn.close()


def get_stats() -> dict:
    """Thống kê số lượng node và edge trong database."""
    conn = get_connection()
    try:
        n_nodes = conn.execute("SELECT COUNT(*) FROM nodes").fetchone()[0]
        n_edges = conn.execute("SELECT COUNT(*) FROM edges").fetchone()[0]
        n_crawled = conn.execute("SELECT COUNT(*) FROM nodes WHERE crawled=1").fetchone()[0]
        return {
            "total_nodes": n_nodes,
            "total_edges": n_edges,
            "crawled_nodes": n_crawled
        }
    finally:
        conn.close()


def search_nodes(query: str, limit: int = 10) -> list:
    """Tìm kiếm node theo tên (hỗ trợ autocomplete)."""
    conn = get_connection()
    try:
        cursor = conn.execute(
            "SELECT title FROM nodes WHERE title LIKE ? ORDER BY title LIMIT ?",
            (f"%{query}%", limit)
        )
        return [row["title"] for row in cursor.fetchall()]
    finally:
        conn.close()


# Khởi tạo database khi import module này
if not os.path.exists(DB_PATH):
    init_db()
