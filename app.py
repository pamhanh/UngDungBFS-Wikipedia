"""
app.py - Flask Backend Server
Đây là "cầu nối" giữa giao diện web và logic Python BFS.

Các API endpoint:
  GET  /                      → Trả về trang HTML chính
  GET  /api/stats             → Thống kê database
  GET  /api/search?q=...      → Tìm kiếm tên nhân vật (autocomplete)
  POST /api/bfs               → Chạy thuật toán BFS
  GET  /api/node/<title>      → Thông tin chi tiết một node
  POST /api/crawl             → Crawl thêm dữ liệu (dùng trong admin)
"""

import os
from flask import Flask, request, jsonify, render_template
from flask_cors import CORS

from database import init_db, get_stats, search_nodes, get_node_info, node_exists
from bfs import bfs

app = Flask(__name__)
CORS(app)  # Cho phép gọi API từ frontend


# ─── TRANG CHỦ ───────────────────────────────────────────────────────────────

@app.route("/")
def index():
    """Trả về trang HTML chính."""
    return render_template("index.html")


# ─── API THỐNG KÊ ────────────────────────────────────────────────────────────

@app.route("/api/stats")
def api_stats():
    """Trả về thống kê về database."""
    try:
        stats = get_stats()
        return jsonify({"success": True, "data": stats})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


# ─── API TÌM KIẾM (AUTOCOMPLETE) ─────────────────────────────────────────────

@app.route("/api/search")
def api_search():
    """
    Tìm kiếm nhân vật theo tên - dùng cho autocomplete.
    
    Ví dụ: GET /api/search?q=Einstein
    → {"success": true, "results": ["Albert Einstein", "Einstein (crater)", ...]}
    """
    query = request.args.get("q", "").strip()
    if not query or len(query) < 2:
        return jsonify({"success": True, "results": []})

    try:
        results = search_nodes(query, limit=10)
        return jsonify({"success": True, "results": results})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


# ─── API BFS CHÍNH ────────────────────────────────────────────────────────────

@app.route("/api/bfs", methods=["POST"])
def api_bfs():
    """
    Chạy thuật toán BFS tìm đường đi ngắn nhất.

    Request body (JSON):
        {
            "start": "Albert Einstein",
            "end": "Isaac Newton",
            "max_depth": 6          (optional, default=6)
        }

    Response (JSON):
        {
            "success": true,
            "found": true,
            "path": ["Albert Einstein", "Physics", "Isaac Newton"],
            "distance": 2,
            "visited_count": 145,
            "graph": {
                "nodes": [{"id": "Albert Einstein", ...}, ...],
                "edges": [{"from": "Albert Einstein", "to": "Physics"}, ...]
            }
        }
    """
    data = request.get_json()
    if not data:
        return jsonify({"success": False, "error": "Không có dữ liệu gửi lên"}), 400

    start = data.get("start", "").strip()
    end = data.get("end", "").strip()
    max_depth = int(data.get("max_depth", 6))

    # Validate
    if not start or not end:
        return jsonify({"success": False, "error": "Vui lòng nhập tên 2 nhân vật"}), 400

    if max_depth < 1 or max_depth > 10:
        return jsonify({"success": False, "error": "max_depth phải từ 1 đến 10"}), 400

    try:
        # Chạy BFS
        result = bfs(start, end, max_depth)

        if not result["found"]:
            return jsonify({
                "success": True,
                "found": False,
                "error": result["error"],
                "visited_count": result["visited_count"],
                "path": [],
                "distance": -1,
                "graph": {"nodes": [], "edges": []}
            })

        # Xây dựng dữ liệu đồ thị để visualize
        graph_data = _build_graph_data(result["path"], result["layers"])

        return jsonify({
            "success": True,
            "found": True,
            "path": result["path"],
            "distance": result["distance"],
            "visited_count": result["visited_count"],
            "graph": graph_data,
            "error": None
        })

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"success": False, "error": f"Lỗi server: {str(e)}"}), 500


def _build_graph_data(path: list, layers: list) -> dict:
    """
    Chuyển đổi kết quả BFS sang định dạng cho Vis.js visualize.

    - Nodes trên đường đi ngắn nhất được đánh dấu đặc biệt.
    - Edges trên đường đi ngắn nhất được tô màu đỏ.
    - Các nodes thuộc layer BFS được nhóm theo độ sâu.
    """
    from database import get_neighbors

    # Tập hợp node và edge để tránh trùng lặp
    nodes_dict = {}
    edges_set = set()

    path_set = set(path)

    # Thêm tất cả node trong path + neighbors lân cận
    all_nodes = set(path)
    for node in path:
        for neighbor in get_neighbors(node):
            all_nodes.add(neighbor)
            # Giới hạn bớt để UI không quá nặng
            if len(all_nodes) > 100:
                break

    # Xây dựng danh sách node
    for i, node in enumerate(all_nodes):
        is_on_path = node in path_set
        is_start = node == path[0]
        is_end = node == path[-1]

        # Tìm vị trí trong path
        path_index = path.index(node) if is_on_path else -1

        nodes_dict[node] = {
            "id": node,
            "label": node,
            "group": "path" if is_on_path else "neighbor",
            "isStart": is_start,
            "isEnd": is_end,
            "pathIndex": path_index,
            "title": f"<b>{node}</b>"  # Tooltip
        }

    # Xây dựng danh sách edge
    edges_list = []
    edge_id = 0

    # Edges trên đường đi chính (highlight)
    for i in range(len(path) - 1):
        src = path[i]
        dst = path[i + 1]
        key = (min(src, dst), max(src, dst))
        if key not in edges_set:
            edges_set.add(key)
            edges_list.append({
                "id": f"e{edge_id}",
                "from": src,
                "to": dst,
                "onPath": True,
                "arrows": "to"
            })
            edge_id += 1

    # Edges phụ (giữa các nodes hiện trên màn hình)
    for node in path:
        for neighbor in get_neighbors(node):
            if neighbor in nodes_dict:
                key = (min(node, neighbor), max(node, neighbor))
                if key not in edges_set:
                    edges_set.add(key)
                    edges_list.append({
                        "id": f"e{edge_id}",
                        "from": node,
                        "to": neighbor,
                        "onPath": False
                    })
                    edge_id += 1

    return {
        "nodes": list(nodes_dict.values()),
        "edges": edges_list
    }


# ─── API THÔNG TIN NODE ───────────────────────────────────────────────────────

@app.route("/api/node/<path:title>")
def api_node_info(title):
    """Lấy thông tin chi tiết của một node."""
    try:
        info = get_node_info(title)
        if info is None:
            return jsonify({"success": False, "error": "Không tìm thấy node"}), 404
        return jsonify({"success": True, "data": info})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


# ─── API CRAWL (ADMIN) ────────────────────────────────────────────────────────

@app.route("/api/crawl", methods=["POST"])
def api_crawl():
    """
    Crawl thêm một nhân vật vào database.
    Dùng khi người dùng nhập tên không có trong DB.
    
    Request body:
        { "title": "Nguyễn Du" }
    """
    data = request.get_json()
    title = data.get("title", "").strip() if data else ""

    if not title:
        return jsonify({"success": False, "error": "Thiếu tên nhân vật"}), 400

    try:
        from crawler import crawl_person
        crawl_person(title)

        if node_exists(title):
            return jsonify({"success": True, "message": f"Đã crawl '{title}' thành công!"})
        else:
            return jsonify({"success": False, "error": f"Không tìm thấy '{title}' trên Wikipedia"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


# ─── MAIN ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    # Khởi tạo database nếu chưa có
    init_db()

    # Kiểm tra có dữ liệu chưa
    stats = get_stats()
    if stats["total_nodes"] == 0:
        print("\n" + "="*60)
        print("CẢNH BÁO: Database chưa có dữ liệu!")
        print("Hãy chạy lệnh sau để thu thập dữ liệu:")
        print("    python crawler.py")
        print("="*60 + "\n")
    else:
        print(f"\n[OK] Database: {stats['total_nodes']} nodes, {stats['total_edges']} edges\n")

    print("Server đang chạy tại: http://localhost:5000")
    app.run(debug=True, host="0.0.0.0", port=5000)
