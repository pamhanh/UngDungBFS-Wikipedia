"""
crawler.py - Thu thập dữ liệu từ Wikipedia để xây dựng đồ thị

Chạy file này MỘT LẦN trước khi dùng app:
    python crawler.py

Chiến lược:
  1. Bắt đầu từ danh sách ~100 nhân vật nổi tiếng (seed list).
  2. Crawl Wikipedia API để lấy các link liên quan trong bài viết đó.
  3. Lưu vào SQLite database.
  4. Lặp lại cho các nhân vật được liên kết tới (BFS crawling).
"""

import time
import requests
from database import (
    init_db, add_node, add_edges_bulk,
    mark_crawled, is_crawled, node_exists, get_stats
)

# Wikipedia API endpoint (tiếng Anh)
WIKI_API = "https://vi.wikipedia.org/w/api.php"

# Wikipedia YÊU CẦU phải có User-Agent, không có sẽ bị chặn (trả về rỗng)
HEADERS = {
    "User-Agent": "WikiBFS-Student-Project/1.0 (educational; contact@example.com)",
    "Accept": "application/json",
}

def wiki_get(params: dict, retries: int = 3) -> dict:
    """Gọi Wikipedia API với header đúng chuẩn và tự retry khi lỗi."""
    for attempt in range(retries):
        try:
            resp = requests.get(WIKI_API, params=params, headers=HEADERS, timeout=15)
            resp.raise_for_status()
            text = resp.text.strip()
            if not text:
                raise ValueError("Wikipedia trả về response rỗng")
            return resp.json()
        except (ValueError, requests.RequestException) as e:
            print(f"  [RETRY {attempt+1}/{retries}] {e}")
            time.sleep(1.5 * (attempt + 1))
    return {}

# Danh sách nhân vật khởi đầu - đủ đa dạng để tạo đồ thị phong phú
# SEED_PEOPLE = [
#     # Khoa học
#     "Albert Einstein", "Isaac Newton", "Charles Darwin", "Marie Curie",
#     "Nikola Tesla", "Stephen Hawking", "Richard Feynman", "Max Planck",
#     "Galileo Galilei", "Niels Bohr", "Werner Heisenberg", "Erwin Schrödinger",
#     "James Clerk Maxwell", "Michael Faraday", "Ernest Rutherford",
#     "Louis Pasteur", "Gregor Mendel", "Francis Crick", "James Watson",

#     # Toán học
#     "Leonhard Euler", "Carl Friedrich Gauss", "Euclid", "Pythagoras",
#     "Alan Turing", "John von Neumann", "Blaise Pascal", "René Descartes",
#     "Pierre-Simon Laplace", "Joseph Fourier", "David Hilbert",

#     # Triết học
#     "Aristotle", "Plato", "Socrates", "Immanuel Kant", "Friedrich Nietzsche",
#     "John Locke", "Jean-Paul Sartre", "Bertrand Russell", "Karl Marx",
#     "Georg Wilhelm Friedrich Hegel", "Thomas Hobbes", "John Stuart Mill",

#     # Lịch sử / Chính trị
#     "Napoleon Bonaparte", "Julius Caesar", "Abraham Lincoln", "Winston Churchill",
#     "Adolf Hitler", "Joseph Stalin", "Mao Zedong", "Mahatma Gandhi",
#     "George Washington", "Alexander the Great", "Cleopatra", "Queen Victoria",
#     "Thomas Jefferson", "Benjamin Franklin", "Theodore Roosevelt",

#     # Văn học / Nghệ thuật
#     "William Shakespeare", "Leo Tolstoy", "Fyodor Dostoevsky", "Franz Kafka",
#     "Edgar Allan Poe", "Mark Twain", "Charles Dickens", "Victor Hugo",
#     "Leonardo da Vinci", "Michelangelo", "Pablo Picasso", "Vincent van Gogh",
#     "Wolfgang Amadeus Mozart", "Ludwig van Beethoven", "Johann Sebastian Bach",

#     # Công nghệ / Kinh doanh
#     "Steve Jobs", "Bill Gates", "Elon Musk", "Jeff Bezos",
#     "Mark Zuckerberg", "Tim Berners-Lee", "Linus Torvalds",

#     # Thể thao
#     "Muhammad Ali", "Michael Jordan", "Pelé", "Lionel Messi",
#     "Cristiano Ronaldo", "Roger Federer", "Serena Williams",

#     # Giải trí
#     "Charlie Chaplin", "Marilyn Monroe", "Elvis Presley", "Michael Jackson",
#     "The Beatles", "Bob Dylan",

#     # Nhân vật Việt Nam / Châu Á
#     "Ho Chi Minh", "Confucius", "Mao Zedong", "Jawaharlal Nehru",
#     "Sun Yat-sen", "Genghis Khan",
# ]
SEED_LOP = [
"Vũ Mỹ Anh","Ánh","Đức","Văn","Tú","Bằng","Huy"
]

# SEED_VIETNAM = [
#     # --- ÂM NHẠC & RAPPERS ---
#     "Sơn Tùng M-TP", "Đen Vâu", "Suboi", "Binz", "Karik", "JustaTee", "Hoàng Thùy Linh",
#     "Hòa Minzy", "Đức Phúc", "Erik", "tlinh", "MCK", "HIEUTHUHAI", "Mono (ca sĩ)",
#     "Amee", "Grey D", "Pháo (rapper)", "B Ray", "Wavy", "Obito", "Vũ (ca sĩ)",
#     "Thái Vũ", "Ngọt", "Chillies", "Da LAB", "Phan Mạnh Quỳnh", "Jack - J97",
#     "Phương Ly", "Min (ca sĩ)", "Tóc Tiên", "Soobin Hoàng Sơn", "Rhydastic",
#     "Lăng LD", "Gonzo (rapper)", "16 Typh", "Low G", "Wren Evans", "Phúc Du",

#     # --- NGHỆ SĨ GIẢI TRÍ, DIỄN VIÊN & MC ---
#     "Trấn Thành", "Ninh Dương Lan Ngọc", "Thúy Ngân", "Trường Giang", "Lê Dương Bảo Lâm",
#     "Cris Phan", "Diệu Nhi", "Anh Tú (diễn viên)", "Khả Ngân",
#     "Jun Phạm", "Ngô Kiến Huy", "Liên Bỉnh Phát", "Tiến Luật", "Thu Trang (diễn viên)",
#     "Kiều Minh Tuấn", "Puka", "Gin Tuấn Kiệt", "BB Trần", "Hải Triều",
#     "Mạc Văn Khoa", "Lâm Vỹ Dạ", "Nam Thư", "Quang Trung (diễn viên)", "Huỳnh Lập",

#     # --- BEAUTY QUEENS & MODELS ---
#     "Nguyễn Thúc Thùy Tiên", "H'Hen Niê", "Nguyễn Cao Kỳ Duyên (hoa hậu)", "Đỗ Mỹ Linh",
#     "Lương Thùy Linh", "Trần Tiểu Vy", "Nguyễn Hà Kiều Loan", "Lê Hoàng Phương",
#     "Minh Tú", "Võ Hoàng Yến", "Thanh Hằng", "Ngọc Trinh", "Châu Bùi", "Quỳnh Anh Shyn",
#     "Thảo Nhi Lê", "Khánh Vy (người dẫn chương trình)", "Tun Phạm", "Long Chun",

#     # --- THỂ THAO ---
#     "Nguyễn Quang Hải (cầu thủ bóng đá, sinh 1997)", "Đoàn Văn Hậu", "Nguyễn Tiến Linh",
#     "Quế Ngọc Hải", "Đặng Văn Lâm", "Nguyễn Văn Toàn (cầu thủ bóng đá)", "Lương Xuân Trường",
#     "Phan Văn Đức", "Bùi Tiến Dũng (thủ môn)", "Trần Đình Trọng", "Nguyễn Công Phượng",
#     "SofM", "Optimus (game thủ)", "Levi (game thủ)", "Bomman", "Trần Đức Chiến",
#     "Nguyễn Thị Ánh Viên", "Hoàng Xuân Vinh", "Lý Hoàng Nam", "Lê Quang Liêm",

#     # --- KINH DOANH & CÔNG NGHỆ ---
#     "Phạm Nhật Vượng", "Nguyễn Phương Thảo (doanh nhân)", "Trần Đình Long (doanh nhân)",
#     "Lê Hồng Minh", "Nguyễn Tử Quảng", "Shark Bình", "Shark Hưng", "Shark Liên",
#     "Shark Thủy", "Shark Khoa", "Thái Công (nhà thiết kế)", "Hùng Ramos",

#     # --- TÁC GIẢ & NHÀ SÁNG TẠO NỘI DUNG ---
#     "Nguyễn Nhật Anh", "Rosie Nguyễn", "Tony Buổi Sáng", "Nguyễn Ngọc Thạch",
#     "Dưa Leo (nghệ sĩ hài)", "Giang Ơi", "Khoai Lang Thang", "Chan La Cà",
#     "Độ Mixi", "Xemesis", "PewPew", "ViruSs", "MisThy", "Linh Ngọc Đàm",
#     "Hậu Hoàng", "Quang Linh Vlogs", "Lộc Fuho",

#     # --- LỊCH SỬ & VĂN HÓA ---
#     "Hồ Chí Minh", "Võ Nguyên Giáp", "Trần Hưng Đạo", "Nguyễn Du", "Trịnh Công Sơn",
#     "Nam Cao", "Xuân Diệu", "Hàn Mặc Tử", "Văn Cao", "Phạm Duy",
#     "Thích Nhất Hạnh", "Ngô Bảo Châu", "Lê Quý Đôn", "Nguyễn Huệ", "Lê Lợi",

#     # --- GEN Z & HIỆN TƯỢNG (Sửa lỗi ngoặc kép ở đây) ---
#     "Mỹ Anh (ca sĩ)", "Cầm (ca sĩ)", "Suni Hạ Linh", "Orange (ca sĩ)",
#     "LyLy", "Bùi Anh Tuấn", "Vũ Cát Tường", "Tiên Tiên", "Lê Cát Trọng Lý",
#     "Trực Tiếp Game", "Schannel", "Duy Thẩm", "Hải Triều (Schannel)",
#     "Đặng Nam Hải Triều", "Anh trai vượt ngàn chông gai", "Anh trai 'say hi'",
#     "Hoàng Dũng (ca sĩ)", "Thịnh Suy", "Trang (nhạc sĩ)", "Bùi Lan Hương", 
#     "Phan Hiển", "Khánh Thi", "Lâm Bảo Châu", "Lệ Quyên", "Lệ Nam", "Nam Em",
#     "Quang Đại", "Trần Quang Đại", "Helly Tống", "Dino Vũ", "Lê Hà Trúc",
#     "An Nguy", "JVevermind", "Huyme", "Phở Đặc Biệt", "Linh Ka",
#     "Chi Pu", "Gil Lê", "Quỳnh Lương", "Bình An (diễn viên)",
#     "Phương Nga (á hậu)", "Đoàn Thiên Ân", "Lê Nguyễn Bảo Ngọc", "Nguyễn Phương Nhi",
#     "Trần Phi Sơn", "Phạm Thành Lương", "Nguyễn Trọng Hoàng",
#     "Đỗ Hùng Dũng", "Phạm Tuấn Hải", "Nguyễn Tuấn Anh", "Vũ Văn Thanh",
#     "Hồ Tấn Tài", "Bùi Hoàng Việt Anh", "Nguyễn Thanh Bình (cầu thủ bóng đá)",
#     "Quan Văn Chuẩn", "Lương Duy Cương", "Khuất Văn Khang", "Nguyễn Văn Trường",
#     "Nguyễn Quốc Việt", "Đinh Xuân Tiến", "Trần Nam Hải", "Nguyễn Thái Sơn",
#     "Nguyễn Đình Bắc", "Bùi Vĩ Hào", "Nguyễn Minh Quang", "Võ Hoàng Minh Khoa",
#     "Giáp Tuấn Dương", "Phạm Xuân Mạnh", "Lê Phạm Thành Long", "Triệu Việt Hưng"

# ]

SEED_PEOPLE = SEED_LOP



def get_wiki_links(title: str) -> dict:
    """
    Gọi Wikipedia API để lấy:
    - Summary (mô tả ngắn)
    - URL
    - Danh sách các bài Wikipedia được liên kết trong bài này

    Returns: {"summary": str, "url": str, "links": [str, ...]}
    """
    # Lấy summary và URL
    params_info = {
        "action": "query",
        "titles": title,
        "prop": "extracts|info",
        "exintro": True,
        "explaintext": True,
        "inprop": "url",
        "redirects": True,
        "format": "json"
    }

    summary = ""
    url = ""
    actual_title = title

    data = wiki_get(params_info)
    if not data:
        print(f"  [!] Không nhận được response cho '{title}'")
        return None

    pages = data.get("query", {}).get("pages", {})
    for page_id, page_data in pages.items():
        if page_id == "-1":
            print(f"  [404] Bài '{title}' không tồn tại trên Wikipedia.")
            return None
        actual_title = page_data.get("title", title)
        summary = page_data.get("extract", "")[:500]
        url = page_data.get("fullurl", "")

    # Lấy danh sách link trong bài (chỉ lấy link đến bài Wikipedia khác)
    params_links = {
        "action": "query",
        "titles": actual_title,
        "prop": "links",
        "plnamespace": 0,   # Chỉ lấy bài viết chính (namespace 0)
        "pllimit": "100",   # Tối đa 100 link mỗi lần
        "redirects": True,
        "format": "json"
    }

    links = []
    data2 = wiki_get(params_links)
    if data2:
        pages2 = data2.get("query", {}).get("pages", {})
        for page_id, page_data in pages2.items():
            if page_id == "-1":
                continue
            for link in page_data.get("links", []):
                link_title = link.get("title", "")
                if link_title:
                    links.append(link_title)

    return {
        "title": actual_title,
        "summary": summary,
        "url": url,
        "links": links
    }


def crawl_person(title: str):
    """Crawl một nhân vật: lấy thông tin và các link liên quan."""
    if is_crawled(title):
        print(f"  [SKIP] '{title}' đã được crawl rồi.")
        return

    print(f"  [CRAWL] Đang crawl: '{title}'")

    result = get_wiki_links(title)
    if result is None:
        print(f"  [404] Không tìm thấy bài '{title}' trên Wikipedia.")
        return

    actual_title = result["title"]

    # Thêm node vào database
    add_node(actual_title, result["url"], result["summary"], crawled=0)

    # Thêm các node liên kết (chưa crawl)
    for link in result["links"]:
        add_node(link)  # crawled=0 mặc định

    # Thêm các edge
    add_edges_bulk(actual_title, result["links"])

    # Đánh dấu đã crawl
    mark_crawled(actual_title)

    print(f"  [OK] '{actual_title}': {len(result['links'])} links")
    time.sleep(0.3)  # Tránh bị Wikipedia ban IP


def crawl_seeds(seed_list: list):
    """Crawl toàn bộ danh sách seed."""
    print(f"\n{'='*60}")
    print(f"BẮT ĐẦU CRAWL {len(seed_list)} NHÂN VẬT")
    print(f"{'='*60}\n")

    for i, person in enumerate(seed_list, 1):
        print(f"[{i}/{len(seed_list)}] {person}")
        crawl_person(person)

    stats = get_stats()
    print(f"\n{'='*60}")
    print(f"HOÀN THÀNH CRAWL SEED!")
    print(f"  Nodes: {stats['total_nodes']}")
    print(f"  Edges: {stats['total_edges']}")
    print(f"  Đã crawl: {stats['crawled_nodes']}")
    print(f"{'='*60}\n")


def crawl_expand(max_nodes: int = 200):
    """
    Mở rộng đồ thị bằng cách crawl thêm các node chưa được crawl.
    Ưu tiên crawl những node xuất hiện nhiều lần nhất (hub nodes).
    """
    from database import get_connection

    print(f"\n[EXPAND] Mở rộng đồ thị thêm {max_nodes} nodes...")

    conn = get_connection()
    # Lấy các node chưa crawl, ưu tiên node có nhiều edge nhất
    cursor = conn.execute("""
        SELECT n.title, COUNT(e.id) as degree
        FROM nodes n
        LEFT JOIN edges e ON e.source = n.title OR e.target = n.title
        WHERE n.crawled = 0
        GROUP BY n.title
        ORDER BY degree DESC
        LIMIT ?
    """, (max_nodes,))
    to_crawl = [row["title"] for row in cursor.fetchall()]
    conn.close()

    print(f"  Tìm thấy {len(to_crawl)} nodes cần crawl.")

    for i, title in enumerate(to_crawl, 1):
        print(f"  [{i}/{len(to_crawl)}]", end=" ")
        crawl_person(title)

    stats = get_stats()
    print(f"\n[EXPAND DONE] Nodes: {stats['total_nodes']}, Edges: {stats['total_edges']}")


if __name__ == "__main__":
    import sys

    # Khởi tạo database
    init_db()

    print("WIKIPEDIA BFS CRAWLER")
    print("Chọn chế độ:")
    print("  1. Crawl danh sách nhân vật mặc định (khuyến nghị lần đầu)")
    print("  2. Mở rộng đồ thị (crawl thêm nodes)")
    print("  3. Crawl một nhân vật cụ thể")
    print()

    choice = input("Nhập lựa chọn (1/2/3, mặc định=1): ").strip() or "1"

    if choice == "1":
        crawl_seeds(SEED_PEOPLE)

    elif choice == "2":
        n = input("Crawl thêm bao nhiêu nodes? (mặc định=200): ").strip()
        n = int(n) if n.isdigit() else 200
        crawl_expand(n)

    elif choice == "3":
        name = input("Nhập tên nhân vật (VD: Alan Turing): ").strip()
        if name:
            crawl_person(name)
        else:
            print("Tên không hợp lệ.")

    else:
        print("Lựa chọn không hợp lệ.")
        sys.exit(1)

    # Hiển thị thống kê cuối
    stats = get_stats()
    print(f"\nThống kê database:")
    print(f"  Tổng nodes : {stats['total_nodes']}")
    print(f"  Tổng edges : {stats['total_edges']}")
    print(f"  Đã crawl   : {stats['crawled_nodes']}")