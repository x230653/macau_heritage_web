// Single-page static player. Only media time drives cues and points of interest.
const $ = id => document.getElementById(id);
const audio = $("audio-player");
const slider = $("progress-slider");
const reader = $("reader");
const transcript = $("transcript");
const app = $("app-main");
const reduced = matchMedia("(prefers-reduced-motion: reduce)");
const session = navigator.mediaSession;
const finite = Number.isFinite;
const list = value => Array.isArray(value) ? value.filter(Boolean) : [];
const clean = value => typeof value === "string" ? value.trim() : "";
const label = (...values) => values.map(clean).find(Boolean) || "";
const join = (...values) => values.map(clean).filter(Boolean).join(" · ");
const pad = n => String(n).padStart(2, "0");
const clock = s => finite(s) && s >= 0 ? pad(Math.floor(s / 60)) + ":" + pad(Math.floor(s % 60)) : "--:--";
const clamp = (n, max) => Math.min(Math.max(n, 0), max);
const rateOptions = [1, 1.25, 1.5];
let catalog, episode, panel = null, events = [], ordered = [], rate = 1;
let originPoint = null, nearest = false, geoRequest = 0;
let points = [], activePoi = null, defaultStub = "", promoLabel = "";
let cues = [], activeCue = -1, anchorIndex = 0;
let seeking = null, blobUrl = "", blobRequest = null, generation = 0, scrubbing = null;
let playAttempt = 0;

function node(tag, className = "", value = "") {
  const element = document.createElement(tag);
  element.className = className;
  element.textContent = clean(value);
  return element;
}

function button(text, action, cls) {
  const el = node("button", cls, text);
  el.onclick = action;
  return el;
}

function https(value) {
  try {
    const url = new URL(clean(value));
    if (url.protocol === "https:" && !url.username && !url.password) return url;
  } catch { /* Invalid optional link. */ }
  return null;
}

function link(parent, text, url, cls) {
  if (!url) return;
  const a = node("a", cls, text);
  a.href = url.href;
  a.target = "_blank";
  a.rel = "noopener noreferrer";
  parent.append(a);
}

function duration() {
  if (finite(audio.duration) && audio.duration > 0) return audio.duration;
  return finite(episode.duration_sec) && episode.duration_sec > 0 ? episode.duration_sec : 0;
}

// Episode identity never depends on distance or current sort order.
function distance(ep) {
  const pos = ep.location;
  if (!originPoint || !finite(pos?.lat) || !finite(pos?.lng)) return Infinity;
  const rad = x => x * Math.PI / 180;
  const h = Math.sin(rad(pos.lat - originPoint.lat) / 2) ** 2 +
    Math.cos(rad(pos.lat)) * Math.cos(rad(originPoint.lat)) *
    Math.sin(rad(pos.lng - originPoint.lng) / 2) ** 2;
  return 12742000 * Math.asin(Math.sqrt(Math.min(1, h)));
}

function walk(ep) {
  const m = distance(ep);
  if (Number.isInteger(ep.walking_minutes) && ep.walking_minutes > 0)
    return "路線步行約 " + ep.walking_minutes + " 分鐘";
  if (!finite(m) || m > 15000) return "";
  return (originPoint.sim ? "模擬 · " : "") + "距此步行約 " + Math.max(1, Math.round(m / 75)) + " 分鐘";
}

function showEpisodes() {
  ordered = [...catalog.episodes];
  if (nearest) ordered.sort((a, b) => distance(a) - distance(b));
  $("count").textContent = "選集 · 共 " + ordered.length + " 集";
  $("nearest").setAttribute("aria-pressed", nearest);
  $("route").setAttribute("aria-pressed", !nearest);
  $("play-nearest").hidden = !nearest || !finite(distance(ordered[0]));
  $("walk").textContent = walk(episode);
  $("episode-selector").replaceChildren(...ordered.map(ep => {
    const item = button("", () => choose(ep), "episode");
    const names = node("span", "", ep.zh);
    if (ep.pt) {
      const pt = node("span", "", ep.pt);
      pt.lang = "pt";
      names.append(pt);
    }
    const m = distance(ep);
    const dist = finite(m) ? (originPoint.sim ? "模擬 " : "") +
      (m < 1000 ? Math.round(m) + " m" : (m / 1000).toFixed(1) + " km") : "";
    names.append(node("span", "small", join(ep.route_tag, dist, walk(ep).replace(/^模擬 · /, ""))));
    item.append(node("span", "serial", ep.number), names);
    if (ep.id === episode.id) {
      item.setAttribute("aria-current", "true");
      item.append(node("span", "small selected", audio.paused ? "✓ 已選" : "✓ 正在聽"));
    } else item.append(node("span", "small", clock(ep.duration_sec)));
    return item;
  }));
}

function sortFrom(pos, message) {
  geoRequest++;
  originPoint = pos;
  nearest = Boolean(pos);
  $("geo").textContent = message;
  showEpisodes();
}

function locate() {
  const request = ++geoRequest;
  const reject = () => {
    if (request === geoRequest) sortFrom(null, "未能定位，已保留路線順序。");
  };
  if (!navigator.geolocation) return reject();
  $("geo").textContent = "正在定位…";
  navigator.geolocation.getCurrentPosition(({coords}) => {
    if (request === geoRequest) sortFrom({ lat: coords.latitude, lng: coords.longitude }, "已按目前位置由近至遠排列");
  }, reject, { timeout: 8000, maximumAge: 60000, enableHighAccuracy: true });
}

function initChooser() {
  $("route").onclick = () => {
    geoRequest++;
    nearest = false;
    $("geo").textContent = originPoint?.sim ? "模擬定位 · " + originPoint.label : "";
    showEpisodes();
  };
  $("nearest").onclick = () => originPoint ?
    sortFrom(originPoint, originPoint.sim ? "模擬定位 · " + originPoint.label : "依 GPS 距離排序") : locate();
  $("locate").onclick = locate;
  $("play-nearest").onclick = () => choose(ordered[0], true);
  for (const loc of list(catalog.sim_locations)) {
    if (!clean(loc.label) || !finite(loc.lat) || !finite(loc.lng)) continue;
    $("presets").append(button(loc.label, () => {
      sortFrom({ ...loc, sim: true }, "模擬定位 · " + loc.label);
      $("simulator").open = false;
      $("chooser").querySelector(".scroll").scrollTop = 0;
    }));
  }
  $("simulator").hidden = !$("presets").childElementCount;
  $("source").textContent = label(catalog.site?.subtitle, "AI 雙人語音導覽");
  link($("source"), label(catalog.site?.source_name, "景點資料來源"), https(catalog.site?.source_url));
}

function setPanel(name) {
  const old = panel;
  panel = name;
  stopMotion();
  for (const id of ["drawer", "chooser"]) {
    const open = id === name;
    $(id).toggleAttribute("inert", !open);
    $(id).classList.toggle("open", open);
    $(id === "drawer" ? "stub" : "sign").setAttribute("aria-expanded", open);
  }
  $("handle").setAttribute("aria-expanded", name === "drawer");
  $("drawer").dataset.state = name === "drawer" ? "EXPANDED" : "COLLAPSED";
  $("reading").toggleAttribute("inert", !!name);
  $("stub").toggleAttribute("inert", !!name);
  $("sign").toggleAttribute("inert", !!name && app.classList.contains("short"));
  $("return").hidden = !!name || mode !== "USER_BROWSING";
  if (name === "drawer") {
    const body = $("drawer-body");
    body.scrollTop = activePoi ? activePoi.el.offsetTop - body.offsetTop : 0;
    $("handle").focus({ preventScroll: true });
  } else if (name === "chooser") {
    showEpisodes();
    $("chooser").querySelector(".scroll").scrollTop = 0;
    $("close").focus({ preventScroll: true });
  } else if (old) {
    $(old === "drawer" ? "stub" : "sign").focus({ preventScroll: true });
    syncCue(audio.currentTime, true);
    watchCue();
  }
  idle();
}

// Only the handle and stub capture a vertical gesture. The ticket body scrolls freely.
function bindHandle(el, opening) {
  let start, suppress = false;
  const toggle = () => setPanel(opening ? "drawer" : null);
  el.onclick = e => { if (!suppress || !e.detail) toggle(); };
  el.onpointerdown = e => {
    if (!e.isPrimary || e.button !== 0) return;
    suppress = false;
    start = e;
    el.setPointerCapture(e.pointerId);
  };
  el.onpointercancel = () => { start = null; };
  el.onpointerup = e => {
    if (start?.pointerId !== e.pointerId) return;
    const dx = Math.abs(e.clientX - start.clientX);
    const dy = (e.clientY - start.clientY) * (opening ? -1 : 1);
    start = null;
    suppress = Math.max(dx, Math.abs(dy)) > 6;
    if (dy >= 32 && dy > dx * 1.5) toggle();
  };
}

function mapAction(foot, card) {
  const maps = raw => {
    const url = https(raw);
    if (url && ((["www.google.com", "google.com"].includes(url.hostname) && /^\/maps(?:\/|$)/.test(url.pathname)) ||
      ["maps.google.com", "maps.app.goo.gl"].includes(url.hostname))) return url;
  };
  const title = clean(card.title);
  const same = title && title === clean(episode.location?.name);
  const direct = maps(card.cta_url) || (same && maps(episode.location.maps_url));
  if (direct) link(foot, "Google Maps 導航 ↗", direct, "map");
  else if (title) link(foot, "在 Google Maps 搜尋 ↗",
    new URL("https://www.google.com/maps/search/?api=1&query=" + encodeURIComponent("澳門 " + title)), "map");
}

function ticket(card, index) {
  const offer = card.type === "offer";
  const el = node("article", offer ? "ticket offer" : "ticket");
  const body = node("div", "ticket-body");
  const head = node("div", "ticket-head");
  const foot = node("div", "ticket-foot");
  const serial = pad(index + 1);
  const title = label(card.title, offer ? "商戶優惠" : "景點 " + (index + 1));
  if (offer) {
    head.append(node("span", "seal", "商戶優惠"), node("span", "", join(card.sponsor_label, card.badge)));
    const code = clean(card.promo_code);
    if (code) {
      const copy = button("複製優惠碼", async () => {
        try {
          await navigator.clipboard.writeText(code);
          copy.textContent = "已複製 ✓";
        } catch { copy.textContent = "請手動選取優惠碼"; }
      });
      foot.append(node("code", "", code), copy);
    }
    link(foot, label(card.cta_label, "查看優惠") + " ↗", https(card.cta_url));
  } else {
    head.append(node("span", "serial", join(episode.number, serial, card.badge)), node("span", "current", "講到這裡"));
    mapAction(foot, card);
    const sec = card.trigger_sec;
    const jump = button("從 " + clock(sec) + " 播放", () => seekToPosition(sec, true));
    if (finite(sec) && sec >= 0) foot.append(jump);
    points.push({ el, title, sec, jump, serial });
  }
  body.append(head, node("h3", "", title), node("p", "", card.subtitle), node("p", "small", card.meta));
  el.append(body, foot);
  return el;
}

function promotions(cards) {
  const partner = c => c.type === "offer" || c.type === "ad";
  const local = cards.filter(partner);
  const global = list(catalog.ads).filter(c => partner(c) && !local.some(l => l.id && l.id === c.id));
  const matched = global.filter(c => list(c.zones).includes(label(episode.ad_zone, "central")));
  const pool = local.concat(matched.length ? matched : global.map(c => ({ ...c, sponsor_label: "精選合作" })));
  pool.sort((a,b) => Number(a.type === "ad") - Number(b.type === "ad"));
  $("partners").hidden = !pool.length;
  $("btn-rotate-ad").hidden = pool.length < 2;
  if (!pool.length) return "";
  let index = 0;
  const display = () => {
    const c = pool[index];
    if (c.type === "offer") {
      $("partner-title").textContent = "商戶優惠";
      $("promotion").replaceChildren(ticket(c, index));
    } else {
      $("partner-title").textContent = "廣告";
      const ad = node("article", "advert");
      ad.append(node("p", "small", join(c.sponsor_label, c.badge)), node("h4", "", c.title), node("p", "", c.subtitle));
      link(ad, label(c.cta_label, "查看詳情") + " ↗", https(c.cta_url));
      $("promotion").replaceChildren(ad);
    }
  };
  $("btn-rotate-ad").onclick = () => { index = (index + 1) % pool.length; display(); };
  display();
  return pool[0].type === "offer" ? (matched.length ? "周邊優惠" : "精選合作") : "廣告";
}

function showTickets() {
  points = [];
  activePoi = null;
  const cards = list(episode.cards);
  const places = cards.filter(c => c.type === "poi" || !clean(c.type));
  $("cards-list").replaceChildren(...places.map(ticket));
  promoLabel = promotions(cards);
  showEvents();
  $("stamp").textContent = "";
  $("stub").classList.remove("flash");
}

function showEvents() {
  const related = events.filter(e => list(e.related_episodes).includes(episode.id) || list(episode.related_event_ids).includes(e.id));
  $("events-section").hidden = !related.length;
  $("events-list").replaceChildren(...related.map(e => {
    const item = node("article", "event");
    item.append(node("p", "small", join(e.tag, e.date_text)), node("h4", "", e.title),
      node("p", "", e.summary), node("p", "small", e.venue));
    link(item, "活動詳情 ↗", https(e.url));
    return item;
  }));
  defaultStub = points.length ? "本集景點 · " + points.length + " 處" : related.length ? "本區活動" : promoLabel;
  $("stub").hidden = !defaultStub;
  $("drawer-title").textContent = defaultStub;
  if (!activePoi) $("poi-label").textContent = defaultStub;
}

function syncPoi(t, natural) {
  let current = null;
  for (const p of points) {
    if (finite(p.sec) && p.sec >= 0 && !p.jump.hidden && p.sec <= t && (!current || p.sec > current.sec)) current = p;
  }
  if (current === activePoi) return;
  activePoi?.el.removeAttribute("aria-current");
  activePoi = current;
  current?.el.setAttribute("aria-current", "true");
  $("stamp").textContent = current ? current.serial + "  講到這裡" : "";
  $("poi-label").textContent = current ? current.title : defaultStub;
  if (natural && current && !panel) $("stub").classList.add("flash");
}

// Transcript scroll state. Keep the reader's physical anchor when line heights change.
let mode = null, motion = null, idleTimer, contact = null, readingAnchor = null;
let keyboard = false, heldKey = false;
const pointers = new Set();
const suspended = () => panel || document.hidden;
const browsing = () => mode === "USER_BROWSING";

function stopMotion() {
  if (!motion) return;
  const y = transcript.getBoundingClientRect().top;
  motion.cancel();
  motion = null;
  reader.scrollTop += transcript.getBoundingClientRect().top - y;
}

function positionCue(animate) {
  if (mode !== "AUTO_FOLLOW" || suspended() || contact) return;
  stopMotion();
  const el = cues[anchorIndex].el;
  const h = reader.clientHeight;
  const top = el.getBoundingClientRect().top - reader.getBoundingClientRect().top;
  const middle = top + el.offsetHeight / 2;
  if (el.offsetHeight <= h && middle >= h * .4 && middle <= h * .56) return;
  const previous = reader.scrollTop;
  reader.scrollTop += el.offsetHeight > h ? top : middle - h * .48;
  const dy = reader.scrollTop - previous;
  if (animate && dy && Math.abs(dy) < h && !reduced.matches && transcript.animate) {
    motion = transcript.animate([{ transform: "translateY(" + dy + "px)" }, { transform: "none" }],
      { duration: 280, easing: "cubic-bezier(.22,1,.36,1)" });
    motion.onfinish = () => { motion = null; };
  }
}

function syncCue(t, instant = false) {
  if (!mode || suspended()) return;
  let lo = 0, hi = cues.length;
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    if (cues[mid].start_sec <= t) lo = mid + 1;
    else hi = mid;
  }
  const i = lo > 0 && t < cues[lo - 1].end_sec ? lo - 1 : -1;
  const next = Math.max(0, lo - 1);
  if (activeCue === i && next === anchorIndex && !instant) return;
  const old = anchorIndex;
  stopMotion();
  const y = cues[old].el.getBoundingClientRect().top;
  cues[activeCue]?.el.removeAttribute("aria-current");
  for (const j of [old - 1, old + 1]) cues[j]?.el.classList.remove("near");
  activeCue = i;
  anchorIndex = next;
  if (i >= 0) {
    cues[i].el.setAttribute("aria-current", "true");
    for (const j of [i - 1, i + 1]) cues[j]?.el.classList.add("near");
  }
  if (browsing()) return;
  reader.scrollTop += cues[old].el.getBoundingClientRect().top - y;
  if (i >= 0 || instant || next !== old) positionCue(!instant && Math.abs(next - old) <= 1);
}

function follow() {
  clearTimeout(idleTimer);
  if (!mode) return;
  readingAnchor = null;
  mode = "AUTO_FOLLOW";
  reader.dataset.mode = mode;
  reader.classList.remove("browsing");
  $("return").hidden = true;
  syncCue(audio.currentTime, true);
}

function busy() {
  return suspended() || pointers.size || heldKey || scrubbing ||
    window.getSelection()?.isCollapsed === false || (keyboard && $("reading").contains(document.activeElement) && document.activeElement !== reader);
}

function idle(delay = 6000) {
  clearTimeout(idleTimer);
  if (!browsing() || busy()) return;
  idleTimer = setTimeout(() => {
    if (browsing() && !busy()) follow();
  }, delay);
}

function rememberReadingPosition(y) {
  const bounds = reader.getBoundingClientRect();
  const target = y ?? bounds.top + bounds.height * .48;
  const el = cues.find(c => c.el.getBoundingClientRect().bottom >= target)?.el || cues[cues.length - 1].el;
  readingAnchor = { el, offset: el.getBoundingClientRect().top - bounds.top };
}

function restoreReadingPosition() {
  if (!readingAnchor) return;
  const { el, offset } = readingAnchor;
  reader.scrollTop += el.getBoundingClientRect().top - reader.getBoundingClientRect().top - offset;
}

function browse(y) {
  if (!mode || suspended()) return;
  stopMotion();
  if (!browsing()) {
    rememberReadingPosition(y);
    mode = "USER_BROWSING";
    reader.dataset.mode = mode;
    reader.classList.add("browsing");
    $("return").hidden = false;
    restoreReadingPosition();
  }
  idle();
}

function initReading() {
  $("return").onclick = follow;
  reader.addEventListener("wheel", e => { if (e.deltaY && !e.ctrlKey) browse(e.clientY); }, { passive: true });
  reader.onscroll = () => {
    if (browsing() && !suspended()) {
      rememberReadingPosition();
      idle("onscrollend" in reader ? 6000 : 6150);
    }
  };
  reader.addEventListener("scrollend", () => idle());
  reader.onpointerdown = e => {
    if (!mode || !e.isPrimary) return;
    stopMotion();
    contact = e;
    if (e.clientX >= reader.getBoundingClientRect().left + reader.clientWidth) browse(e.clientY);
  };
  const moved = point => {
    if (!contact) return;
    const dy = Math.abs(point.clientY - contact.clientY);
    if (dy > 4 && dy > Math.abs(point.clientX - contact.clientX)) browse(contact.clientY);
  };
  reader.addEventListener("pointermove", moved);
  reader.addEventListener("touchmove", e => moved(e.touches[0]), { passive: true });
  document.addEventListener("pointerdown", e => {
    keyboard = false;
    pointers.add(e.pointerId);
    clearTimeout(idleTimer);
  }, true);
  const release = e => {
    pointers.delete(e.pointerId);
    if (contact?.pointerId === e.pointerId) {
      if (e.type === "pointercancel" && e.pointerType === "touch") browse(contact.clientY);
      contact = null;
      if (!browsing()) positionCue(false);
    }
    idle();
  };
  document.addEventListener("pointerup", release);
  document.addEventListener("pointercancel", release);
  // Native touch scrolling cancels pointer capture before the finger is lifted.
  document.addEventListener("touchstart", () => { pointers.add("touch"); idle(); }, { passive: true });
  const touchEnd = e => { if (!e.touches.length) pointers.delete("touch"); idle(); };
  document.addEventListener("touchend", touchEnd);
  document.addEventListener("touchcancel", touchEnd);
  document.addEventListener("selectionchange", () => idle());
  document.addEventListener("focusin", e => {
    if (keyboard && e.target.closest(".cue")) browse();
    idle();
  });
  document.addEventListener("keydown", e => {
    keyboard = heldKey = true;
    clearTimeout(idleTimer);
    if (e.key === "Escape" && panel) setPanel(null);
    if (reader.contains(e.target) && /^(Arrow|Page|Home|End)/.test(e.key)) browse();
  });
  document.addEventListener("keyup", () => { heldKey = false; idle(); });
  window.addEventListener("blur", () => {
    contact = null;
    heldKey = false;
    pointers.clear();
    cancelDrag();
    idle();
  });
}

function showReading() {
  readingAnchor = null;
  const d = duration() || Infinity;
  const rows = list(episode.transcript).filter(c => clean(c.text) && finite(c.start_sec) && finite(c.end_sec) &&
    c.start_sec >= 0 && c.start_sec < d && c.end_sec > c.start_sec).sort((a,b) => a.start_sec - b.start_sec);
  cues = [];
  let end = 0;
  transcript.replaceChildren();
  for (const row of rows) {
    if (row.start_sec < end) continue;
    end = Math.min(row.end_sec, d);
    const key = row.speaker;
    const known = key === "host_a" || key === "host_b";
    const name = known ? label(catalog.hosts?.[key]?.name, key === "host_a" ? "主持 A" : "主持 B") : "旁白";
    const el = button("", () => seekToPosition(row.start_sec), "cue");
    el.append(node("span", "speaker " + (known ? key : ""), name), node("span", "sentence", row.text));
    const item = node("li");
    item.append(el);
    transcript.append(item);
    cues.push({ start_sec: row.start_sec, end_sec: end, el });
  }
  mode = cues.length ? "AUTO_FOLLOW" : null;
  reader.dataset.mode = mode || "GUIDE";
  activeCue = -1;
  anchorIndex = 0;
  reader.classList.remove("browsing");
  reader.setAttribute("aria-label", mode ? "同步字幕，點句跳播" : "本集導讀");
  transcript.hidden = !mode;
  $("return").hidden = true;
  $("guide").hidden = !!mode;
  $("title").textContent = episode.title;
  $("summary").textContent = label(episode.summary, list(episode.topics).map(clean).filter(Boolean).join(" · "));
  $("quote").textContent = clean(episode.highlight_quote);
  reader.scrollTop = 0;
}

function layout() {
  if (!episode) return;
  const em = parseFloat(getComputedStyle(app).fontSize);
  app.classList.toggle("enlarged", em > 19);
  reader.classList.toggle("large", em > 16 || window.visualViewport?.scale > 1);
  const h = $("stage").clientHeight;
  app.classList.toggle("short", h < 320);
  $("sign").toggleAttribute("inert", !!panel && h < 320);
  app.classList.remove("compact");
  app.classList.toggle("compact", reader.clientHeight < 160);
  transcript.style.setProperty("--edge", Math.ceil(reader.clientHeight * .55) + "px");
  restoreReadingPosition();
  positionCue(false);
}

// Transport, native playback and lock-screen state.
function progress(t) {
  const d = duration();
  slider.disabled = !d;
  slider.max = d || 1;
  slider.value = clamp(t, d);
  $("played").style.width = (d ? 100 * clamp(t,d) / d : 0) + "%";
  $("time-current").textContent = clock(t);
  $("time-duration").textContent = d ? clock(Math.round(d)) : "--:--";
  slider.setAttribute("aria-valuetext", clock(t) + " / " + $("time-duration").textContent);
}

function updatePosition() {
  const d = duration();
  if (!session?.setPositionState || !d) return;
  try {
    session.setPositionState({ duration: d, playbackRate: audio.playbackRate, position: clamp(audio.currentTime, d) });
  } catch { /* Some lock screens only support transport actions. */ }
}

function sync(natural = false) {
  if (!episode || seeking || audio.seeking) return;
  const t = audio.currentTime;
  if (!scrubbing) progress(t);
  syncCue(t);
  syncPoi(t, natural && !audio.paused && !document.hidden);
}

function playback() {
  const playing = !audio.paused && !audio.ended;
  const pending = audio.paused && seeking?.play;
  $("btn-play").setAttribute("aria-pressed", !!(playing || pending));
  $("btn-play").setAttribute("aria-label", pending ? "取消跳轉後播放" : playing ? "暫停" : audio.ended ? "重新播放" : "播放");
  const selected = document.querySelector(".episode .selected");
  if (selected) selected.textContent = playing ? "✓ 正在聽" : "✓ 已選";
  // Some embedded browsers expose only part of Media Session.
  try {
    if (session) session.playbackState = audio.ended ? "none" : playing ? "playing" : "paused";
  } catch { /* Local controls remain authoritative. */ }
  updatePosition();
}

// timeupdate can be several words apart. Only check the current cue boundaries
// between events, never assign a synthetic time or advance a buffering track.
let frame = 0;
function watchCue() {
  cancelAnimationFrame(frame);
  if (!mode || suspended() || audio.paused || audio.ended) return;
  if (!seeking && !audio.seeking) syncCue(audio.currentTime);
  frame = requestAnimationFrame(watchCue);
}

function play() {
  const attempt = ++playAttempt;
  if (seeking) {
    seeking.play = true;
    if (seeking.waiting) return playback();
  }
  $("audio-notice").textContent = "";
  if (audio.error) {
    cancelDownload();
    if (blobUrl) URL.revokeObjectURL(blobUrl);
    blobUrl = "";
    loadSource(episode.audio_url);
  }
  // Use the same inline audio element and invoke play inside the user gesture on Safari.
  audio.play()?.catch(err => {
    if (attempt !== playAttempt || err.name === "AbortError" || audio.error) return;
    if (seeking) seeking.play = false;
    $("audio-notice").textContent = err.name === "NotAllowedError"
      ? "請點播放鍵。若仍受限，請用系統瀏覽器開啟。"
      : "播放中斷，請點播放鍵重試。";
    playback();
  });
}

function pause() {
  ++playAttempt;
  if (seeking) seeking.play = false;
  audio.pause();
  playback();
}

function loadSource(src) {
  ++generation;
  audio.src = src;
  audio.defaultPlaybackRate = rate;
  audio.load();
  audio.playbackRate = rate;
}

function clearSeek() {
  clearTimeout(seeking?.timer);
  seeking = null;
}

function failSeek() {
  cancelDownload();
  clearSeek();
  progress(audio.currentTime);
  sync();
  playback();
  $("audio-notice").textContent = "未能跳轉，請重試。";
}

function finishSeek() {
  if (audio.seeking || (seeking && !seeking.applied)) return;
  const request = seeking;
  if (request && Math.abs(audio.currentTime - request.target) > .5) {
    // A WebView can report a seekable range but silently ignore the assignment.
    if (!blobUrl) return seekWithBlob(request);
    return failSeek();
  }
  clearSeek();
  sync();
  updatePosition();
  if (request?.play && audio.paused && !audio.ended) play();
}

function applySeek() {
  if (!seeking || !audio.readyState || seeking.waiting || seeking.applied) return;
  try {
    seeking.applied = true;
    seeking.target = clamp(seeking.target, duration() || Infinity);
    audio.currentTime = seeking.target;
    if (!audio.seeking) finishSeek();
  } catch {
    if (!blobUrl && seeking) seekWithBlob(seeking);
    else failSeek();
  }
}

function cancelDownload() {
  blobRequest?.controller.abort();
  blobRequest = null;
}

function fetchAudio() {
  if (!blobRequest) {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 12000);
    const promise = fetch(episode.audio_url, { signal: controller.signal }).then(response => {
      if (!response.ok || /text\/html/i.test(response.headers.get("content-type"))) throw Error("audio");
      return response.blob();
    }).finally(() => {
      clearTimeout(timeout);
      if (blobRequest?.controller === controller) blobRequest = null;
    });
    blobRequest = { controller, promise };
  }
  return blobRequest.promise;
}

// A browser that rejects a server's non-range response may fail before metadata.
// Retry once as a local object URL, keeping the same element for Safari.
async function sourceFailed() {
  if (!audio.error || seeking?.waiting) return;
  const id = generation;
  const resume = seeking?.play ?? !audio.paused;
  if (!blobUrl) {
    try {
      const blob = await fetchAudio();
      if (generation !== id || blobUrl || seeking?.waiting) return;
      blobUrl = URL.createObjectURL(blob);
      if (seeking) seeking.applied = false;
      loadSource(blobUrl);
      if (!seeking && resume) play();
      return;
    } catch {
      if (generation !== id || seeking?.waiting) return;
    }
  }
  clearSeek();
  playback();
  $("audio-notice").textContent = "音檔未能載入，點播放鍵重試。";
}

// Never play the old position while the full MP3 is being fetched. Only the
// latest request may install the blob; loadedmetadata applies its target.
async function seekWithBlob(request) {
  request.waiting = true;
  request.applied = false;
  ++playAttempt;
  audio.pause();
  playback();
  $("audio-notice").textContent = "正在載入指定段落…";
  try {
    const blob = await fetchAudio();
    if (seeking !== request) return;
    blobUrl = URL.createObjectURL(blob);
    loadSource(blobUrl);
    request.waiting = false;
    $("audio-notice").textContent = "";
    applySeek();
  } catch {
    if (seeking === request) failSeek();
  }
}

function seekToPosition(seconds, startPlaying = false) {
  if (!finite(seconds)) return;
  const target = clamp(seconds, duration() || Infinity);
  const resume = startPlaying || (seeking?.play ?? !audio.paused);
  clearSeek();
  const request = { target, play: resume, applied: false, waiting: false };
  seeking = request;
  request.timer = setTimeout(() => { if (seeking === request) failSeek(); }, 12000);
  $("audio-notice").textContent = "";
  // Python's basic HTTP server may return a full MP3 for a Range request.
  let inRange = target === 0;
  for (let i = 0; i < audio.seekable.length; i++) {
    if (audio.seekable.start(i) <= target && audio.seekable.end(i) >= target) inRange = true;
  }
  if (!inRange && !blobUrl) return seekWithBlob(request);
  applySeek();
  if (resume && audio.paused && seeking === request && !request.waiting) play();
}

function skip(delta) {
  seekToPosition((seeking?.target ?? audio.currentTime) + delta);
}

function rateChange() {
  rate = rateOptions[(rateOptions.indexOf(rate) + 1) % rateOptions.length];
  audio.playbackRate = audio.defaultPlaybackRate = rate;
  $("btn-speed").textContent = rate + "×";
  $("btn-speed").setAttribute("aria-label", "播放倍速 " + rate + " 倍");
  updatePosition();
}

function cancelDrag() {
  if (!scrubbing) return;
  scrubbing = null;
  progress(audio.currentTime);
}

function initProgress() {
  const preview = e => {
    const rect = $("progress").getBoundingClientRect();
    const target = duration() * clamp((e.clientX - rect.left - 12) / (rect.width - 24), 1);
    progress(target);
    return target;
  };
  slider.onpointerdown = e => {
    if (slider.disabled || !e.isPrimary || e.button !== 0) return;
    e.preventDefault();
    slider.setPointerCapture(e.pointerId);
    scrubbing = e;
    preview(e);
  };
  slider.onpointermove = e => {
    if (scrubbing?.pointerId === e.pointerId) preview(e);
  };
  slider.onpointerup = e => {
    if (scrubbing?.pointerId !== e.pointerId) return;
    scrubbing = null;
    seekToPosition(preview(e));
  };
  slider.onpointercancel = slider.onlostpointercapture = cancelDrag;
  slider.oninput = () => { if (!scrubbing) progress(slider.valueAsNumber); };
  slider.onchange = () => { if (!scrubbing) seekToPosition(slider.valueAsNumber); };
  slider.onkeydown = e => {
    const dir = { ArrowLeft: -1, ArrowDown: -1, ArrowRight: 1, ArrowUp: 1 }[e.key];
    if (dir) { e.preventDefault(); skip(dir); }
  };
}

function lockScreen() {
  if (!session) return;
  const actions = {
    play, pause,
    stop: () => { pause(); seekToPosition(0); },
    seekbackward: e => skip(-(e.seekOffset || 15)),
    seekforward: e => skip(e.seekOffset || 15),
    seekto: e => seekToPosition(e.seekTime),
    nexttrack: () => step(1),
    previoustrack: () => step(-1),
  };
  for (const [name, handler] of Object.entries(actions)) {
    try { session.setActionHandler(name, handler); } catch { /* Unsupported action on this browser. */ }
  }
}

function step(delta) {
  const i = ordered.findIndex(e => e.id === episode.id);
  choose(ordered[(i + delta + ordered.length) % ordered.length]);
}

function choose(ep, autoplay = seeking?.play ?? !audio.paused) {
  setPanel(null);
  if (ep === episode) {
    if (autoplay && audio.paused) play();
    return;
  }
  ++playAttempt;
  cancelAnimationFrame(frame);
  cancelDownload();
  clearSeek();
  clearTimeout(idleTimer);
  stopMotion();
  contact = scrubbing = null;
  audio.pause();
  if (blobUrl) URL.revokeObjectURL(blobUrl);
  blobUrl = "";
  episode = ep;
  $("drawer-body").scrollTop = 0;
  $("audio-notice").textContent = "";
  $("language").textContent = label(ep.language, catalog.site?.language, "語音導覽");
  $("number").textContent = ep.number;
  $("zh").textContent = ep.zh;
  $("pt").textContent = ep.pt;
  $("sign").setAttribute("aria-label", join("選集", ep.number, ep.zh, ep.pt));
  loadSource(ep.audio_url);
  try {
    if (session && window.MediaMetadata) {
      session.metadata = new MediaMetadata({
        title: ep.title,
        artist: join(catalog.hosts?.host_a?.name, catalog.hosts?.host_b?.name, ep.language),
        album: join(catalog.site?.title, ep.zh)
      });
    }
  } catch { /* Missing lock-screen support must not interrupt episode setup. */ }
  showEpisodes();
  showTickets();
  showReading();
  layout();
  mediaReady();
  playback();
  if (autoplay) play();
}

function mediaReady() {
  const d = duration();
  if (d && cues.some(c => c.start_sec >= d || c.end_sec > d)) showReading();
  for (const p of points) p.jump.hidden = !!d && p.sec >= d;
  applySeek();
  sync();
  updatePosition();
}

function refresh() {
  stopMotion();
  if (!document.hidden) {
    sync();
    syncCue(audio.currentTime, true);
    playback();
  }
  watchCue();
  idle();
}

function bind() {
  initChooser();
  initReading();
  initProgress();
  lockScreen();
  bindHandle($("stub"), true);
  bindHandle($("handle"), false);
  $("stub").onanimationend = () => $("stub").classList.remove("flash");
  $("sign").onclick = () => setPanel(panel === "chooser" ? null : "chooser");
  $("close").onclick = () => setPanel(null);
  $("btn-speed").onclick = rateChange;
  $("btn-next-ep").onclick = $("more-next").onclick = () => step(1);
  $("btn-rewind").onclick = () => skip(-15);
  $("btn-forward").onclick = () => skip(15);
  $("btn-play").onclick = () => audio.paused && !seeking?.play ? play() : pause();
  audio.onloadedmetadata = audio.ondurationchange = mediaReady;
  audio.onplay = audio.onpause = audio.onended = playback;
  audio.onplaying = watchCue;
  audio.onseeked = finishSeek;
  audio.ontimeupdate = () => sync(true);
  audio.onerror = sourceFailed;
  document.addEventListener("visibilitychange", refresh);
  window.addEventListener("pageshow", refresh);
  window.addEventListener("resize", layout);
  window.visualViewport?.addEventListener("resize", layout);
  if (window.ResizeObserver) new ResizeObserver(layout).observe($("stage"));
}

async function init() {
  // Reuse the inline tile ornament without requesting a domain-root favicon.
  const mark = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="-12 -12 24 24" color="#1E4E79">' +
    $("petal").outerHTML + $("flower").outerHTML + '</svg>';
  $("site-icon").href = URL.createObjectURL(new Blob([mark], { type: "image/svg+xml" }));
  try {
    const response = await fetch("./data/episodes.json", { cache: "no-cache" });
    if (!response.ok) throw Error("catalog");
    catalog = await response.json();
    catalog.episodes = list(catalog.episodes).filter(ep => clean(ep.id) && clean(ep.audio_url)).map((ep, i) => {
      const number = label(ep.number, "第 " + (i + 1) + " 集");
      const zh = label(ep.street_sign_zh, ep.attraction_name, ep.location?.name, ep.route_tag, ep.title, number);
      return { ...ep, number, zh, pt: clean(ep.street_sign_pt), title: label(ep.title, zh),
        order: finite(ep.order) ? ep.order : i + 1 };
    }).sort((a,b) => a.order - b.order);
    if (!catalog.episodes.length) throw Error("empty");
  } catch {
    $("status-panel").textContent = "未能載入導覽，請檢查網絡後重新整理。";
    return;
  }
  bind();
  $("status-panel").hidden = true;
  app.hidden = false;
  choose(catalog.episodes[0], false);
  // Optional events must never delay audio or replace an open ticket.
  try {
    const result = await fetch("./data/events.json", { cache: "no-cache" });
    if (result.ok) events = list((await result.json()).events);
  } catch { return; }
  if (events.length) {
    showEvents();
    layout();
  }
}

init();
