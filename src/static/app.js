/* 校园易物前端：原生 JavaScript SPA，无第三方依赖。 */

const CATEGORIES = ["全部", "教材书籍", "电子产品", "宿舍生活", "运动户外", "其他"];
const CAT_META = {
  教材书籍: { emoji: "📚", gradient: "linear-gradient(135deg,#f2a65a,#e76f51)" },
  电子产品: { emoji: "🎧", gradient: "linear-gradient(135deg,#4ea8de,#4361a8)" },
  宿舍生活: { emoji: "🛏️", gradient: "linear-gradient(135deg,#63b7a3,#16836b)" },
  运动户外: { emoji: "🏀", gradient: "linear-gradient(135deg,#f4a261,#d2603a)" },
  其他: { emoji: "🎁", gradient: "linear-gradient(135deg,#9b8fe8,#6c63c7)" },
};
const CONDITIONS = ["全新", "九成新", "八成新", "七成新", "有使用痕迹"];
const STATUSES = ["在售", "已售", "下架"];

const state = {
  token: localStorage.getItem("cm_token") || "",
  user: null,
  view: "home",
  keyword: "",
  category: "",
  sort: "latest",
  editItem: null,
};

const $ = (selector) => document.querySelector(selector);
const viewRoot = $("#viewRoot");

function esc(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function notify(message, isError = false) {
  const el = document.createElement("div");
  el.className = "toast" + (isError ? " error" : "");
  el.textContent = message;
  $("#toastWrap").appendChild(el);
  setTimeout(() => el.remove(), 2800);
}

async function api(path, options = {}) {
  const headers = { "Content-Type": "application/json" };
  if (state.token) headers.Authorization = `Bearer ${state.token}`;
  const response = await fetch(path, { ...options, headers });
  let data = {};
  try { data = await response.json(); } catch (_) { /* ignore */ }
  if (!response.ok) throw new Error(data.error || `请求失败（${response.status}）`);
  return data;
}

function buildQuery(params) {
  const query = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => { if (v) query.set(k, v); });
  const s = query.toString();
  return s ? `?${s}` : "";
}

/* ---------- initialization ---------- */
async function init() {
  renderCategories();
  bindGlobalEvents();
  if (state.token) {
    try {
      const data = await api("/api/me");
      state.user = data.user;
    } catch (_) {
      logoutLocal();
    }
  }
  renderUserArea();
  await loadStats();
  await navigate("home");
  await runDemoParams();
}

function renderCategories() {
  $("#categoryRow").innerHTML = CATEGORIES.map(
    (c) => `<button type="button" class="cat-btn ${c === "全部" ? "active" : ""}" data-cat="${c}">${c}</button>`
  ).join("");
}

function bindGlobalEvents() {
  $("#brandBtn").addEventListener("click", () => navigate("home"));
  $("#mainNav").addEventListener("click", (e) => {
    const btn = e.target.closest("[data-view]");
    if (btn) navigate(btn.dataset.view);
  });
  $("#searchBtn").addEventListener("click", doSearch);
  $("#searchInput").addEventListener("keydown", (e) => { if (e.key === "Enter") doSearch(); });
  $("#categoryRow").addEventListener("click", (e) => {
    const btn = e.target.closest("[data-cat]");
    if (!btn) return;
    state.category = btn.dataset.cat === "全部" ? "" : btn.dataset.cat;
    document.querySelectorAll("[data-cat]").forEach((b) => b.classList.toggle("active", b === btn));
    if (state.view !== "home") navigate("home"); else renderHome();
  });
  document.addEventListener("click", (e) => {
    const closer = e.target.closest("[data-close]");
    if (closer) $("#" + closer.dataset.close).classList.add("hidden");
    const demoBtn = e.target.closest("[data-demo-user]");
    if (demoBtn) loginUser(demoBtn.dataset.demoUser, "123456");
  });
  $("#authModal").addEventListener("click", (e) => {
    const tab = e.target.closest("[data-auth]");
    if (tab) setAuthMode(tab.dataset.auth);
  });
  $("#authForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const form = e.currentTarget;
    const payload = Object.fromEntries(new FormData(form).entries());
    try {
      if (form.dataset.mode === "register") {
        const data = await api("/api/register", { method: "POST", body: JSON.stringify(payload) });
        acceptLogin(data);
        notify("注册成功，欢迎加入校园易物！");
      } else {
        await loginUser(payload.username, payload.password);
      }
    } catch (err) { notify(err.message, true); }
  });
  viewRoot.addEventListener("click", handleViewClick);
  viewRoot.addEventListener("change", (e) => {
    if (e.target.id === "sortSelect") {
      state.sort = e.target.value;
      renderHome();
    }
  });
  viewRoot.addEventListener("submit", (e) => {
    if (e.target.id === "publishForm") submitPublish(e);
  });
  $("#detailContent").addEventListener("click", handleDetailClick);
}

async function runDemoParams() {
  const params = new URLSearchParams(location.search);
  if (params.get("demo_user")) {
    await loginUser(params.get("demo_user"), "123456", true);
  }
  if (params.get("demo_view")) await navigate(params.get("demo_view"));
  if (params.get("demo_item")) await openDetail(Number(params.get("demo_item")));
  if (params.get("demo_auth")) showAuth(params.get("demo_auth") === "register" ? "register" : "login");
}

async function loadStats() {
  try {
    const s = await api("/api/stats");
    $("#statItems").textContent = s.on_sale;
    $("#statUsers").textContent = s.users;
    $("#statDeals").textContent = s.deals;
  } catch (_) { /* keep placeholders */ }
}

/* ---------- auth ---------- */
function setAuthMode(mode) {
  const form = $("#authForm");
  form.dataset.mode = mode;
  $("#registerExtra").classList.toggle("hidden", mode !== "register");
  $("#authTitle").textContent = mode === "register" ? "创建校园账号" : "欢迎回来";
  $("#authSubtitle").textContent = mode === "register" ? "填写基本信息，马上发布闲置" : "使用学号账号或演示账号进入校园易物";
  $("#authSubmit").textContent = mode === "register" ? "注册并登录" : "登录";
  document.querySelectorAll("[data-auth]").forEach((t) => t.classList.toggle("active", t.dataset.auth === mode));
}

function showAuth(mode = "login") {
  setAuthMode(mode);
  $("#authModal").classList.remove("hidden");
}

function acceptLogin(data) {
  state.token = data.token;
  state.user = data.user;
  localStorage.setItem("cm_token", data.token);
  $("#authModal").classList.add("hidden");
  renderUserArea();
  loadStats();
}

async function loginUser(username, password, silent = false) {
  try {
    const data = await api("/api/login", {
      method: "POST", body: JSON.stringify({ username, password }),
    });
    acceptLogin(data);
    if (!silent) notify(`欢迎回来，${data.user.display_name}！`);
    return true;
  } catch (err) {
    if (!silent) notify(err.message, true);
    return false;
  }
}

function logoutLocal() {
  state.token = "";
  state.user = null;
  localStorage.removeItem("cm_token");
}

async function logout() {
  try { await api("/api/logout", { method: "POST" }); } catch (_) { /* ignore */ }
  logoutLocal();
  renderUserArea();
  notify("已退出登录");
  navigate("home");
}

function renderUserArea() {
  const area = $("#userArea");
  if (state.user) {
    area.innerHTML = `
      <div class="user-chip">
        <span class="avatar">${esc(state.user.display_name[0])}</span>
        <span>${esc(state.user.display_name)}</span>
        <button class="link-btn" id="logoutBtn" type="button">退出</button>
      </div>`;
    $("#logoutBtn").addEventListener("click", logout);
  } else {
    area.innerHTML = `
      <button class="ghost-btn" id="loginBtn" type="button">登录</button>
      <button class="primary-btn" id="registerBtn" type="button">注册</button>`;
    $("#loginBtn").addEventListener("click", () => showAuth("login"));
    $("#registerBtn").addEventListener("click", () => showAuth("register"));
  }
}

function requireAuth() {
  if (!state.user) {
    showAuth("login");
    notify("请先登录后再操作", true);
    return false;
  }
  return true;
}

/* ---------- navigation and rendering ---------- */
async function navigate(view) {
  if (!["home", "publish", "favorites", "myitems", "orders", "inquiries"].includes(view)) view = "home";
  state.view = view;
  document.querySelectorAll("[data-view]").forEach((b) => b.classList.toggle("active", b.dataset.view === view));
  const renderers = {
    home: renderHome, publish: renderPublish, favorites: renderFavorites,
    myitems: renderMyItems, orders: renderOrders, inquiries: renderInquiries,
  };
  await renderers[view]();
}

function doSearch() {
  state.keyword = $("#searchInput").value.trim();
  navigate("home");
}

function pageHead(title, subtitle, right = "") {
  return `<div class="page-head"><div><h2>${esc(title)}</h2><p>${esc(subtitle)}</p></div>${right}</div>`;
}

function thumbStyle(item) {
  const meta = CAT_META[item.category] || CAT_META["其他"];
  return `background:${meta.gradient}`;
}

function cardHtml(item, options = {}) {
  const meta = CAT_META[item.category] || CAT_META["其他"];
  const statusClass = item.status === "已售" ? "sold" : item.status === "下架" ? "off" : "";
  return `
    <article class="item-card" data-open="${item.id}">
      <div class="thumb" style="${thumbStyle(item)}">
        <span class="badge">${esc(item.category)}</span>
        <span class="emoji">${meta.emoji}</span>
      </div>
      <div class="card-body">
        <h3 class="card-title">${esc(item.title)}</h3>
        <div class="card-desc">${esc(item.description)}</div>
        <div class="card-meta">
          <span>${esc(item.seller_name)}</span><span>👀 ${item.views}</span>
          ${options.showStatus ? `<span class="status-badge ${statusClass}">${esc(item.status)}</span>` : ""}
        </div>
        <div class="card-bottom">
          <span class="price"><small>¥</small>${Number(item.price).toFixed(2)}</span>
          <button class="fav-mini ${item.is_favorite ? "on" : ""}" data-fav="${item.id}" type="button">
            ${item.is_favorite ? "♥" : "♡"} ${item.favorite_count}
          </button>
        </div>
      </div>
    </article>`;
}

function renderGrid(items, options = {}) {
  return `<div class="grid">${items.length
    ? items.map((i) => cardHtml(i, options)).join("")
    : `<div class="empty"><span class="empty-icon">🗂️</span>${esc(options.emptyText || "暂时没有数据，去逛逛或发布第一件好物吧")}</div>`
  }</div>`;
}

async function renderHome() {
  viewRoot.innerHTML = pageHead(
    "发现校园好物",
    "全部商品来自本校同学，支持按分类、关键词和价格筛选",
    `<div class="toolbar"><select id="sortSelect">
       <option value="latest" ${state.sort === "latest" ? "selected" : ""}>最新发布</option>
       <option value="price_asc" ${state.sort === "price_asc" ? "selected" : ""}>价格从低到高</option>
       <option value="price_desc" ${state.sort === "price_desc" ? "selected" : ""}>价格从高到低</option>
       <option value="hot" ${state.sort === "hot" ? "selected" : ""}>最多浏览</option>
     </select></div>`
  ) + `<div id="itemGrid"><div class="loading">正在加载好物……</div></div>`;
  try {
    const query = buildQuery({ keyword: state.keyword, category: state.category, sort: state.sort });
    const data = await api("/api/items" + query);
    $("#itemGrid").innerHTML = renderGrid(data.items, {
      emptyText: state.keyword ? `没有找到与“${state.keyword}”相关的物品` : "暂时没有在售物品",
    });
  } catch (err) { $("#itemGrid").innerHTML = `<div class="empty">${esc(err.message)}</div>`; }
}

function renderPublish(item = null) {
  if (!requireAuth()) { viewRoot.innerHTML = pageHead("登录提示", "请先登录"); return; }
  state.editItem = item;
  const selected = (field, value) => (item && item[field] === value ? "selected" : "");
  const catOptions = CATEGORIES.filter((c) => c !== "全部")
    .map((c) => `<option value="${c}" ${selected("category", c)}>${c}</option>`).join("");
  const condOptions = CONDITIONS
    .map((c) => `<option value="${c}" ${selected("condition", c)}>${c}</option>`).join("");
  const statusOptions = STATUSES
    .map((s) => `<option value="${s}" ${selected("status", s)}>${s}</option>`).join("");
  viewRoot.innerHTML = pageHead(
    item ? "编辑物品信息" : "发布闲置物品",
    item ? "修改后将立即同步到商品列表" : "填写物品信息，几秒钟即可上架"
  ) + `
    <form class="form-card" id="publishForm">
      <div class="form-grid">
        <label class="full">物品标题<input name="title" maxlength="60" required placeholder="例如：高等数学第七版上下册" value="${esc(item?.title || "")}" /></label>
        <label>分类<select name="category" required>${catOptions}</select></label>
        <label>成色<select name="condition" required>${condOptions}</select></label>
        <label>价格（元）<input name="price" type="number" min="0.01" max="100000" step="0.01" required placeholder="0.00" value="${item ? Number(item.price).toFixed(2) : ""}" /></label>
        ${item ? `<label>状态<select name="status">${statusOptions}</select></label>` : ""}
        <label class="full">详细描述<textarea name="description" maxlength="1000" placeholder="介绍使用情况、交易方式、可取货地点……">${esc(item?.description || "")}</textarea></label>
      </div>
      <div class="action-row">
        <button class="primary-btn" type="submit">${item ? "保存修改" : "立即发布"}</button>
        <button class="ghost-btn" type="button" data-view="home">取消</button>
      </div>
      <div class="form-tip">提示：发布后可到「我的发布」中编辑、下架或标记已售；数据库使用 SQLite 持久化保存。</div>
    </form>`;
}

async function submitPublish(e) {
  const form = e.target;
  const payload = Object.fromEntries(new FormData(form).entries());
  payload.price = Number(payload.price);
  try {
    if (state.editItem) {
      await api(`/api/items/${state.editItem.id}`, { method: "PUT", body: JSON.stringify(payload) });
      notify("修改已保存");
    } else {
      await api("/api/items", { method: "POST", body: JSON.stringify(payload) });
      notify("发布成功，物品已上架！");
    }
    state.editItem = null;
    await navigate("myitems");
  } catch (err) { notify(err.message, true); }
}

async function renderFavorites() {
  if (!requireAuth()) { viewRoot.innerHTML = pageHead("登录提示", "请先登录查看收藏"); return; }
  viewRoot.innerHTML = pageHead("我的收藏", "收藏感兴趣的物品，方便稍后联系卖家") + `<div id="listArea">${loadingBlock()}</div>`;
  try {
    const data = await api("/api/favorites");
    $("#listArea").innerHTML = renderGrid(data.items, { emptyText: "还没有收藏，去首页逛逛吧" });
  } catch (err) { $("#listArea").innerHTML = errorBlock(err); }
}

async function renderMyItems() {
  if (!requireAuth()) { viewRoot.innerHTML = pageHead("登录提示", "请先登录"); return; }
  viewRoot.innerHTML = pageHead("我的发布", "管理自己发布的物品：编辑、下架或标记已售") + `<div id="listArea">${loadingBlock()}</div>`;
  try {
    const data = await api("/api/my/items");
    $("#listArea").innerHTML = renderGrid(data.items, { showStatus: true, emptyText: "还没有发布物品，点击顶部「发布物品」试试" });
  } catch (err) { $("#listArea").innerHTML = errorBlock(err); }
}

async function renderOrders() {
  if (!requireAuth()) { viewRoot.innerHTML = pageHead("登录提示", "请先登录"); return; }
  viewRoot.innerHTML = pageHead("交易意向", "买家发起意向，卖家确认成交后物品自动标记为已售") + `<div id="listArea">${loadingBlock()}</div>`;
  try {
    const data = await api("/api/orders");
    if (!data.orders.length) {
      $("#listArea").innerHTML = emptyBlock("还没有交易意向");
      return;
    }
    $("#listArea").innerHTML = `<div class="list-panel">${data.orders.map((o) => {
      const isBuyer = o.buyer_id === state.user.id;
      const action = o.status === "意向中"
        ? (isBuyer
            ? `<button class="small-btn" data-order="${o.id}" data-order-status="已取消">取消意向</button>`
            : `<button class="small-btn" data-order="${o.id}" data-order-status="已成交">确认成交</button>`)
        : `<span class="status-badge ${o.status === "已成交" ? "" : "sold"}">${esc(o.status)}</span>`;
      return `<div class="list-row">
        <div class="row-main">
          <p class="row-title">${esc(o.item_title)}</p>
          <p class="row-sub">${isBuyer ? `卖家：${esc(o.seller_name)}` : `买家：${esc(o.buyer_name)}`} · 发起于 ${esc(o.created_at)}</p>
        </div>
        <div class="row-side"><b class="price"><small>¥</small>${Number(o.item_price).toFixed(2)}</b>${action}</div>
      </div>`;
    }).join("")}</div>`;
  } catch (err) { $("#listArea").innerHTML = errorBlock(err); }
}

async function renderInquiries() {
  if (!requireAuth()) { viewRoot.innerHTML = pageHead("登录提示", "请先登录"); return; }
  viewRoot.innerHTML = pageHead("消息中心", "买卖双方围绕物品进行咨询与回复") + `<div id="listArea">${loadingBlock()}</div>`;
  try {
    const data = await api("/api/inquiries");
    if (!data.inquiries.length) {
      $("#listArea").innerHTML = emptyBlock("暂无咨询消息");
      return;
    }
    $("#listArea").innerHTML = `<div class="list-panel">${data.inquiries.map((q) => {
      const isSeller = q.seller_id === state.user.id;
      return `<div class="list-row">
        <div class="row-main">
          <p class="row-title">${esc(q.item_title)} · ${isSeller ? `${esc(q.buyer_name)} 问` : `回复 ${esc(q.seller_name)}`}</p>
          <p class="row-sub">${esc(q.content)}</p>
          ${q.reply ? `<p class="row-sub" style="color:var(--primary-dark)">卖家回复：${esc(q.reply)}</p>` : ""}
        </div>
        <div class="row-side"><small class="row-sub">${esc(q.created_at)}</small>
          ${isSeller && !q.reply ? `<button class="small-btn" data-reply="${q.id}">回复</button>` : ""}
        </div>
      </div>`;
    }).join("")}</div>`;
  } catch (err) { $("#listArea").innerHTML = errorBlock(err); }
}

function loadingBlock() { return `<div class="loading">加载中……</div>`; }
function emptyBlock(text) { return `<div class="empty"><span class="empty-icon">💬</span>${esc(text)}</div>`; }
function errorBlock(err) { return `<div class="empty">${esc(err.message)}</div>`; }

/* ---------- interactions ---------- */
async function handleViewClick(e) {
  const navBtn = e.target.closest("[data-view]");
  if (navBtn) { navigate(navBtn.dataset.view); return; }
  const favBtn = e.target.closest("[data-fav]");
  if (favBtn) {
    e.stopPropagation();
    if (!requireAuth()) return;
    try {
      const result = await api(`/api/items/${favBtn.dataset.fav}/favorite`, { method: "POST" });
      notify(result.favorited ? "已加入收藏" : "已取消收藏");
      await navigate(state.view);
    } catch (err) { notify(err.message, true); }
    return;
  }
  const openBtn = e.target.closest("[data-open]");
  if (openBtn) { openDetail(Number(openBtn.dataset.open)); return; }
  const orderBtn = e.target.closest("[data-order]");
  if (orderBtn) {
    try {
      const result = await api(`/api/orders/${orderBtn.dataset.order}/status`, {
        method: "PUT", body: JSON.stringify({ status: orderBtn.dataset.orderStatus }),
      });
      notify(result.message);
      await renderOrders();
    } catch (err) { notify(err.message, true); }
    return;
  }
  const replyBtn = e.target.closest("[data-reply]");
  if (replyBtn) {
    const reply = prompt("请输入回复内容：");
    if (!reply) return;
    try {
      await api(`/api/inquiries/${replyBtn.dataset.reply}/reply`, {
        method: "POST", body: JSON.stringify({ reply }),
      });
      notify("回复已发送");
      await renderInquiries();
    } catch (err) { notify(err.message, true); }
  }
}

async function openDetail(id) {
  try {
    const data = await api(`/api/items/${id}`);
    const item = data.item;
    const meta = CAT_META[item.category] || CAT_META["其他"];
    const isOwner = state.user && state.user.id === item.seller_id;
    let actions = "";
    if (!state.user) {
      actions = `<button class="primary-btn" data-detail-action="login">登录后联系卖家</button>`;
    } else if (isOwner) {
      actions = `
        <button class="primary-btn" data-detail-action="edit">编辑物品</button>
        <button class="ghost-btn" data-detail-action="status">${item.status === "在售" ? "标记已售" : "重新上架"}</button>
        <button class="danger-btn" data-detail-action="delete">删除物品</button>`;
    } else {
      actions = `
        <button class="primary-btn" data-detail-action="order">发起交易意向</button>
        <button class="ghost-btn" data-detail-action="inquiry">咨询卖家</button>
        <button class="ghost-btn" data-detail-action="fav">${item.is_favorite ? "♥ 已收藏" : "♡ 收藏"}</button>`;
    }
    $("#detailContent").innerHTML = `
      <button class="close-btn" type="button" data-close="detailModal">×</button>
      <div class="detail-thumb" style="${thumbStyle(item)}"><span class="emoji">${meta.emoji}</span></div>
      <div class="detail-info">
        <span class="tag">${esc(item.category)} · ${esc(item.condition)}</span>
        <h2>${esc(item.title)}</h2>
        <div class="detail-price"><small>¥</small>${Number(item.price).toFixed(2)}</div>
        <div class="detail-meta">
          <span class="detail-pill">👀 ${item.views} 次浏览</span>
          <span class="detail-pill">♥ ${item.favorite_count} 人收藏</span>
          <span class="detail-pill">状态：${esc(item.status)}</span>
        </div>
        <div class="seller-box">
          <span class="avatar">${esc(item.seller_name[0])}</span>
          <div><b>${esc(item.seller_name)}</b><small>${esc(item.seller_campus)} · 认证学生卖家</small></div>
        </div>
        <div class="detail-desc">${esc(item.description)}</div>
        <div class="action-row">${actions}</div>
        <p class="muted" style="margin-top:16px">发布于 ${esc(item.created_at)} · 校内自提 / 私信协商</p>
      </div>`;
    $("#detailContent").dataset.itemId = String(item.id);
    $("#detailModal").classList.remove("hidden");
  } catch (err) { notify(err.message, true); }
}

async function handleDetailClick(e) {
  const close = e.target.closest("[data-close]");
  if (close) { $("#detailModal").classList.add("hidden"); return; }
  const btn = e.target.closest("[data-detail-action]");
  if (!btn) return;
  const id = Number($("#detailContent").dataset.itemId);
  const action = btn.dataset.detailAction;
  if (action === "login") { $("#detailModal").classList.add("hidden"); showAuth("login"); return; }
  try {
    if (action === "edit") {
      const item = (await api(`/api/items/${id}`)).item;
      $("#detailModal").classList.add("hidden");
      await navigate("publish");
      renderPublish(item);
      return;
    }
    if (action === "fav") {
      const r = await api(`/api/items/${id}/favorite`, { method: "POST" });
      notify(r.favorited ? "已加入收藏" : "已取消收藏");
    }
    if (action === "inquiry") {
      const content = prompt("请输入想咨询的问题：");
      if (!content) return;
      const r = await api(`/api/items/${id}/inquiries`, {
        method: "POST", body: JSON.stringify({ content }),
      });
      notify(r.message);
    }
    if (action === "order") {
      const r = await api(`/api/items/${id}/orders`, { method: "POST" });
      notify(r.message);
    }
    if (action === "status") {
      const item = (await api(`/api/items/${id}`)).item;
      const next = item.status === "在售" ? "已售" : "在售";
      await api(`/api/items/${id}`, { method: "PUT", body: JSON.stringify({ status: next }) });
      notify(`物品已标记为${next}`);
    }
    if (action === "delete") {
      if (!confirm("确定要删除这件物品吗？此操作不可恢复。")) return;
      await api(`/api/items/${id}`, { method: "DELETE" });
      notify("物品已删除");
    }
    await openDetail(id);
  } catch (err) { notify(err.message, true); }
}

init();
