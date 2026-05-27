/**
 * main.js  –  Wikipedia BFS Pathfinder Frontend
 *
 * Nhiệm vụ:
 *   1. Autocomplete khi gõ tên nhân vật
 *   2. Gửi request POST /api/bfs khi bấm tìm kiếm
 *   3. Hiển thị kết quả đường đi (path chain)
 *   4. Vẽ đồ thị tương tác bằng Vis.js
 *   5. Crawl thêm dữ liệu nếu nhân vật chưa có
 */

// ─── DOM REFERENCES ──────────────────────────────────────────────
const inputStart     = document.getElementById("inputStart");
const inputEnd       = document.getElementById("inputEnd");
const acStart        = document.getElementById("autocompleteStart");
const acEnd          = document.getElementById("autocompleteEnd");
const btnSearch      = document.getElementById("btnSearch");
const btnSwap        = document.getElementById("btnSwap");
const btnFit         = document.getElementById("btnFit");
const btnExport      = document.getElementById("btnExport");
const rangeDepth     = document.getElementById("rangeDepth");
const rangeValue     = document.getElementById("rangeValue");
const resultBox      = document.getElementById("resultBox");
const resultSuccess  = document.getElementById("resultSuccess");
const resultNotFound = document.getElementById("resultNotFound");
const resultError    = document.getElementById("resultError");
const rDistance      = document.getElementById("rDistance");
const rVisited       = document.getElementById("rVisited");
const pathChain      = document.getElementById("pathChain");
const resultMsg      = document.getElementById("resultMsg");
const resultErrMsg   = document.getElementById("resultErrMsg");
const crawlSuggest   = document.getElementById("crawlSuggest");
const crawlStatus    = document.getElementById("crawlStatus");
const btnCrawlStart  = document.getElementById("btnCrawlStart");
const btnCrawlEnd    = document.getElementById("btnCrawlEnd");
const graphContainer = document.getElementById("graphContainer");
const graphPlaceholder = document.getElementById("graphPlaceholder");
const toast          = document.getElementById("toast");

let network = null;       // Vis.js network instance
let toastTimer = null;    // Timer để tắt toast

const IS_STATIC_DEMO = Boolean(window.WIKI_BFS_STATIC_DEMO);
let staticGraphCache = null;

async function loadStaticGraph() {
  if (!IS_STATIC_DEMO) return null;
  if (!staticGraphCache) {
    const resp = await fetch("data/wiki_graph.json");
    if (!resp.ok) {
      throw new Error("Kh\u00f4ng t\u1ea3i \u0111\u01b0\u1ee3c d\u1eef li\u1ec7u demo");
    }
    staticGraphCache = await resp.json();
  }
  return staticGraphCache;
}

function findStaticTitle(title, data) {
  if (data.adjacency[title]) return title;
  const normalized = title.toLocaleLowerCase("vi-VN");
  return data.nodes.find((node) => node.toLocaleLowerCase("vi-VN") === normalized) || title;
}

function staticSearchNodes(query, data, limit = 10) {
  const normalized = query.toLocaleLowerCase("vi-VN");
  return data.nodes
    .filter((node) => node.toLocaleLowerCase("vi-VN").includes(normalized))
    .slice(0, limit);
}

async function runStaticBFS(start, end, maxDepth) {
  const data = await loadStaticGraph();
  const adjacency = data.adjacency;
  const startNode = findStaticTitle(start, data);
  const endNode = findStaticTitle(end, data);

  if (!adjacency[startNode]) {
    return {
      success: true,
      found: false,
      error: `Kh\u00f4ng t\u00ecm th\u1ea5y '${start}' trong d\u1eef li\u1ec7u demo.`,
      visited_count: 0,
      path: [],
      distance: -1,
      graph: { nodes: [], edges: [] }
    };
  }

  if (!adjacency[endNode]) {
    return {
      success: true,
      found: false,
      error: `Kh\u00f4ng t\u00ecm th\u1ea5y '${end}' trong d\u1eef li\u1ec7u demo.`,
      visited_count: 0,
      path: [],
      distance: -1,
      graph: { nodes: [], edges: [] }
    };
  }

  const queue = [[startNode, 0]];
  const visited = new Set([startNode]);
  const parent = new Map([[startNode, null]]);
  let visitedCount = 1;

  while (queue.length) {
    const [node, depth] = queue.shift();
    if (depth >= maxDepth) continue;

    for (const neighbor of adjacency[node] || []) {
      if (visited.has(neighbor)) continue;

      visited.add(neighbor);
      parent.set(neighbor, node);
      visitedCount += 1;

      if (neighbor === endNode) {
        const path = [];
        let current = endNode;
        while (current) {
          path.push(current);
          current = parent.get(current);
        }
        path.reverse();

        return {
          success: true,
          found: true,
          path,
          distance: path.length - 1,
          visited_count: visitedCount,
          graph: buildStaticGraphData(path, adjacency),
          error: null
        };
      }

      queue.push([neighbor, depth + 1]);
    }
  }

  return {
    success: true,
    found: false,
    error: `Kh\u00f4ng t\u00ecm th\u1ea5y \u0111\u01b0\u1eddng \u0111i gi\u1eefa '${startNode}' v\u00e0 '${endNode}' trong v\u00f2ng ${maxDepth} b\u01b0\u1edbc. \u0110\u00e3 duy\u1ec7t ${visitedCount} node.`,
    visited_count: visitedCount,
    path: [],
    distance: -1,
    graph: { nodes: [], edges: [] }
  };
}

function buildStaticGraphData(path, adjacency) {
  const allNodes = new Set(path);
  const edgesSet = new Set();
  const pathSet = new Set(path);

  for (const node of path) {
    for (const neighbor of adjacency[node] || []) {
      allNodes.add(neighbor);
      if (allNodes.size > 100) break;
    }
    if (allNodes.size > 100) break;
  }

  const nodes = Array.from(allNodes).map((node) => {
    const isOnPath = pathSet.has(node);
    return {
      id: node,
      label: node,
      group: isOnPath ? "path" : "neighbor",
      isStart: node === path[0],
      isEnd: node === path[path.length - 1],
      pathIndex: isOnPath ? path.indexOf(node) : -1,
      title: `<b>${node}</b>`
    };
  });

  const edges = [];
  let edgeId = 0;
  const addEdge = (source, target, onPath) => {
    const key = [source, target].sort().join("||");
    if (edgesSet.has(key)) return;
    edgesSet.add(key);
    edges.push({
      id: `e${edgeId}`,
      from: source,
      to: target,
      onPath,
      arrows: onPath ? "to" : undefined
    });
    edgeId += 1;
  };

  for (let i = 0; i < path.length - 1; i += 1) {
    addEdge(path[i], path[i + 1], true);
  }

  for (const node of path) {
    for (const neighbor of adjacency[node] || []) {
      if (allNodes.has(neighbor)) addEdge(node, neighbor, false);
    }
  }

  return { nodes, edges };
}

// ─── KHỞI ĐỘNG ───────────────────────────────────────────────────
window.addEventListener("DOMContentLoaded", () => {
  loadStats();
  setupAutocomplete(inputStart, acStart);
  setupAutocomplete(inputEnd, acEnd);
  setupQuickExamples();
});

// ─── THỐNG KÊ DATABASE ───────────────────────────────────────────
async function loadStats() {
  try {
    const data = IS_STATIC_DEMO
      ? { success: true, data: (await loadStaticGraph()).stats }
      : await (await fetch("/api/stats")).json();

    if (data.success) {
      document.getElementById("statNodes").textContent   = data.data.total_nodes.toLocaleString();
      document.getElementById("statEdges").textContent   = data.data.total_edges.toLocaleString();
      document.getElementById("statCrawled").textContent = data.data.crawled_nodes.toLocaleString();
    }
  } catch (e) {
    console.warn("Kh\u00f4ng t\u1ea3i \u0111\u01b0\u1ee3c stats:", e);
  }
}

// ─── AUTOCOMPLETE ────────────────────────────────────────────────
function setupAutocomplete(input, dropdown) {
  let debounceTimer;

  input.addEventListener("input", () => {
    clearTimeout(debounceTimer);
    const q = input.value.trim();

    if (q.length < 2) {
      closeDropdown(dropdown);
      return;
    }

    // Debounce 250ms để tránh gọi API liên tục
    debounceTimer = setTimeout(() => fetchSuggestions(q, input, dropdown), 250);
  });

  // Đóng dropdown khi click ra ngoài
  document.addEventListener("click", (e) => {
    if (!input.contains(e.target) && !dropdown.contains(e.target)) {
      closeDropdown(dropdown);
    }
  });

  // Keyboard navigation
  input.addEventListener("keydown", (e) => {
    const items = dropdown.querySelectorAll("li");
    const active = dropdown.querySelector("li.active");
    if (e.key === "ArrowDown") {
      e.preventDefault();
      if (!active) items[0]?.classList.add("active");
      else {
        active.classList.remove("active");
        (active.nextElementSibling || items[0])?.classList.add("active");
      }
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      if (active) {
        active.classList.remove("active");
        (active.previousElementSibling || items[items.length - 1])?.classList.add("active");
      }
    } else if (e.key === "Enter") {
      if (active) {
        input.value = active.textContent;
        closeDropdown(dropdown);
      }
    } else if (e.key === "Escape") {
      closeDropdown(dropdown);
    }
  });
}

async function fetchSuggestions(query, input, dropdown) {
  try {
    const data = IS_STATIC_DEMO
      ? { success: true, results: staticSearchNodes(query, await loadStaticGraph()) }
      : await (await fetch(`/api/search?q=${encodeURIComponent(query)}`)).json();

    if (data.success && data.results.length > 0) {
      renderDropdown(data.results, input, dropdown);
    } else {
      closeDropdown(dropdown);
    }
  } catch (e) {
    closeDropdown(dropdown);
  }
}

function renderDropdown(results, input, dropdown) {
  dropdown.innerHTML = "";
  results.forEach((title) => {
    const li = document.createElement("li");
    li.textContent = title;
    li.addEventListener("mousedown", (e) => {
      e.preventDefault();
      input.value = title;
      closeDropdown(dropdown);
    });
    dropdown.appendChild(li);
  });
  dropdown.classList.add("open");
}

function closeDropdown(dropdown) {
  dropdown.classList.remove("open");
  dropdown.innerHTML = "";
}

// ─── RANGE SLIDER ────────────────────────────────────────────────
rangeDepth.addEventListener("input", () => {
  rangeValue.textContent = rangeDepth.value;
});

// ─── SWAP ────────────────────────────────────────────────────────
btnSwap.addEventListener("click", () => {
  const tmp = inputStart.value;
  inputStart.value = inputEnd.value;
  inputEnd.value = tmp;
  showToast("Đã hoán đổi 2 nhân vật", "info");
});

// ─── QUICK EXAMPLES ──────────────────────────────────────────────
function setupQuickExamples() {
  document.querySelectorAll(".quick-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      inputStart.value = btn.dataset.a;
      inputEnd.value   = btn.dataset.b;
      runBFS();
    });
  });
}

// ─── TÌM KIẾM BFS ───────────────────────────────────────────────
btnSearch.addEventListener("click", runBFS);

// Cũng cho phép bấm Enter ở input
[inputStart, inputEnd].forEach((inp) => {
  inp.addEventListener("keydown", (e) => {
    if (e.key === "Enter") runBFS();
  });
});

async function runBFS() {
  const start = inputStart.value.trim();
  const end   = inputEnd.value.trim();
  const depth = parseInt(rangeDepth.value);

  if (!start || !end) {
    showToast("Vui l\u00f2ng nh\u1eadp t\u00ean 2 nh\u00e2n v\u1eadt!", "error");
    return;
  }

  if (start === end) {
    showToast("2 nh\u00e2n v\u1eadt ph\u1ea3i kh\u00e1c nhau!", "error");
    return;
  }

  // Loading state
  setLoading(true);
  hideAllResults();
  resultBox.classList.add("hidden");

  try {
    const data = IS_STATIC_DEMO
      ? await runStaticBFS(start, end, depth)
      : await (await fetch("/api/bfs", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ start, end, max_depth: depth })
        })).json();

    if (!data.success) {
      showErrorResult(data.error || "L\u1ed7i kh\u00f4ng x\u00e1c \u0111\u1ecbnh");
      return;
    }

    if (data.found) {
      showSuccessResult(data);
      drawGraph(data.graph, data.path);
    } else {
      showNotFoundResult(data.error, start, end);
    }

  } catch (e) {
    const msg = IS_STATIC_DEMO
      ? "Kh\u00f4ng t\u1ea3i \u0111\u01b0\u1ee3c d\u1eef li\u1ec7u demo. H\u00e3y th\u1eed t\u1ea3i l\u1ea1i trang."
      : "Kh\u00f4ng th\u1ec3 k\u1ebft n\u1ed1i t\u1edbi server. Ki\u1ec3m tra xem Flask \u0111ang ch\u1ea1y ch\u01b0a.";
    showErrorResult(msg);
  } finally {
    setLoading(false);
    resultBox.classList.remove("hidden");
    loadStats(); // C?p nh?t stats
  }
}

function setLoading(on) {
  btnSearch.disabled = on;
  btnSearch.classList.toggle("loading", on);
}

function hideAllResults() {
  resultSuccess.classList.add("hidden");
  resultNotFound.classList.add("hidden");
  resultError.classList.add("hidden");
}

function showSuccessResult(data) {
  resultSuccess.classList.remove("hidden");
  rDistance.textContent = data.distance;
  rVisited.textContent  = data.visited_count.toLocaleString();

  // Vẽ chuỗi đường đi
  pathChain.innerHTML = "";
  data.path.forEach((node, i) => {
    // Node
    const nodeEl = document.createElement("div");
    nodeEl.className = "path-node"
      + (i === 0 ? " start" : "")
      + (i === data.path.length - 1 ? " end" : "");

    const numEl = document.createElement("span");
    numEl.className = "path-num";
    numEl.textContent = i + 1;

    const nameEl = document.createElement("span");
    nameEl.textContent = node;

    // Click vào node → mở Wikipedia
    nodeEl.style.cursor = "pointer";
    nodeEl.title = "Mở Wikipedia";
    nodeEl.addEventListener("click", () => {
      window.open(`https://en.wikipedia.org/wiki/${encodeURIComponent(node)}`, "_blank");
    });

    nodeEl.append(numEl, nameEl);
    pathChain.appendChild(nodeEl);

    // Mũi tên giữa các node (trừ node cuối)
    if (i < data.path.length - 1) {
      const arrow = document.createElement("div");
      arrow.className = "path-arrow";
      arrow.textContent = "↓";
      pathChain.appendChild(arrow);
    }
  });

  showToast(`Tìm thấy đường đi ${data.distance} bước!`, "success");
}

function showNotFoundResult(msg, start, end) {
  resultNotFound.classList.remove("hidden");
  resultMsg.textContent = msg;

  // Gợi ý crawl nếu lỗi do thiếu dữ liệu
  if (!IS_STATIC_DEMO && msg && msg.includes("database")) {
    crawlSuggest.classList.remove("hidden");
    btnCrawlStart.textContent = `Crawl "${start}"`;
    btnCrawlEnd.textContent   = `Crawl "${end}"`;
    btnCrawlStart.onclick = () => crawlNode(start);
    btnCrawlEnd.onclick   = () => crawlNode(end);
  } else {
    crawlSuggest.classList.add("hidden");
  }
}

function showErrorResult(msg) {
  resultError.classList.remove("hidden");
  resultErrMsg.textContent = msg;
  showToast(msg, "error");
}

// ─── CRAWL NODE ──────────────────────────────────────────────────
async function crawlNode(title) {
  crawlStatus.textContent = `⟳ Đang crawl "${title}"...`;
  btnCrawlStart.disabled = true;
  btnCrawlEnd.disabled   = true;

  try {
    const resp = await fetch("/api/crawl", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title })
    });
    const data = await resp.json();

    if (data.success) {
      crawlStatus.textContent = `✓ ${data.message}`;
      showToast(data.message, "success");
      loadStats();
    } else {
      crawlStatus.textContent = `✗ ${data.error}`;
      showToast(data.error, "error");
    }
  } catch (e) {
    crawlStatus.textContent = "✗ Lỗi kết nối server";
  } finally {
    btnCrawlStart.disabled = false;
    btnCrawlEnd.disabled   = false;
  }
}

// ─── VIS.JS GRAPH ────────────────────────────────────────────────
function drawGraph(graphData, path) {
  if (!graphData || !graphData.nodes.length) return;

  graphPlaceholder.classList.add("hidden");

  // Xóa đồ thị cũ nếu có
  if (network) {
    network.destroy();
    network = null;
  }

  const pathSet = new Set(path);

  // Tùy chỉnh hiển thị từng node
  const nodes = graphData.nodes.map((n) => {
    let color, size, font, borderWidth;

    if (n.isStart) {
      color = { background: "#3ddc97", border: "#2ab87a", highlight: { background: "#4dffa8", border: "#3ddc97" } };
      size = 28;
      font = { color: "#000", size: 13, face: "Space Mono", bold: true };
      borderWidth = 3;
    } else if (n.isEnd) {
      color = { background: "#ff5b7f", border: "#cc3a5e", highlight: { background: "#ff7a99", border: "#ff5b7f" } };
      size = 28;
      font = { color: "#fff", size: 13, face: "Space Mono", bold: true };
      borderWidth = 3;
    } else if (n.group === "path") {
      color = { background: "#5b8fff", border: "#3a72e0", highlight: { background: "#80aaff", border: "#5b8fff" } };
      size = 20;
      font = { color: "#fff", size: 12, face: "DM Sans" };
      borderWidth = 2;
    } else {
      color = { background: "#1e2330", border: "#2a2f3d", highlight: { background: "#2a3050", border: "#3d4560" } };
      size = 14;
      font = { color: "#7a8099", size: 11, face: "DM Sans" };
      borderWidth = 1;
    }

    // Label: rút gọn nếu dài
    const label = n.label.length > 20 ? n.label.substring(0, 18) + "…" : n.label;

    return {
      id: n.id,
      label,
      title: `<div style="background:#1a1e26;border:1px solid #2a2f3d;border-radius:6px;padding:8px 12px;font-family:DM Sans,sans-serif;font-size:12px;color:#e8eaf0;max-width:200px;">
                <b style="color:#5b8fff">${n.label}</b><br/>
                <a href="https://en.wikipedia.org/wiki/${encodeURIComponent(n.id)}" 
                   target="_blank" 
                   style="color:#3ddc97;font-size:11px;text-decoration:none;">→ Mở Wikipedia</a>
              </div>`,
      color,
      size,
      font,
      borderWidth,
      shape: n.isStart || n.isEnd ? "hexagon" : (n.group === "path" ? "dot" : "dot"),
    };
  });

  // Tùy chỉnh hiển thị từng edge
  const edges = graphData.edges.map((e) => ({
    id: e.id,
    from: e.from,
    to: e.to,
    color: e.onPath
      ? { color: "#5b8fff", highlight: "#80aaff", opacity: 1 }
      : { color: "#2a2f3d", highlight: "#3d4560", opacity: 0.6 },
    width: e.onPath ? 3 : 1,
    dashes: !e.onPath,
    arrows: e.onPath ? { to: { enabled: true, scaleFactor: 0.7 } } : undefined,
    smooth: { type: "curvedCW", roundness: 0.1 }
  }));

  const visNodes = new vis.DataSet(nodes);
  const visEdges = new vis.DataSet(edges);

  const options = {
    physics: {
      enabled: true,
      barnesHut: {
        gravitationalConstant: -4000,
        centralGravity: 0.5,
        springLength: 120,
        springConstant: 0.04,
        damping: 0.4,
      },
      stabilization: { iterations: 200, updateInterval: 25 }
    },
    interaction: {
      tooltipDelay: 200,
      hideEdgesOnDrag: true,
      hover: true,
    },
    layout: {
      improvedLayout: true,
    }
  };

  network = new vis.Network(graphContainer, { nodes: visNodes, edges: visEdges }, options);

  // Tắt physics sau khi ổn định
  network.on("stabilized", () => {
    network.setOptions({ physics: { enabled: false } });
  });

  // Double-click mở Wikipedia
  network.on("doubleClick", (params) => {
    if (params.nodes.length > 0) {
      const nodeId = params.nodes[0];
      window.open(`https://en.wikipedia.org/wiki/${encodeURIComponent(nodeId)}`, "_blank");
    }
  });
}

// ─── GRAPH TOOLBAR ────────────────────────────────────────────────
btnFit.addEventListener("click", () => {
  if (network) {
    network.fit({ animation: { duration: 500, easingFunction: "easeInOutQuad" } });
  }
});

btnExport.addEventListener("click", () => {
  if (!network) {
    showToast("Chưa có đồ thị để xuất!", "error");
    return;
  }

  // Dùng canvas để xuất PNG
  const canvas = graphContainer.querySelector("canvas");
  if (canvas) {
    const link = document.createElement("a");
    link.download = "wiki-bfs-graph.png";
    link.href = canvas.toDataURL("image/png");
    link.click();
    showToast("Đã xuất ảnh đồ thị!", "success");
  }
});

// ─── TOAST NOTIFICATION ──────────────────────────────────────────
function showToast(message, type = "info") {
  clearTimeout(toastTimer);
  toast.textContent = message;
  toast.className = `toast ${type}`;

  toastTimer = setTimeout(() => {
    toast.classList.add("hidden");
  }, 3000);
}
