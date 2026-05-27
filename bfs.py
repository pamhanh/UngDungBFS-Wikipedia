"""
bfs.py - Thuật toán BFS (Breadth-First Search) tìm đường đi ngắn nhất

Đây là phần CORE của đồ án:
- Tự viết BFS từ đầu (không dùng NetworkX), phù hợp để báo cáo.
- Tìm đường đi ngắn nhất giữa 2 nhân vật trên đồ thị Wikipedia.

Cách BFS hoạt động:
  1. Bắt đầu từ node nguồn, đưa vào hàng đợi (queue).
  2. Lần lượt lấy node ra khỏi queue, xét tất cả node kề.
  3. Nếu node kề chưa thăm -> đánh dấu đã thăm, lưu "cha" của nó, đưa vào queue.
  4. Nếu tìm thấy đích -> truy vết đường đi từ cha về gốc.
  5. Vì BFS duyệt theo từng lớp, đường đi tìm được LUÔN là ngắn nhất.
"""

from collections import deque
from database import get_neighbors, node_exists

def bfs(start: str, end: str, max_depth: int = 6) -> dict:
    
    # --- Kiểm tra đầu vào ---
    if not node_exists(start):
        return {
            "found": False,
            "path": [],
            "distance": 0,
            "visited_count": 0,
            "layers": [],
            "error": f"Không tìm thấy '{start}' trong database. Hãy thử tên khác hoặc crawl thêm dữ liệu."
        }

    if not node_exists(end):
        return {
            "found": False,
            "path": [],
            "distance": 0,
            "visited_count": 0,
            "layers": [],
            "error": f"Không tìm thấy '{end}' trong database. Hãy thử tên khác hoặc crawl thêm dữ liệu."
        }

    if start == end:
        return {
            "found": True,
            "path": [start],
            "distance": 0,
            "visited_count": 1,
            "layers": [[start]],
            "error": None
        }

    # --- Khởi tạo BFS ---
    # queue: hàng đợi, mỗi phần tử là (tên_node, độ_sâu)
    queue = deque()
    queue.append((start, 0))

    # visited: tập hợp các node đã thăm (để không thăm lại)
    visited = {start}

    # parent: lưu "cha" của mỗi node để truy vết đường đi
    # parent[node] = node_cha
    parent = {start: None}

    # layers: lưu các node theo từng lớp BFS (để visualize)
    layers = [[start]]
    current_layer = []
    next_layer_depth = 1

    visited_count = 1

    # --- Vòng lặp BFS chính ---
    while queue:
        node, depth = queue.popleft()

        # Vượt quá độ sâu tối đa → dừng lại
        if depth >= max_depth:
            continue

        # Lấy tất cả node kề từ database
        neighbors = get_neighbors(node)

        for neighbor in neighbors:
            if neighbor in visited:
                continue  # Đã thăm rồi, bỏ qua

            # Đánh dấu đã thăm và lưu cha
            visited.add(neighbor)
            parent[neighbor] = node
            visited_count += 1

            # Lưu vào layer tương ứng
            if depth + 1 == next_layer_depth:
                current_layer.append(neighbor)
            else:
                if current_layer:
                    layers.append(current_layer)
                current_layer = [neighbor]
                next_layer_depth = depth + 1

            # *** Tìm thấy đích! ***
            if neighbor == end:
                if current_layer:
                    layers.append(current_layer)

                # Truy vết đường đi từ đích về gốc
                path = _trace_path(parent, start, end)

                return {
                    "found": True,
                    "path": path,
                    "distance": len(path) - 1,
                    "visited_count": visited_count,
                    "layers": layers,
                    "error": None
                }

            # Đưa node kề vào queue để xét tiếp
            queue.append((neighbor, depth + 1))

    # Lưu layer cuối nếu còn
    if current_layer:
        layers.append(current_layer)

    # Duyệt hết mà không tìm thấy
    return {
        "found": False,
        "path": [],
        "distance": -1,
        "visited_count": visited_count,
        "layers": layers,
        "error": f"Không tìm thấy đường đi giữa '{start}' và '{end}' trong vòng {max_depth} bước. "
                 f"Đã duyệt {visited_count} node. Thử crawl thêm dữ liệu."
    }


def _trace_path(parent: dict, start: str, end: str) -> list:
    """
    Truy vết đường đi từ đích về nguồn dựa vào dict parent.

    Ví dụ: parent = {Einstein: None, Newton: Einstein, Leibniz: Newton}
    _trace_path(parent, Einstein, Leibniz) → [Einstein, Newton, Leibniz]
    """
    path = []
    current = end

    # Đi ngược từ end về start theo parent
    while current is not None:
        path.append(current)
        current = parent[current]

    path.reverse()  # Đảo ngược để có thứ tự từ start → end
    return path


def bfs_with_live_steps(start: str, end: str, max_depth: int = 6):
    """
    Generator version của BFS - yield từng bước để có thể stream kết quả.
    Dùng cho tính năng "xem BFS chạy từng bước" nếu muốn mở rộng.
    """
    if not node_exists(start) or not node_exists(end):
        yield {"type": "error", "message": "Node không tồn tại"}
        return

    queue = deque([(start, 0)])
    visited = {start}
    parent = {start: None}

    yield {"type": "start", "node": start}

    while queue:
        node, depth = queue.popleft()
        if depth >= max_depth:
            continue

        neighbors = get_neighbors(node)
        yield {"type": "visit", "node": node, "depth": depth, "neighbors": neighbors}

        for neighbor in neighbors:
            if neighbor in visited:
                continue

            visited.add(neighbor)
            parent[neighbor] = node

            if neighbor == end:
                path = _trace_path(parent, start, end)
                yield {"type": "found", "path": path, "distance": len(path) - 1}
                return

            queue.append((neighbor, depth + 1))

    yield {"type": "not_found", "visited_count": len(visited)}
