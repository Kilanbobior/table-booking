/* TableBook — сайт бронирования столиков (без сборки, чистый JS). Все запросы идут только в API Gateway (/api/...).
   Страницы: #/ рестораны · #/r/:id ресторан и свободное время · #/login · #/bookings · #/bookings/:id · #/profile · #/mail · #/admin */
"use strict";

const API = window.BOOKING_API || "";         // nginx проксирует /api на gateway; для локальной отладки — полный URL
const $view = document.getElementById("view");
const money = (v, c = "MDL") => `${Number(v).toLocaleString("ru-RU", { minimumFractionDigits: 2 })} ${c}`;
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch]));
const STATUS = { pending_deposit: "ожидает депозит", confirmed: "подтверждена", seated: "гость в зале", completed: "визит завершён",
  cancelled: "отменена", pending: "ожидает", succeeded: "успешно", failed: "отклонён" };
const REASON = { customer: "отменена гостем", payment_failed: "депозит не прошёл" };
const CUISINE = { moldovan: "молдавская", italian: "итальянская", japanese: "японская", steak: "стейк-хаус", author: "авторская",
  georgian: "грузинская" };
const ZONE = { hall: "зал", terrace: "терраса", vip: "VIP" };
const when = (iso) => new Date(iso).toLocaleString("ru-RU", { day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit" });
const isoDate = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
const hours = (r) => `${String(r.open_hour).padStart(2, "0")}:00–${String(r.close_hour % 24).padStart(2, "0")}:00`;

// ── хранилище (только удобства этого браузера) ───────────────────────────────────────────────────────
const store = {
  get(k, d) { try { const v = localStorage.getItem(k); return v ? JSON.parse(v) : d; } catch { return d; } },
  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* приватный режим */ } },
  del(k) { try { localStorage.removeItem(k); } catch { /* */ } },
};
let session = store.get("session", null);        // {access, refresh, email, role, user_id}

// ── API ──────────────────────────────────────────────────────────────────────────────────────────────
class ApiError extends Error {
  constructor(status, body) {
    const e = (body && body.error) || {};
    super(e.message || `HTTP ${status}`);
    this.status = status; this.code = e.code || "error"; this.details = e.details; this.requestId = e.request_id;
  }
}

function decodeJwt(t) {
  try { return JSON.parse(atob(t.split(".")[1].replace(/-/g, "+").replace(/_/g, "/"))); } catch { return {}; }
}

function setSession(tokens, email) {
  const c = decodeJwt(tokens.access_token);
  session = { access: tokens.access_token, refresh: tokens.refresh_token, email: email || c.email, role: c.role, user_id: c.sub };
  store.set("session", session);
}

function logout(silent) {
  if (session?.refresh) fetch(API + "/api/auth/logout", { method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh_token: session.refresh }) }).catch(() => {});
  session = null; store.del("session");
  if (!silent) toast("Вы вышли из аккаунта");
  location.hash = "#/";
}

async function api(method, path, body, retried) {
  const headers = { "Content-Type": "application/json" };
  if (session) headers.Authorization = `Bearer ${session.access}`;
  let r;
  try {
    r = await fetch(API + path, { method, headers, body: body === undefined ? undefined : JSON.stringify(body) });
  } catch {
    throw new ApiError(0, { error: { code: "network_error", message: "API Gateway недоступен" } });
  }
  const data = r.status === 204 ? null : await r.json().catch(() => null);
  if (r.status === 401 && data?.error?.code === "token_expired" && session?.refresh && !retried) {
    const rr = await fetch(API + "/api/auth/refresh", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh_token: session.refresh }) });
    if (rr.ok) { setSession(await rr.json(), session.email); return api(method, path, body, true); }
    logout(true); toast("Сессия истекла — войдите снова", "bad"); throw new ApiError(401, data);
  }
  if (!r.ok) throw new ApiError(r.status, data);
  return data;
}

function toast(text, kind = "", err) {
  const el = document.createElement("div");
  el.className = `toast ${kind}`;
  el.innerHTML = esc(text) + (err ? `<br><code>${err.status} ${esc(err.code)}${err.requestId ? " · request_id " + esc(err.requestId.slice(0, 8)) : ""}</code>` : "");
  const box = document.getElementById("toasts");
  box.appendChild(el);
  while (box.children.length > 3) box.firstChild.remove();       // не больше трёх сообщений сразу
  setTimeout(() => el.remove(), kind === "bad" ? 6000 : 3500);
}
const fail = (e) => toast(e.message, "bad", e);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const fieldErrors = (e) => e.details?.map?.((x) => `${x.field}: ${x.message}`).join("; ") || e.message;

// ── навигация ────────────────────────────────────────────────────────────────────────────────────────
function renderNav() {
  const h = location.hash || "#/";
  const link = (href, label) => `<a href="${href}" class="${h === href || (href !== "#/" && h.startsWith(href)) ? "active" : ""}">${label}</a>`;
  let html = link("#/", "Рестораны");
  if (session) {
    html += link("#/bookings", "Мои брони") + link("#/mail", "Уведомления") + link("#/profile", "Профиль");
    if (session.role === "admin") html += link("#/admin", "Админка");
    html += `<a href="#/logout" title="${esc(session.email)}">Выйти <span class="role">${esc(session.role)}</span></a>`;
  } else {
    html += link("#/login", "Войти");
  }
  document.getElementById("nav").innerHTML = html;
}

const routes = [
  [/^#?\/?$/, restaurantsPage], [/^#\/r\/(.+)$/, restaurantPage], [/^#\/login$/, loginPage],
  [/^#\/bookings$/, bookingsPage], [/^#\/bookings\/(.+)$/, bookingPage], [/^#\/profile$/, profilePage],
  [/^#\/mail$/, mailPage], [/^#\/admin$/, adminPage], [/^#\/logout$/, () => logout()],
];
let routeToken = 0;
async function route() {
  renderNav();
  const h = location.hash || "#/";
  const my = ++routeToken;
  for (const [rx, fn] of routes) {
    const m = h.match(rx);
    if (m) {
      try { await fn(m[1], () => my === routeToken); }
      catch (e) { if (e instanceof ApiError) { $view.innerHTML = `<div class="empty">Ошибка: ${esc(e.message)}</div>`; fail(e); } else throw e; }
      return;
    }
  }
  $view.innerHTML = `<div class="empty">Страница не найдена</div>`;
}
window.addEventListener("hashchange", route);

function needLogin() {
  if (session) return false;
  $view.innerHTML = `<div class="panel narrow"><p>Нужно войти в аккаунт.</p><a class="btn primary" href="#/login">Войти</a></div>`;
  return true;
}

// ── рестораны ────────────────────────────────────────────────────────────────────────────────────────
let filters = { cuisine: "", search: "", guests: "" };
document.getElementById("search-form").addEventListener("submit", (e) => {
  e.preventDefault(); filters.search = document.getElementById("search").value.trim();
  if (location.hash !== "#/" && location.hash !== "") location.hash = "#/"; else restaurantsPage();
});

async function restaurantsPage() {
  const qs = new URLSearchParams({ limit: 100 });
  if (filters.cuisine) qs.set("cuisine", filters.cuisine);
  if (filters.search) qs.set("search", filters.search);
  if (filters.guests) qs.set("guests", filters.guests);
  const [cuisines, page] = await Promise.all([api("GET", "/api/cuisines"), api("GET", "/api/restaurants?" + qs)]);
  const pickC = (c, name) => `<button class="kind ${filters.cuisine === c ? "on" : ""}" data-c="${c}">${esc(name)}</button>`;
  const title = filters.search ? `Нашлось по запросу «${esc(filters.search)}»` : "Где ужинаем сегодня?";
  $view.innerHTML = `
    <section class="hero"><h1>${title}</h1>
      <p class="lede">Выберите ресторан и время — столик закрепится за вами, пока вы оплачиваете депозит.</p></section>
    <div class="filters"><div class="kinds">${pickC("", "Любая кухня")}${cuisines.map((c) => pickC(c, CUISINE[c] || c)).join("")}</div>
      <label class="party">Компания <select id="guests"><option value="">сколько угодно</option>
        ${[1, 2, 3, 4, 5, 6, 8, 10].map((n) => `<option value="${n}" ${String(n) === filters.guests ? "selected" : ""}>${n} ${n === 1 ? "гость" : n < 5 ? "гостя" : "гостей"}</option>`).join("")}</select></label></div>
    ${page.items.length ? `<ol class="index">${page.items.map(restaurantRow).join("")}</ol>`
      : `<div class="empty">Под эти условия ресторанов нет. Попробуйте другую кухню или меньшую компанию.</div>`}`;
  $view.querySelectorAll("[data-c]").forEach((b) => b.onclick = () => { filters.cuisine = b.dataset.c; restaurantsPage(); });
  $view.querySelector("#guests").onchange = (e) => { filters.guests = e.target.value; restaurantsPage(); };
}

function restaurantRow(r) {
  return `<li><a class="entry" href="#/r/${r.id}">
    <span class="entry-name">${esc(r.name)}</span>
    <span class="entry-about">${esc(CUISINE[r.cuisine] || r.cuisine)} кухня, ${esc(r.address)}<br>
      <span class="entry-desc">${esc(r.description)}</span></span>
    <span class="entry-hours">${hours(r)}<br><span class="entry-desc">до ${r.max_guests} за столом</span></span>
    <span class="entry-dep">${money(r.deposit_per_guest, r.currency)}<br><span class="entry-desc">депозит с гостя</span></span>
  </a></li>`;
}

let pick = { date: isoDate(new Date(Date.now() + 86400000)), guests: 2 };

async function restaurantPage(id, alive) {
  const [r, tables] = await Promise.all([api("GET", `/api/restaurants/${id}`), api("GET", `/api/restaurants/${id}/tables`)]);
  if (!alive()) return;
  const today = isoDate(new Date());
  $view.innerHTML = `<a class="back" href="#/">Все рестораны</a>
    <div class="place">
      <section class="place-info">
        <h1 class="place-name">${esc(r.name)}</h1>
        <p class="lede">${esc(r.description)}</p>
        <dl class="facts">
          <dt>Кухня</dt><dd>${esc(CUISINE[r.cuisine] || r.cuisine)}</dd>
          <dt>Адрес</dt><dd>${esc(r.city)}, ${esc(r.address)}</dd>
          <dt>Открыто</dt><dd>${hours(r)}</dd>
          <dt>Депозит</dt><dd>${money(r.deposit_per_guest, r.currency)} с гостя, засчитывается в счёт</dd>
        </dl>
        <h2>Зал</h2>
        <ul class="floor">${tables.map((t) => `<li><b>${esc(t.code)}</b><span>${t.seats} ${t.seats < 5 ? "места" : "мест"}, ${ZONE[t.zone] || t.zone}</span></li>`).join("")}</ul>
      </section>
      <section class="reserve">
        <h2>Забронировать столик</h2>
        <div class="pickers"><label>Дата<input type="date" id="d" min="${today}" value="${pick.date}"></label>
          <label>Гостей<input type="number" id="g" min="1" max="30" value="${pick.guests}"></label></div>
        <div id="slots"></div>
        <label class="comment">Пожелания<input id="comment" maxlength="300" placeholder="день рождения, у окна…"></label>
        <div id="berr" class="err"></div>
      </section>
    </div>`;
  const load = async () => {
    pick = { date: $view.querySelector("#d").value, guests: Number($view.querySelector("#g").value) || 1 };
    const box = document.getElementById("slots");
    if (pick.guests > r.max_guests) { box.innerHTML = `<p class="err">Самый большой столик здесь — на ${r.max_guests} гостей.</p>`; return; }
    try {
      const a = await api("GET", `/api/restaurants/${id}/availability?date=${pick.date}&guests=${pick.guests}`);
      const btn = (s) => `<button class="slot" data-t="${s.time}" ${s.free_tables ? "" : "disabled"}
        title="${s.free_tables ? "свободно столиков: " + s.free_tables : "занято"}">${s.time}</button>`;
      const day = a.slots.filter((s) => s.time < "17:00"), eve = a.slots.filter((s) => s.time >= "17:00");
      const group = (name, list) => list.length ? `<div class="slot-group"><span>${name}</span><div class="slots">${list.map(btn).join("")}</div></div>` : "";
      box.innerHTML = a.slots.length ? `${group("Днём", day)}${group("Вечером", eve)}
        <p class="hint">Столик ваш на 2 часа. Зачёркнутое время уже занято.</p>` : `<p class="hint">На эту дату свободного времени нет — выберите другой день.</p>`;
      box.querySelectorAll("[data-t]").forEach((b) => b.onclick = () => book(r, b.dataset.t, b));
    } catch (e) { box.innerHTML = ""; fail(e); }
  };
  $view.querySelector("#d").onchange = load;
  $view.querySelector("#g").onchange = load;
  load();
}

async function book(r, time, btn) {
  if (!session) { toast("Войдите, чтобы забронировать"); location.hash = "#/login"; return; }
  btn.disabled = true;
  const comment = document.getElementById("comment").value.trim();
  try {
    const b = await api("POST", "/api/bookings", { restaurant_id: r.id, starts_at: `${pick.date}T${time}:00`,
      guests: pick.guests, comment: comment || null });
    toast(`Столик ${b.table_code} удержан — оплатите депозит`, "ok");
    location.hash = `#/bookings/${b.id}`;
  } catch (e) {
    btn.disabled = false;
    if (e.code === "phone_required") { toast("Сначала укажите телефон в профиле", "bad", e); location.hash = "#/profile"; return; }
    if (e.code === "no_tables_available") document.getElementById("berr").textContent = "Это время только что заняли — выберите другое.";
    fail(e);
  }
}

// ── вход / регистрация ───────────────────────────────────────────────────────────────────────────────
function loginPage() {
  if (session) { location.hash = "#/"; return; }
  let mode = "login";
  const draw = () => {
    $view.innerHTML = `<div class="panel narrow">
      <div class="tabs"><button class="btn ${mode === "login" ? "primary" : ""}" data-m="login">Вход</button>
        <button class="btn ${mode === "register" ? "primary" : ""}" data-m="register">Регистрация</button></div>
      <form class="form" id="f">
        ${mode === "register" ? `<label>Имя<input name="full_name" required maxlength="120"></label>` : ""}
        <label>Email<input name="email" type="email" required></label>
        <label>Пароль<input name="password" type="password" required minlength="${mode === "register" ? 8 : 1}"></label>
        <button class="btn primary">${mode === "login" ? "Войти" : "Создать аккаунт"}</button>
        <div id="ferr" class="err"></div>
      </form>
      <p class="muted">Администратор: admin@example.com / Admin123!</p></div>`;
    $view.querySelectorAll("[data-m]").forEach((b) => b.onclick = () => { mode = b.dataset.m; draw(); });
    document.getElementById("f").onsubmit = async (ev) => {
      ev.preventDefault();
      const d = Object.fromEntries(new FormData(ev.target));
      try {
        if (mode === "register") { await api("POST", "/api/auth/register", d); toast("Аккаунт создан", "ok"); }
        setSession(await api("POST", "/api/auth/login", { email: d.email, password: d.password }), d.email);
        toast(`Добро пожаловать, ${session.email}`, "ok");
        location.hash = mode === "register" ? "#/profile" : "#/";
      } catch (e) { document.getElementById("ferr").textContent = fieldErrors(e); fail(e); }
    };
  };
  draw();
}

// ── профиль ──────────────────────────────────────────────────────────────────────────────────────────
async function profilePage(_, alive) {
  if (needLogin()) return;
  let p = null;
  for (let i = 0; i < 10 && !p; i++) {                    // профиль создаётся асинхронно по событию user.registered
    try { p = await api("GET", "/api/users/me"); }
    catch (e) {
      if (e.code !== "profile_not_found") throw e;
      $view.innerHTML = `<div class="wait"><span class="spin"></span>Профиль создаётся (событие user.registered → user-service)…</div>`;
      await sleep(500); if (!alive()) return;
    }
  }
  if (!p) throw new ApiError(404, { error: { code: "profile_not_found", message: "Профиль ещё не создан" } });
  $view.innerHTML = `<h1>Профиль</h1><div class="panel narrow"><form class="form" id="pf">
    <label>Email<input value="${esc(p.email)}" disabled></label>
    <label>Имя<input name="full_name" value="${esc(p.full_name)}" required></label>
    <label>Телефон — нужен ресторану для связи<input name="phone" value="${esc(p.phone || "")}" placeholder="+373 69 123456" required></label>
    <label>Город<input name="city" value="${esc(p.city || "")}" placeholder="Chisinau"></label>
    <label>Пожелания по умолчанию<input name="preferences" value="${esc(p.preferences || "")}" maxlength="300" placeholder="столик у окна, без глютена…"></label>
    <button class="btn primary">Сохранить</button><div id="perr" class="err"></div></form></div>`;
  document.getElementById("pf").onsubmit = async (ev) => {
    ev.preventDefault();
    const d = Object.fromEntries(new FormData(ev.target));
    const body = { full_name: d.full_name, phone: d.phone, preferences: d.preferences || null };
    if (d.city) body.city = d.city;
    try { await api("PATCH", "/api/users/me", body); toast("Профиль сохранён", "ok"); }
    catch (e) { document.getElementById("perr").textContent = fieldErrors(e); fail(e); }
  };
}

// ── брони ────────────────────────────────────────────────────────────────────────────────────────────
async function bookingsPage() {
  if (needLogin()) return;
  const list = await api("GET", "/api/bookings?limit=50");
  $view.innerHTML = `<h1>Мои брони</h1>${list.length ? `<div class="panel"><table>
    <tr><th>Бронь</th><th>Ресторан</th><th>Когда</th><th class="num">Гостей</th><th class="num">Депозит</th><th>Статус</th></tr>
    ${list.map((b) => `<tr><td><a href="#/bookings/${b.id}">${b.id.slice(0, 8)}</a></td><td>${esc(b.restaurant_name)}</td>
      <td>${when(b.starts_at)}</td><td class="num">${b.guests}</td>
      <td class="num">${money(b.deposit, b.currency)}</td><td>${pill(b.status)}</td></tr>`).join("")}</table></div>`
    : `<div class="empty">Броней пока нет. <a href="#/">Выбрать ресторан</a></div>`}`;
}

const pill = (s) => `<span class="pill ${s}">${STATUS[s] || s}</span>`;

function steps(b) {
  const flow = ["pending_deposit", "confirmed", "seated", "completed"];
  if (b.status === "cancelled") return `<div class="steps"><div class="done">столик удержан</div><div class="bad">отменена</div></div>`;
  const at = flow.indexOf(b.status);
  return `<div class="steps">${["столик удержан", "депозит оплачен", "гость в зале", "визит завершён"].map((l, i) => `<div class="${i <= at ? "done" : ""}">${l}</div>`).join("")}</div>`;
}

async function bookingPage(id, alive) {
  if (needLogin()) return;
  const s = await api("GET", `/api/bookings/${id}/summary`);      // aggregation в gateway: бронь + депозит
  const b = s.booking, pay = s.payment;
  $view.innerHTML = `<p><a href="#/bookings">← мои брони</a></p>
    <div class="panel"><h1>${esc(b.restaurant_name)} ${pill(b.status)}</h1>${steps(b)}
      ${b.cancel_reason ? `<p class="err">Причина отмены: ${REASON[b.cancel_reason] || esc(b.cancel_reason)}</p>` : ""}
      <table><tr><th>Когда</th><td>${when(b.starts_at)} – ${new Date(b.ends_at).toLocaleTimeString("ru-RU", { hour: "2-digit", minute: "2-digit" })}</td></tr>
        <tr><th>Гостей</th><td>${b.guests}</td></tr><tr><th>Столик</th><td>${esc(b.table_code)}</td></tr>
        <tr><th>Гость</th><td>${esc(b.guest_name)} · ${esc(b.phone)}</td></tr>
        ${b.comment ? `<tr><th>Пожелания</th><td>${esc(b.comment)}</td></tr>` : ""}
        <tr><th>Депозит</th><td><b>${money(b.deposit, b.currency)}</b></td></tr></table></div>
    <div class="panel" id="paybox"></div>`;
  const box = document.getElementById("paybox");
  const warn = s.warnings?.length ? `<div class="note">${s.warnings.map(esc).join("<br>")}</div>` : "";

  if (b.status === "pending_deposit") {
    if (!pay) {
      box.innerHTML = `${warn}<div class="wait"><span class="spin"></span>Платёж создаётся (событие booking.created → payment-service)…</div>`;
      await sleep(700); if (alive()) bookingPage(id, alive); return;
    }
    box.innerHTML = `<h2>Депозит ${pill(pay.status)}</h2>
      <div class="note">Тестовый платёжный провайдер: номер карты не вводится, выберите тестовую карту.</div>
      <div class="cards-tok">
        <label><input type="radio" name="tok" value="tok_visa" checked> Visa •••• 4242 — <b>успешная оплата</b></label>
        <label><input type="radio" name="tok" value="tok_declined"> Карта, которую банк отклонит — <b>отказ</b></label>
        <label><input type="radio" name="tok" value="tok_insufficient_funds"> Карта без денег — <b>недостаточно средств</b></label>
        <label><input type="radio" name="tok" value="tok_timeout"> Провайдер не отвечает — <b>таймаут (3 с)</b></label></div>
      <button class="btn primary" id="paybtn">Оплатить ${money(b.deposit, b.currency)}</button>
      <button class="btn danger" id="cancelbtn">Отменить бронь</button><div id="payres"></div>`;
    document.getElementById("paybtn").onclick = async (ev) => {
      ev.target.disabled = true;
      const tok = box.querySelector("input[name=tok]:checked").value;
      const res = document.getElementById("payres");
      res.innerHTML = `<div class="wait"><span class="spin"></span>Связь с платёжным провайдером…</div>`;
      try { await api("POST", `/api/payments/${b.id}/pay`, { card_token: tok }); toast("Депозит оплачен", "ok"); }
      catch (e) {
        fail(e);
        if (e.code === "provider_timeout") { res.innerHTML = `<p class="err">Провайдер не ответил — платёж остался «ожидает», можно повторить.</p>`; ev.target.disabled = false; return; }
      }
      await waitStatus(b.id, alive, res);
    };
    document.getElementById("cancelbtn").onclick = async () => {
      try { await api("POST", `/api/bookings/${b.id}/cancel`); toast("Бронь отменена, столик освобождается", "ok"); bookingPage(id, alive); }
      catch (e) { fail(e); }
    };
  } else {
    box.innerHTML = `<h2>Депозит ${pay ? pill(pay.status) : ""}</h2>${warn}${pay ? `<p class="muted">
      ${pay.provider_ref ? `Транзакция ${esc(pay.provider_ref)}` : ""} ${pay.failure_reason ? `Причина: ${esc(pay.failure_reason)}` : ""}
      ${pay.paid_at ? ` · ${new Date(pay.paid_at).toLocaleString("ru-RU")}` : ""}</p>` : ""}`;
  }
}

async function waitStatus(id, alive, res) {
  // статус брони меняет booking-service, когда получит событие payment.succeeded / payment.failed
  res.innerHTML = `<div class="wait"><span class="spin"></span>Ждём подтверждения: payment.* → RabbitMQ → booking-service…</div>`;
  for (let i = 0; i < 30; i++) {
    await sleep(400); if (!alive()) return;
    const b = await api("GET", `/api/bookings/${id}`);
    if (b.status !== "pending_deposit") return bookingPage(id, alive);
  }
  res.innerHTML = `<p class="err">Статус пока не изменился — обновите страницу позже.</p>`;
}

// ── уведомления ──────────────────────────────────────────────────────────────────────────────────────
async function mailPage() {
  if (needLogin()) return;
  const list = await api("GET", "/api/notifications?limit=50");
  $view.innerHTML = `<h1>Уведомления</h1><p class="muted">Письма отправляет notification-service по событиям из RabbitMQ.
    Полностью их видно в почтовом ящике Mailpit: <a href="http://localhost:8025" target="_blank">localhost:8025</a></p>
    <div class="panel">${list.length ? list.map((n) => `<div class="mail"><span class="pill">${esc(n.type)}</span>
      <span class="muted">${new Date(n.created_at).toLocaleString("ru-RU")}</span>
      <div class="subj">${esc(n.subject)}</div><div class="body">${esc(n.body)}</div></div>`).join("") : `<div class="empty">Пока пусто</div>`}</div>`;
}

// ── админка ──────────────────────────────────────────────────────────────────────────────────────────
async function adminPage() {
  if (needLogin()) return;
  if (session.role !== "admin") { $view.innerHTML = `<div class="empty">Только для администратора (403)</div>`; return; }
  const [page, bookings] = await Promise.all([api("GET", "/api/restaurants?limit=100"), api("GET", "/api/bookings?all=true&limit=50")]);
  $view.innerHTML = `<h1>Админка</h1>
    <div class="panel"><h2>Брони всех гостей</h2>${bookings.length ? `<table>
      <tr><th>Бронь</th><th>Ресторан</th><th>Когда</th><th>Гость</th><th class="num">Гостей</th><th>Статус</th><th></th></tr>
      ${bookings.map((b) => `<tr><td><a href="#/bookings/${b.id}">${b.id.slice(0, 8)}</a></td><td>${esc(b.restaurant_name)} · ${esc(b.table_code)}</td>
        <td>${when(b.starts_at)}</td><td>${esc(b.guest_name)}<br><span class="muted">${esc(b.phone)}</span></td><td class="num">${b.guests}</td>
        <td>${pill(b.status)}</td><td class="num">
        ${b.status === "confirmed" ? `<button class="btn small" data-seat="${b.id}">Гость пришёл</button>` : ""}
        ${b.status === "seated" ? `<button class="btn small" data-done="${b.id}">Завершить</button>` : ""}</td></tr>`).join("")}</table>`
      : `<div class="empty">Броней нет</div>`}</div>
    <div class="panel"><h2>Рестораны</h2><table>
      <tr><th>Ресторан</th><th class="num">Открытие</th><th class="num">Закрытие</th><th class="num">Депозит</th><th></th></tr>
      ${page.items.map((r) => `<tr><td>${esc(r.name)}<br><span class="muted">${esc(r.slug)} · до ${r.max_guests} гостей</span></td>
        <td class="num"><input type="number" min="0" max="23" value="${r.open_hour}" data-open="${r.id}"></td>
        <td class="num"><input type="number" min="1" max="24" value="${r.close_hour}" data-close="${r.id}"></td>
        <td class="num"><input type="number" step="0.01" min="0" value="${r.deposit_per_guest}" data-dep="${r.id}"></td>
        <td class="num"><button class="btn small" data-save="${r.id}">Сохранить</button>
          <button class="btn small danger" data-off="${r.id}">Скрыть</button></td></tr>`).join("")}</table>
      <h2>Новый ресторан</h2><form class="form" id="nr"><div class="two">
        <label>Slug<input name="slug" required pattern="[a-z0-9-]+" maxlength="60" placeholder="georgian-house"></label>
        <label>Название<input name="name" required></label>
        <label>Кухня<input name="cuisine" required placeholder="georgian"></label><label>Город<input name="city" value="Chisinau" required></label>
        <label>Адрес<input name="address" required></label><label>Депозит с гостя, MDL<input name="deposit_per_guest" type="number" step="0.01" min="0" value="100" required></label>
        <label>Открытие (час)<input name="open_hour" type="number" min="0" max="23" value="12"></label>
        <label>Закрытие (час)<input name="close_hour" type="number" min="1" max="24" value="23"></label></div>
        <label>Описание<textarea name="description" rows="2"></textarea></label>
        <button class="btn primary">Добавить</button></form>
      <h2>Новый столик</h2><form class="form" id="nt"><div class="two">
        <label>Ресторан<select name="rid">${page.items.map((r) => `<option value="${r.id}">${esc(r.name)}</option>`).join("")}</select></label>
        <label>Номер<input name="code" required maxlength="16" placeholder="T7"></label>
        <label>Мест<input name="seats" type="number" min="1" max="30" value="4"></label>
        <label>Зона<select name="zone"><option value="hall">зал</option><option value="terrace">терраса</option><option value="vip">VIP</option></select></label></div>
        <button class="btn primary">Добавить столик</button></form></div>`;
  const status = async (id, s) => { try { await api("PATCH", `/api/bookings/${id}/status`, { status: s }); toast(`Бронь ${id.slice(0, 8)}: ${STATUS[s]}`, "ok"); adminPage(); } catch (e) { fail(e); } };
  $view.querySelectorAll("[data-seat]").forEach((b) => b.onclick = () => status(b.dataset.seat, "seated"));
  $view.querySelectorAll("[data-done]").forEach((b) => b.onclick = () => status(b.dataset.done, "completed"));
  $view.querySelectorAll("[data-save]").forEach((b) => b.onclick = async () => {
    const id = b.dataset.save, v = (a) => $view.querySelector(`[data-${a}="${id}"]`).value;
    try {
      await api("PATCH", `/api/restaurants/${id}`, { open_hour: Number(v("open")), close_hour: Number(v("close")), deposit_per_guest: v("dep") });
      toast("Ресторан обновлён", "ok");
    } catch (e) { fail(e); }
  });
  $view.querySelectorAll("[data-off]").forEach((b) => b.onclick = async () => {
    try { await api("DELETE", `/api/restaurants/${b.dataset.off}`); toast("Ресторан скрыт", "ok"); adminPage(); } catch (e) { fail(e); }
  });
  document.getElementById("nr").onsubmit = async (ev) => {
    ev.preventDefault();
    const d = Object.fromEntries(new FormData(ev.target));
    try {
      await api("POST", "/api/restaurants", { ...d, open_hour: Number(d.open_hour), close_hour: Number(d.close_hour) });
      toast("Ресторан добавлен — добавьте ему столики", "ok"); adminPage();
    } catch (e) { toast(fieldErrors(e), "bad", e); }
  };
  document.getElementById("nt").onsubmit = async (ev) => {
    ev.preventDefault();
    const d = Object.fromEntries(new FormData(ev.target));
    try {
      await api("POST", `/api/restaurants/${d.rid}/tables`, { code: d.code, seats: Number(d.seats), zone: d.zone });
      toast(`Столик ${d.code} добавлен`, "ok"); adminPage();
    } catch (e) { toast(fieldErrors(e), "bad", e); }
  };
}

// ── состояние сервисов ───────────────────────────────────────────────────────────────────────────────
async function checkStatus() {
  const dot = document.getElementById("status-dot"), txt = document.getElementById("status-text");
  try {
    const r = await fetch(API + "/api/status");
    const s = await r.json();
    const svc = Object.entries(s.services);
    const up = svc.filter(([, v]) => v.status === "ready").length;
    dot.className = "dot " + (up === svc.length ? "ok" : "bad");
    txt.textContent = `сервисы: ${up}/${svc.length} готовы`;
    document.getElementById("status-btn").title = svc.map(([n, v]) => `${n}: ${v.status}`).join("\n");
  } catch { dot.className = "dot bad"; txt.textContent = "API Gateway недоступен"; }
}
document.getElementById("status-btn").onclick = () => { checkStatus(); toast(document.getElementById("status-btn").title || "проверка…"); };

checkStatus(); setInterval(checkStatus, 15000);
route();
