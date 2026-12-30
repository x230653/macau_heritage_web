import { mission, printFor, offers, shortQuotes } from "./places.js";

const $ = id => document.getElementById(id);
const audio = $("audio-player");
const slider = $("progress-slider");
const app = $("app-main");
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
  return a;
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
  if (panel === "chooser") $("sheet-name").textContent = "選集 · 共 " + ordered.length + " 集";
  $("nearest").setAttribute("aria-pressed", nearest);
  $("route").setAttribute("aria-pressed", !nearest);
  $("play-nearest").hidden = !nearest || !finite(distance(ordered[0]));
  $("walk").textContent = walk(episode);
  $("walk-time").hidden = !$("walk").textContent;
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
      sheetScroll.scrollTop = 0;
    }));
  }
  $("simulator").hidden = !$("presets").childElementCount;
  $("source").textContent = label(catalog.site?.subtitle, "AI 雙人語音導覽");
  link($("source"), label(catalog.site?.source_name, "景點資料來源"), https(catalog.site?.source_url));
}

function mapAction(foot, card, short = false) {
  const maps = raw => {
    const url = https(raw);
    if (url && ((["www.google.com", "google.com"].includes(url.hostname) && /^\/maps(?:\/|$)/.test(url.pathname)) ||
      ["maps.google.com", "maps.app.goo.gl"].includes(url.hostname))) return url;
  };
  const title = clean(card.title);
  const same = title && title === clean(episode.location?.name);
  const direct = maps(card.cta_url) || (same && maps(episode.location.maps_url));
  if (!direct && !title) return;
  const url = direct || new URL("https://www.google.com/maps/search/?api=1&query=" + encodeURIComponent("澳門 " + title));
  const action = direct ? "Google 地圖導航 ↗" : "在 Google 地圖搜尋 ↗";
  const a = link(foot, short ? "地圖 ↗" : action, url, short ? "mini-map" : "map");
  a.setAttribute("aria-label", join(title, action));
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
}

const sheetScroll = $("sheet").querySelector(".scroll");
const stamps = new Set();
const claimed = new Set();
let points = [], activePoi = null, opener = null;

function setPanel(name, trigger, title, content) {
  const open = !!name;
  if (opener) opener.setAttribute("aria-expanded", "false");
  panel = name;
  $("overlay").toggleAttribute("inert", !open);
  $("overlay").classList.toggle("open", open);
  $("cover").toggleAttribute("inert", open);
  $("banner").toggleAttribute("inert", open);
  if (!open) {
    opener?.focus({preventScroll: true});
    opener = null;
    return;
  }
  opener = trigger;
  opener.setAttribute("aria-expanded", "true");
  $("sheet-name").textContent = title;
  $("chooser").hidden = name !== "chooser";
  $("sheet-body").replaceChildren(...(content ? [content] : []));
  if (name === "chooser") showEpisodes();
  sheetScroll.scrollTop = 0;
  $("handle").focus({preventScroll: true});
}

// Keep swipe and tap mutually exclusive. Scrolling elsewhere never changes episodes.
function gesture(el, horizontal, tap, swipe) {
  let start, suppress = false;
  el.onclick = e => { if (!suppress || !e.detail) tap(); };
  el.onpointerdown = e => {
    if (!e.isPrimary || e.button !== 0) return;
    suppress = false;
    start = e;
    el.setPointerCapture(e.pointerId);
  };
  el.onpointercancel = () => { start = null; };
  el.onpointerup = e => {
    if (start?.pointerId !== e.pointerId) return;
    const dx = e.clientX - start.clientX, dy = e.clientY - start.clientY;
    start = null;
    suppress = Math.max(Math.abs(dx), Math.abs(dy)) > 8;
    if (horizontal && Math.abs(dx) >= 40 && Math.abs(dx) > Math.abs(dy)*1.5) swipe(dx < 0 ? 1 : -1);
    if (!horizontal && dy >= 32 && dy > Math.abs(dx)*1.5) swipe();
  };
}

function openText() {
  const body = node("article", "text");
  const rows = list(episode.transcript).filter(c => clean(c.text) && finite(c.start_sec) &&
    c.start_sec >= 0 && c.start_sec < (duration() || Infinity)).sort((a,b) => a.start_sec - b.start_sec);
  body.append(node("h3", "", episode.title));
  if (!rows.length) body.append(node("p", "", label(episode.summary, episode.highlight_quote, "本集暫無文稿。")));
  for (const row of rows) {
    const cue = button("", () => {
      setPanel(null);
      seekToPosition(row.start_sec, true);
    }, "cue");
    const name = label(row.speaker_name, catalog.hosts?.[row.speaker]?.name, "旁白");
    cue.append(node("span", "small", join(clock(row.start_sec), name)), node("span", "", row.text));
    body.append(cue);
  }
  setPanel("text", $("manuscript"), rows.length ? "本集文稿 · 點段落跳聽" : "本集導讀", body);
}

function stampKey(card) {
  return "macau.walk.v1:" + episode.id + ":" + label(card.id, card.title);
}

function hasStamp(key) {
  try { return stamps.has(key) || localStorage.getItem(key) === "1"; }
  catch { return stamps.has(key); }
}

function mark(point) {
  point.seal.hidden = false;
  point.details.setAttribute("aria-label", point.title + "，已集章，查看票券詳情");
}

function openTicket(point, trigger) {
  const { card, title, key, index } = point;
  const ticket = node("article", "ticket");
  const art = printFor(card.id);
  if (art) ticket.append(art);
  const body = node("div", "ticket-body");
  body.append(node("div", "serial", join(episode.number, "Nº " + pad(index+1), card.badge)),
    node("h3", "", title), node("p", "", card.subtitle), node("p", "small", card.meta));
  const task = node("section", "task");
  task.append(node("strong", "", "現場探索任務"), node("p", "", mission(card.id)));
  const result = node("p", "small");
  result.setAttribute("role", "status");
  const check = button("現場打卡蓋章", () => {
    stamps.add(key);
    try { localStorage.setItem(key, "1"); }
    catch { result.textContent = "此瀏覽器無法儲存，印章只保留至本頁關閉或重整。"; }
    mark(point);
    complete();
  }, "stamp-button");
  function complete() {
    check.textContent = "✓ 已集章";
    check.disabled = true;
  }
  if (hasStamp(key)) complete();
  task.append(check, result);
  body.append(task);
  const foot = node("div", "ticket-foot");
  mapAction(foot, card);
  if (validTime(point)) foot.append(button("從 " + clock(point.sec) + " 播放", () => {
    setPanel(null);
    seekToPosition(point.sec, true);
  }));
  ticket.append(body, foot);
  setPanel("ticket", trigger, "文化通行證", ticket);
}

function promotions(cards) {
  const partner = c => c.type === "offer" || c.type === "ad";
  const local = cards.filter(partner);
  const global = list(catalog.ads).filter(c => partner(c) && !local.some(l => l.id && l.id === c.id));
  const matched = global.filter(c => list(c.zones).includes(label(episode.ad_zone, "central")));
  const pool = local.concat(matched.length ? matched : global.map(c => ({ ...c, sponsor_label: "精選合作" })));
  pool.sort((a,b) => Number(a.type === "ad") - Number(b.type === "ad"));
  const banner = $("banner");
  banner.hidden = !pool.length;
  if (!pool.length) return;
  const first = pool[0];
  const offer = first.type === "offer";
  const [summary, image] = offers[first.id] || [label(first.title, first.badge, "商圈資訊"), "tile"];
  $("thumb").src = "./assets/images/" + image + ".svg";
  $("sponsor").textContent = offer ? "贊助優惠 · 示範" : "廣告";
  $("deal").textContent = summary;
  $("claim").textContent = offer ? "領券" : "查看";
  banner.onclick = () => openPromotion(pool, 0);
}

function openPromotion(pool, i) {
  const c = pool[i];
  const offer = c.type === "offer";
  const body = node("div");
  const el = node("article", offer ? "ticket offer" : "advert");
  const info = node("div", "ticket-body");
  info.append(node("div", "small", join(c.sponsor_label, c.badge)), node("h3", "", c.title), node("p", "", c.subtitle));
  const foot = node("div", "ticket-foot");
  if (offer) {
    info.append(node("p", "small", "僅供體驗領券流程，不能兌換。"));
    const code = clean(c.promo_code);
    const key = label(c.id, c.title);
    const status = node("strong");
    status.setAttribute("role","status");
    const redeem = button("模擬領券", () => {
      claimed.add(key);
      reveal();
    }, "redeem");
    function reveal() {
      redeem.hidden = true;
      status.textContent = "已模擬領取";
      if (!code) return;
      const copy = button("複製優惠碼", async () => {
        try { await navigator.clipboard.writeText(code); copy.textContent = "已複製 ✓"; }
        catch { copy.textContent = "請長按優惠碼複製"; }
      });
      const voucher = node("div", "voucher");
      voucher.append(node("code", "", code), copy);
      foot.append(voucher);
    }
    foot.append(redeem, status);
    if (claimed.has(key)) reveal();
  }
  link(foot, label(c.cta_label, "查看詳情") + " ↗", https(c.cta_url));
  el.append(info, foot);
  body.append(el);
  if (pool.length > 1) body.append(button("換一則 →", () => openPromotion(pool, (i+1) % pool.length)));
  setPanel("promotion", $("banner"), offer ? "贊助優惠 · 示範券" : "廣告", body);
}

function validTime(p) {
  return finite(p.sec) && p.sec >= 0 && p.sec < (duration() || Infinity);
}

function station(card, index) {
  const title = label(card.title, "景點 " + (index + 1));
  const el = node("li");
  const jump = button("", () => seekToPosition(card.trigger_sec, true), "jump");
  const seal = node("span", "seal", "印");
  seal.hidden = true;
  const state = node("span", "state");
  jump.append(node("span", "serial", pad(index+1)), node("span", "place", title), seal, state);
  const details = button("", () => openTicket(point, details), "details");
  details.setAttribute("aria-label", title + "，查看票券詳情");
  details.setAttribute("aria-controls", "sheet");
  details.setAttribute("aria-expanded", "false");
  details.innerHTML = '<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><use href="#ticket-icon"/></svg>';
  const point = { el, title, card, index, jump, details, state, seal, key: stampKey(card), sec: card.trigger_sec };
  if (hasStamp(point.key)) mark(point);
  el.append(jump, details);
  mapAction(el, card, true);
  return point;
}

function showRoute() {
  const cards = list(episode.cards);
  points = cards.filter(c => c.type === "poi" || !clean(c.type)).map(station);
  $("stops").replaceChildren(...points.map(p => p.el));
  const [lead, ...rest] = episode.title.split("：");
  $("title").replaceChildren(lead);
  if (rest.length) $("title").append(node("span", "", "：" + rest.join("：")));
  $("quote").textContent = label(episode.highlight_quote, episode.summary, list(episode.topics).map(clean).join(" · "));
  $("short-quote").textContent = shortQuotes[episode.id] || "";
  $("cover").classList.toggle("has-short", !!$("short-quote").textContent);
  $("cover").scrollTop = 0;
  $("cover").classList.toggle("four", points.length > 3);
  promotions(cards);
  showEvents();
  activePoi = null;
  $("prints").replaceChildren();
  $("art").hidden = !points.length;
  syncPoi(0);
}

function syncPoi(t) {
  // WebKit and Chromium may round a seek a microsecond below the chapter boundary.
  let current = null;
  for (const p of points) {
    if (validTime(p) && Math.round(p.sec*1000) <= Math.round(t*1000) &&
        (!current || p.sec > current.sec)) current = p;
  }
  const point = current || points[0];
  if (!point) return;
  if (point !== activePoi) {
    activePoi?.el.removeAttribute("aria-current");
    if (activePoi) activePoi.state.textContent = "";
    activePoi = point;
    point.el.setAttribute("aria-current", "step");
    const art = $("art");
    const print = printFor(point.card.id);
    const stack = $("prints");
    for (const layer of stack.children) layer.classList.add("outgoing");
    if (print) {
      stack.append(print);
      while (stack.childElementCount > 2) stack.firstChild.remove();
    } else stack.replaceChildren(node("span", "placeholder", point.title));
    art.setAttribute("aria-label", point.title + "，票券詳情與探索任務");
    art.onclick = () => openTicket(point, art);
  }
  const status = current ? "講到這裡" : "首站預告";
  if (point.state.textContent !== status) point.state.textContent = status;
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

function sync() {
  if (!episode || seeking || audio.seeking) return;
  const t = audio.currentTime;
  if (!scrubbing) progress(t);
  syncPoi(t);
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
  // On the first touch Safari may still be withholding metadata. Keep the
  // user gesture for play() and let loadedmetadata apply the pending target.
  if (!audio.readyState && !audio.error) {
    if (resume) play();
    else audio.load();
    return;
  }
  if (!inRange && !blobUrl) {
    // Start the inline element in the tap handler. The fallback immediately
    // pauses it before fetching, so the old chapter isn't heard.
    if (resume && audio.paused && !audio.error) play();
    return seekWithBlob(request);
  }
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
  cancelDownload();
  clearSeek();
  scrubbing = null;
  audio.pause();
  if (blobUrl) URL.revokeObjectURL(blobUrl);
  blobUrl = "";
  episode = ep;
  $("sheet-body").replaceChildren();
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
  showRoute();
  mediaReady();
  playback();
  if (autoplay) play();
}

function mediaReady() {
  for (const p of points) p.jump.disabled = !validTime(p);
  applySeek();
  sync();
  updatePosition();
}

function refresh() {
  if (!document.hidden) {
    sync();
    playback();
  }
}

function bind() {
  initChooser();
  initProgress();
  lockScreen();
  const close = () => setPanel(null);
  gesture($("sign"), true, () => setPanel("chooser", $("sign"), "選集"), step);
  gesture($("handle"), false, close, close);
  $("overlay").onclick = e => { if (e.target === $("overlay")) close(); };
  document.addEventListener("keydown", e => { if (panel && e.key === "Escape") close(); });
  $("manuscript").onclick = openText;
  $("btn-speed").onclick = rateChange;
  $("btn-next-ep").onclick = () => step(1);
  $("btn-rewind").onclick = () => skip(-15);
  $("btn-forward").onclick = () => skip(15);
  $("btn-play").onclick = () => audio.paused && !seeking?.play ? play() : pause();
  audio.onloadedmetadata = audio.ondurationchange = mediaReady;
  audio.onplay = audio.onpause = audio.onended = playback;
  audio.onseeked = finishSeek;
  audio.ontimeupdate = sync;
  audio.onerror = sourceFailed;
  document.addEventListener("visibilitychange", refresh);
  window.addEventListener("pageshow", refresh);
}

async function init() {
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
  if (events.length) showEvents();
}

init();
