/**
 * 澳門世遺 AI 語音導覽 Podcast — Pure Static Vanilla ES6 Player (v2)
 * Features:
 * - Smart GPS Proximity Sorting (Haversine distance + walking estimate + Macao location simulator)
 * - 6 Geotagged Attraction Podcasts (Trivia, Gossip, Insider Tips, Live Events)
 * - Prime Commercial Ad / Partner Offer Slot (geo/zone-matched + manual rotate + promo copy)
 * - Auto-Updated Macao Live Events (./data/events.json)
 * - MediaSession lock-screen controls + local HTTP server Blob seek fallback
 */

const EPISODES_URL = "./data/episodes.json";
const EVENTS_URL = "./data/events.json";
const SPEED_OPTIONS = [1.0, 1.25, 1.5];
const SKIP_SECONDS = 15;

const state = {
  catalog: null,
  rawEpisodes: [],
  orderedEpisodes: [],
  eventsData: null,
  activeEpisodeId: null,
  sortMode: "route", // "route" | "nearest"
  userLocation: null, // { lat, lng, label, isSimulated }
  distanceByEpId: new Map(),
  speedIndex: 0,
  adRotationOffset: 0,
  isSeeking: false,
  blobUrlCache: new Map(),
};

const els = {
  siteTitle: document.getElementById("site-title"),
  siteSubtitle: document.getElementById("site-subtitle"),
  siteLangBadge: document.getElementById("site-lang-badge"),
  sourceLink: document.getElementById("source-link"),
  statusPanel: document.getElementById("status-panel"),
  appMain: document.getElementById("app-main"),

  btnSortNearest: document.getElementById("btn-sort-nearest"),
  btnSortRoute: document.getElementById("btn-sort-route"),
  btnLocateMe: document.getElementById("btn-locate-me"),
  geoStatusRow: document.getElementById("geo-status-row"),
  geoStatusText: document.getElementById("geo-status-text"),
  btnPlayNearest: document.getElementById("btn-play-nearest"),
  simChips: document.getElementById("sim-chips"),

  episodeStripHeading: document.getElementById("episode-strip-heading"),
  episodeCountLabel: document.getElementById("episode-count-label"),
  episodeSelector: document.getElementById("episode-selector"),

  currentRouteTag: document.getElementById("current-route-tag"),
  currentEpNumber: document.getElementById("current-ep-number"),
  currentDistanceBadge: document.getElementById("current-distance-badge"),
  currentEpLang: document.getElementById("current-ep-lang"),
  currentTitle: document.getElementById("current-title"),
  currentSummary: document.getElementById("current-summary"),
  currentTopics: document.getElementById("current-topics"),

  audio: document.getElementById("audio-player"),
  slider: document.getElementById("progress-slider"),
  timeCurrent: document.getElementById("time-current"),
  timeDuration: document.getElementById("time-duration"),
  audioNotice: document.getElementById("audio-notice"),

  btnPlay: document.getElementById("btn-play"),
  iconPlay: document.getElementById("icon-play"),
  iconPause: document.getElementById("icon-pause"),
  btnRewind: document.getElementById("btn-rewind"),
  btnForward: document.getElementById("btn-forward"),
  btnSpeed: document.getElementById("btn-speed"),
  btnNextEp: document.getElementById("btn-next-ep"),

  adSlotContainer: document.getElementById("ad-slot-container"),
  btnRotateAd: document.getElementById("btn-rotate-ad"),

  eventsUpdatedLabel: document.getElementById("events-updated-label"),
  eventsList: document.getElementById("events-list"),
  cardsList: document.getElementById("cards-list"),
};

function formatTime(seconds) {
  if (!Number.isFinite(seconds) || seconds < 0) return "00:00";
  const total = Math.floor(seconds);
  const mins = Math.floor(total / 60);
  const secs = total % 60;
  return `${String(mins).padStart(2, "0")}:${String(secs).padStart(2, "0")}`;
}

/** Haversine distance in meters between two WGS84 coordinates */
function haversineMeters(lat1, lng1, lat2, lng2) {
  const R = 6371000;
  const toRad = (deg) => (deg * Math.PI) / 180;
  const dLat = toRad(lat2 - lat1);
  const dLng = toRad(lng2 - lng1);
  const a =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) * Math.sin(dLng / 2) ** 2;
  return 2 * R * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
}

function formatDistance(meters) {
  if (!Number.isFinite(meters)) return "";
  if (meters < 1000) {
    return `${Math.max(10, Math.round(meters / 10) * 10)} m`;
  }
  return `${(meters / 1000).toFixed(1)} km`;
}

function estimateWalkMinutes(meters) {
  if (!Number.isFinite(meters)) return 0;
  return Math.max(1, Math.round(meters / 75)); // ~4.5 km/h sightseeing stroll pace
}

function getActiveEpisode() {
  return state.orderedEpisodes.find((ep) => ep.id === state.activeEpisodeId) || state.orderedEpisodes[0] || null;
}

function showStatusError(title, description, hintCommand = "") {
  els.statusPanel.hidden = false;
  els.statusPanel.classList.add("is-error");
  els.appMain.hidden = true;
  els.statusPanel.innerHTML = "";

  const h = document.createElement("p");
  h.className = "error-title";
  h.textContent = title;
  els.statusPanel.appendChild(h);

  const p = document.createElement("p");
  p.className = "error-desc";
  p.textContent = description;
  els.statusPanel.appendChild(p);

  if (hintCommand) {
    const code = document.createElement("code");
    code.className = "error-code";
    code.textContent = hintCommand;
    els.statusPanel.appendChild(code);
  }
}

function setAudioNotice(message) {
  els.audioNotice.hidden = !message;
  els.audioNotice.textContent = message || "";
}

function updatePlayButtonUI(isPlaying) {
  els.iconPlay.hidden = isPlaying;
  els.iconPause.hidden = !isPlaying;
  els.btnPlay.setAttribute("aria-label", isPlaying ? "暫停" : "播放");
  els.btnPlay.setAttribute("aria-pressed", String(isPlaying));
}

function updateSliderVisual(currentTime, duration) {
  const safeDur = Number.isFinite(duration) && duration > 0 ? duration : 0;
  const clamped = safeDur > 0 ? Math.min(Math.max(currentTime, 0), safeDur) : 0;
  const pct = safeDur > 0 ? (clamped / safeDur) * 100 : 0;

  els.slider.max = String(safeDur || 100);
  els.slider.value = String(clamped);
  els.slider.style.setProperty("--progress", `${pct.toFixed(2)}%`);
  els.timeCurrent.textContent = formatTime(clamped);
  els.timeDuration.textContent = formatTime(safeDur);
}

/* ==========================================================================
   Smart Proximity Sorting & Location Simulator
   ========================================================================== */

function recalculateDistancesAndSort({ autoSelectNearest = false } = {}) {
  state.distanceByEpId.clear();

  if (state.userLocation) {
    const { lat, lng } = state.userLocation;
    state.rawEpisodes.forEach((ep) => {
      if (ep.location && Number.isFinite(ep.location.lat) && Number.isFinite(ep.location.lng)) {
        const d = haversineMeters(lat, lng, ep.location.lat, ep.location.lng);
        state.distanceByEpId.set(ep.id, d);
      }
    });
  }

  if (state.sortMode === "nearest" && state.userLocation) {
    state.orderedEpisodes = [...state.rawEpisodes].sort((a, b) => {
      const da = state.distanceByEpId.get(a.id) ?? Infinity;
      const db = state.distanceByEpId.get(b.id) ?? Infinity;
      return da - db;
    });
  } else {
    state.orderedEpisodes = [...state.rawEpisodes].sort(
      (a, b) => (a.order ?? 99) - (b.order ?? 99)
    );
  }

  updateSortUI();
  renderEpisodeSelector();

  if (autoSelectNearest && state.orderedEpisodes.length > 0) {
    const nearest = state.orderedEpisodes[0];
    if (nearest.id !== state.activeEpisodeId) {
      selectEpisodeById(nearest.id, { autoplay: !els.audio.paused });
      return;
    }
  }
  updateCurrentDistanceBadge();
}

function updateSortUI() {
  const isNearest = state.sortMode === "nearest" && Boolean(state.userLocation);
  els.btnSortNearest.classList.toggle("is-active", isNearest);
  els.btnSortRoute.classList.toggle("is-active", !isNearest);
  els.episodeStripHeading.textContent = isNearest
    ? "依距離由近到遠排序"
    : "澳門世遺經典漫步順序";

  if (isNearest && state.orderedEpisodes.length > 0) {
    const nearest = state.orderedEpisodes[0];
    const distM = state.distanceByEpId.get(nearest.id);
    const farAway = Number.isFinite(distM) && distM > 20000;
    const prefix = state.userLocation.isSimulated
      ? `模擬位置「${state.userLocation.label}」`
      : "即時 GPS 定位";

    els.geoStatusRow.classList.add("is-active");
    if (farAway) {
      els.geoStatusText.textContent = `${prefix}：目前距澳門約 ${formatDistance(distM)}，已由近到遠排序（也可用下方模擬定位體驗）。`;
    } else {
      const mins = estimateWalkMinutes(distM);
      els.geoStatusText.textContent = `${prefix} · 最近景點：${nearest.attraction_name}（${formatDistance(distM)} · 步行約 ${mins} 分鐘）`;
    }
    els.btnPlayNearest.hidden = nearest.id === state.activeEpisodeId;
  } else {
    els.geoStatusRow.classList.remove("is-active");
    els.btnPlayNearest.hidden = true;
    if (!state.userLocation) {
      els.geoStatusText.textContent = "點擊「智能最近」或下方模擬定位，自動把最近的景點排到第一集！";
    } else {
      els.geoStatusText.textContent = "目前為經典南→北漫步順序，隨時可切回「智能最近」排序。";
    }
  }

  // Highlight active simulator chip if simulated
  const simId = state.userLocation?.isSimulated ? state.userLocation.id : null;
  els.simChips.querySelectorAll(".sim-chip").forEach((chip) => {
    chip.classList.toggle("is-selected", chip.dataset.simId === simId);
  });
}

function updateCurrentDistanceBadge() {
  const ep = getActiveEpisode();
  if (!ep) return;
  const distM = state.distanceByEpId.get(ep.id);
  if (state.userLocation && Number.isFinite(distM)) {
    els.currentDistanceBadge.hidden = false;
    const label = distM <= 15000
      ? `距你 ${formatDistance(distM)} · 步行約 ${estimateWalkMinutes(distM)} 分`
      : `距你 ${formatDistance(distM)}`;
    els.currentDistanceBadge.textContent = label;
  } else {
    els.currentDistanceBadge.hidden = true;
  }
}

function requestRealGeolocation({ autoSelectNearest = true } = {}) {
  if (!("geolocation" in navigator)) {
    els.geoStatusText.textContent = "此瀏覽器不支援 GPS 定位，請直接使用下方「模擬定位」體驗智能排序！";
    return;
  }

  els.geoStatusText.textContent = "正在取得 GPS 定位並計算最近景點…";
  navigator.geolocation.getCurrentPosition(
    (pos) => {
      state.userLocation = {
        id: "gps-live",
        label: "目前位置",
        lat: pos.coords.latitude,
        lng: pos.coords.longitude,
        isSimulated: false,
      };
      state.sortMode = "nearest";
      recalculateDistancesAndSort({ autoSelectNearest });
    },
    () => {
      els.geoStatusRow.classList.remove("is-active");
      els.geoStatusText.textContent = "無法取得系統定位權限，已為您保留下方「模擬定位」可一鍵測試智能排序！";
    },
    { enableHighAccuracy: true, timeout: 8000, maximumAge: 60000 }
  );
}

function renderSimulatorChips() {
  els.simChips.innerHTML = "";
  const presets = state.catalog?.sim_locations || [];
  presets.forEach((loc) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "sim-chip";
    btn.dataset.simId = loc.id;
    btn.textContent = loc.label;
    btn.addEventListener("click", () => {
      state.userLocation = {
        id: loc.id,
        label: loc.label,
        lat: loc.lat,
        lng: loc.lng,
        isSimulated: true,
      };
      state.sortMode = "nearest";
      recalculateDistancesAndSort({ autoSelectNearest: true });
      els.episodeSelector.scrollTo({ left: 0, behavior: "smooth" });
    });
    els.simChips.appendChild(btn);
  });
}

/* ==========================================================================
   Rendering: Episodes, Prime Ad/Offer Slot, Live Events, POI Cards
   ========================================================================== */

function renderEpisodeSelector() {
  els.episodeSelector.innerHTML = "";
  els.episodeCountLabel.textContent = `共 ${state.orderedEpisodes.length} 集`;
  const isNearestMode = state.sortMode === "nearest" && Boolean(state.userLocation);

  state.orderedEpisodes.forEach((ep, idx) => {
    const isActive = ep.id === state.activeEpisodeId;
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = `ep-tab${isActive ? " is-active" : ""}`;
    btn.setAttribute("role", "tab");
    btn.setAttribute("aria-selected", String(isActive));
    btn.dataset.epId = ep.id;

    const top = document.createElement("div");
    top.className = "ep-tab-top";

    const tag = document.createElement("span");
    const distM = state.distanceByEpId.get(ep.id);
    if (isNearestMode && Number.isFinite(distM)) {
      tag.className = `ep-tab-tag${idx === 0 ? " ep-tab-tag--nearest" : ""}`;
      tag.textContent = idx === 0 ? `最近 · ${formatDistance(distM)}` : formatDistance(distM);
    } else {
      tag.className = "ep-tab-tag";
      tag.textContent = ep.route_tag || ep.number;
    }

    const dur = document.createElement("span");
    dur.className = "ep-tab-dur";
    dur.textContent = formatTime(ep.duration_sec);

    top.appendChild(tag);
    top.appendChild(dur);

    const name = document.createElement("span");
    name.className = "ep-tab-name";
    name.textContent = ep.attraction_name || ep.title;

    const sub = document.createElement("span");
    sub.className = "ep-tab-sub";
    sub.textContent = (ep.topics || []).slice(0, 2).map((t) => `#${t}`).join(" ");

    btn.appendChild(top);
    btn.appendChild(name);
    btn.appendChild(sub);

    btn.addEventListener("click", () => {
      if (ep.id !== state.activeEpisodeId) {
        selectEpisodeById(ep.id, { autoplay: !els.audio.paused });
      }
    });

    els.episodeSelector.appendChild(btn);
  });
}

function renderAdSlot(ep) {
  els.adSlotContainer.innerHTML = "";
  const allAds = state.catalog?.ads || [];
  if (allAds.length === 0) return;

  const zone = ep?.ad_zone || "central";
  const zoneMatched = allAds.filter((a) => Array.isArray(a.zones) && a.zones.includes(zone));
  const pool = zoneMatched.length > 0 ? zoneMatched : allAds;
  const ad = pool[state.adRotationOffset % pool.length];
  const isPartner = ad.type === "ad";

  const card = document.createElement("div");
  card.className = `ad-card${isPartner ? " ad-card--partner" : ""}`;
  card.dataset.adId = ad.id;

  const top = document.createElement("div");
  top.className = "ad-top-row";

  const sponsor = document.createElement("span");
  sponsor.className = "ad-sponsor-tag";
  sponsor.textContent = ad.sponsor_label || "贊助推廣";

  const badge = document.createElement("span");
  badge.className = "ad-badge";
  badge.textContent = ad.badge || "精選推廣";

  top.appendChild(sponsor);
  top.appendChild(badge);

  const title = document.createElement("h4");
  title.className = "ad-title";
  title.textContent = ad.title;

  const sub = document.createElement("p");
  sub.className = "ad-subtitle";
  sub.textContent = ad.subtitle;

  const bottom = document.createElement("div");
  bottom.className = "ad-bottom-row";

  if (ad.promo_code) {
    const copyBtn = document.createElement("button");
    copyBtn.type = "button";
    copyBtn.className = "promo-copy-btn";
    copyBtn.textContent = `優惠碼：${ad.promo_code}`;
    copyBtn.addEventListener("click", () => {
      navigator.clipboard?.writeText(ad.promo_code).catch(() => {});
      copyBtn.textContent = `已複製：${ad.promo_code} ✓`;
      setTimeout(() => {
        copyBtn.textContent = `優惠碼：${ad.promo_code}`;
      }, 1800);
    });
    bottom.appendChild(copyBtn);
  }

  const cta = document.createElement("a");
  cta.className = "ad-cta";
  cta.href = ad.cta_url || "#";
  cta.target = "_blank";
  cta.rel = "noopener noreferrer";
  cta.textContent = `${ad.cta_label || "查看詳情"} →`;
  bottom.appendChild(cta);

  card.appendChild(top);
  card.appendChild(title);
  card.appendChild(sub);
  card.appendChild(bottom);
  els.adSlotContainer.appendChild(card);
}

function renderLiveEvents(ep) {
  els.eventsList.innerHTML = "";
  const events = state.eventsData?.events || [];

  if (state.eventsData?.updated_at) {
    const shortDate = String(state.eventsData.updated_at).slice(0, 10);
    els.eventsUpdatedLabel.textContent = `更新於 ${shortDate}`;
  }

  if (events.length === 0) {
    const p = document.createElement("p");
    p.className = "section-tip";
    p.textContent = "目前暫無本區特別活動公告，請參考澳門旅遊局盛事月曆。";
    els.eventsList.appendChild(p);
    return;
  }

  // Prioritize events related to the currently selected attraction
  const related = ep ? events.filter((e) => (e.related_episodes || []).includes(ep.id)) : [];
  const toShow = related.length > 0 ? related : events.slice(0, 2);

  toShow.forEach((evt) => {
    const card = document.createElement("article");
    card.className = "event-card";

    const top = document.createElement("div");
    top.className = "event-top";

    const tag = document.createElement("span");
    tag.className = "event-tag";
    tag.textContent = evt.tag || "近期活動";

    const dateEl = document.createElement("span");
    dateEl.className = "event-date";
    dateEl.textContent = evt.date_text || "";

    top.appendChild(tag);
    top.appendChild(dateEl);

    const title = document.createElement("h4");
    title.className = "event-title";
    title.textContent = evt.title;

    const summary = document.createElement("p");
    summary.className = "event-summary";
    summary.textContent = evt.summary;

    const foot = document.createElement("div");
    foot.className = "event-foot";

    const venue = document.createElement("span");
    venue.textContent = `地點：${evt.venue || "澳門歷史城區"}`;

    const link = document.createElement("a");
    link.className = "event-link";
    link.href = evt.url || "#";
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.textContent = "活動詳情 →";

    foot.appendChild(venue);
    foot.appendChild(link);

    card.appendChild(top);
    card.appendChild(title);
    card.appendChild(summary);
    card.appendChild(foot);
    els.eventsList.appendChild(card);
  });
}

function renderCards(ep) {
  els.cardsList.innerHTML = "";
  const cards = Array.isArray(ep.cards) ? ep.cards : [];

  cards.forEach((card) => {
    const article = document.createElement("article");
    article.className = "poi-card";
    article.dataset.cardId = card.id;
    article.dataset.triggerSec = String(card.trigger_sec ?? 0);

    const top = document.createElement("div");
    top.className = "poi-top";

    const badge = document.createElement("span");
    badge.className = "poi-badge";
    badge.textContent = card.badge || "打卡彩蛋";

    const live = document.createElement("span");
    live.className = "poi-live-badge";
    live.innerHTML = `<i class="poi-live-dot" aria-hidden="true"></i>正在介紹`;

    const jumpBtn = document.createElement("button");
    jumpBtn.type = "button";
    jumpBtn.className = "poi-jump-btn";
    jumpBtn.textContent = `▶ ${formatTime(card.trigger_sec ?? 0)}`;
    jumpBtn.title = "跳轉至此介紹段落";
    jumpBtn.addEventListener("click", () => {
      seekToPosition(Number(card.trigger_sec ?? 0), { playAfter: true });
    });

    top.appendChild(badge);
    top.appendChild(live);
    top.appendChild(jumpBtn);

    const title = document.createElement("h4");
    title.className = "poi-title";
    title.textContent = card.title;

    const subtitle = document.createElement("p");
    subtitle.className = "poi-subtitle";
    subtitle.textContent = card.subtitle;

    const footer = document.createElement("div");
    footer.className = "poi-footer";

    const meta = document.createElement("span");
    meta.className = "poi-meta";
    meta.textContent = card.meta || "";

    const cta = document.createElement("a");
    cta.className = "poi-cta";
    cta.href = card.cta_url || "#";
    cta.target = "_blank";
    cta.rel = "noopener noreferrer";
    cta.innerHTML = `
      <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
        <path d="M12 21C15.5 17.4 18 14.1 18 10.5A6 6 0 1 0 6 10.5C6 14.1 8.5 17.4 12 21Z" stroke="currentColor" stroke-width="2" />
        <circle cx="12" cy="10.5" r="2.2" fill="currentColor" />
      </svg>
      <span>${card.cta_label || "打開地圖"}</span>
    `;

    footer.appendChild(meta);
    footer.appendChild(cta);

    article.appendChild(top);
    article.appendChild(title);
    article.appendChild(subtitle);
    article.appendChild(footer);
    els.cardsList.appendChild(article);
  });
}

function syncPoiCards(currentTime) {
  els.cardsList.querySelectorAll(".poi-card").forEach((cardEl) => {
    const triggerSec = Number(cardEl.dataset.triggerSec || 0);
    const triggered = currentTime >= triggerSec && (currentTime > 0 || !els.audio.paused);
    cardEl.classList.toggle("is-triggered", triggered);
  });
}

/* ==========================================================================
   Audio Seeking (with Blob fallback for local servers lacking Accept-Ranges)
   ========================================================================== */

function isRangeSeekable(targetSec) {
  const { seekable } = els.audio;
  if (!seekable || seekable.length === 0) return false;
  for (let i = 0; i < seekable.length; i += 1) {
    if (targetSec >= seekable.start(i) && targetSec <= seekable.end(i)) {
      return true;
    }
  }
  return false;
}

async function ensureBlobSrcForEpisode(ep) {
  if (state.blobUrlCache.has(ep.id)) return state.blobUrlCache.get(ep.id);
  const resp = await fetch(ep.audio_url);
  if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
  const blob = await resp.blob();
  const url = URL.createObjectURL(blob);
  state.blobUrlCache.set(ep.id, url);
  return url;
}

async function seekToPosition(targetSec, { playAfter = false } = {}) {
  const ep = getActiveEpisode();
  if (!ep) return;

  const maxDur = Number.isFinite(els.audio.duration) && els.audio.duration > 0
    ? els.audio.duration
    : ep.duration_sec;
  const clamped = Math.max(0, Math.min(targetSec, maxDur || targetSec));

  const usingBlob = els.audio.src.startsWith("blob:");
  if (!usingBlob && clamped > 0.25 && !isRangeSeekable(clamped)) {
    try {
      const wasPlaying = !els.audio.paused || playAfter;
      const blobUrl = await ensureBlobSrcForEpisode(ep);
      if (getActiveEpisode()?.id !== ep.id) return;

      await new Promise((resolve) => {
        const onReady = () => {
          els.audio.removeEventListener("loadedmetadata", onReady);
          els.audio.removeEventListener("error", onReady);
          resolve();
        };
        els.audio.addEventListener("loadedmetadata", onReady, { once: true });
        els.audio.addEventListener("error", onReady, { once: true });
        els.audio.src = blobUrl;
        els.audio.playbackRate = SPEED_OPTIONS[state.speedIndex];
        els.audio.load();
      });

      if (getActiveEpisode()?.id !== ep.id) return;
      els.audio.currentTime = clamped;
      const dur = Number.isFinite(els.audio.duration) && els.audio.duration > 0
        ? els.audio.duration
        : ep.duration_sec || 0;
      updateSliderVisual(clamped, dur);
      syncPoiCards(clamped);
      updateMediaSessionPosition();
      if (wasPlaying) {
        els.audio.play().catch(() => setAudioNotice("請點擊播放鍵開始收聽導覽。"));
      }
      return;
    } catch {
      // Fallback to normal seek
    }
  }

  els.audio.currentTime = clamped;
  updateSliderVisual(clamped, maxDur);
  syncPoiCards(clamped);
  updateMediaSessionPosition();

  if (playAfter) {
    els.audio.play().catch(() => setAudioNotice("請點擊播放鍵開始收聽導覽。"));
  }
}

function seekBy(deltaSec) {
  const ep = getActiveEpisode();
  const duration = Number.isFinite(els.audio.duration) && els.audio.duration > 0
    ? els.audio.duration
    : ep?.duration_sec || 0;
  const next = Math.max(0, Math.min((els.audio.currentTime || 0) + deltaSec, duration));
  seekToPosition(next, { playAfter: !els.audio.paused });
}

function selectEpisodeById(epId, { autoplay = false } = {}) {
  const ep = state.orderedEpisodes.find((item) => item.id === epId);
  if (!ep) return;
  state.activeEpisodeId = ep.id;
  state.adRotationOffset = 0;
  setAudioNotice("");

  els.currentRouteTag.textContent = ep.route_tag || "澳門世遺";
  els.currentEpNumber.textContent = ep.number || ep.id.toUpperCase();
  els.currentEpLang.textContent = `${ep.language || "普通話"} · 雙人對談`;
  els.currentTitle.textContent = ep.title;
  els.currentSummary.textContent = ep.summary;

  els.currentTopics.innerHTML = "";
  (ep.topics || []).forEach((topic) => {
    const span = document.createElement("span");
    span.className = "topic-tag";
    span.textContent = `#${topic}`;
    els.currentTopics.appendChild(span);
  });

  updateSortUI();
  updateCurrentDistanceBadge();
  renderEpisodeSelector();
  renderAdSlot(ep);
  renderLiveEvents(ep);
  renderCards(ep);

  els.audio.pause();
  els.audio.src = state.blobUrlCache.get(ep.id) || ep.audio_url;
  els.audio.playbackRate = SPEED_OPTIONS[state.speedIndex];
  els.audio.load();

  updatePlayButtonUI(false);
  updateSliderVisual(0, ep.duration_sec || 0);
  syncPoiCards(0);
  updateMediaSessionMetadata(ep);

  if (autoplay) {
    els.audio.play().catch(() => {});
  }
}

function switchToNextEpisode(autoplay = true) {
  const idx = state.orderedEpisodes.findIndex((e) => e.id === state.activeEpisodeId);
  const nextIdx = (idx + 1) % state.orderedEpisodes.length;
  const nextEp = state.orderedEpisodes[nextIdx];
  if (nextEp) {
    selectEpisodeById(nextEp.id, { autoplay });
  }
}

/* ==========================================================================
   Media Session API
   ========================================================================== */

function updateMediaSessionMetadata(ep) {
  if (!("mediaSession" in navigator) || !ep) return;
  const siteTitle = state.catalog?.site?.title || "澳門世遺漫步 Podcast";
  try {
    navigator.mediaSession.metadata = new MediaMetadata({
      title: ep.title,
      artist: "阿欣 & 阿明（普通話）",
      album: `${siteTitle} · ${ep.attraction_name || ep.route_tag || ""}`.trim(),
    });
  } catch {
    // Ignore unsupported environments
  }
}

function updateMediaSessionPosition() {
  if (!("mediaSession" in navigator) || typeof navigator.mediaSession.setPositionState !== "function") return;
  const duration = els.audio.duration;
  if (!Number.isFinite(duration) || duration <= 0) return;
  try {
    navigator.mediaSession.setPositionState({
      duration,
      playbackRate: els.audio.playbackRate || 1,
      position: Math.min(els.audio.currentTime || 0, duration),
    });
  } catch {
    // Ignore transient range errors
  }
}

function initMediaSessionHandlers() {
  if (!("mediaSession" in navigator)) return;
  const safeSet = (action, fn) => {
    try { navigator.mediaSession.setActionHandler(action, fn); } catch {}
  };
  safeSet("play", () => els.audio.play().catch(() => {}));
  safeSet("pause", () => els.audio.pause());
  safeSet("seekbackward", (d) => seekBy(-(d?.seekOffset || SKIP_SECONDS)));
  safeSet("seekforward", (d) => seekBy(d?.seekOffset || SKIP_SECONDS));
  safeSet("seekto", (d) => {
    if (typeof d?.seekTime === "number") seekToPosition(d.seekTime, { playAfter: !els.audio.paused });
  });
  safeSet("nexttrack", () => switchToNextEpisode(true));
  safeSet("previoustrack", () => {
    const idx = state.orderedEpisodes.findIndex((e) => e.id === state.activeEpisodeId);
    const prevIdx = (idx - 1 + state.orderedEpisodes.length) % state.orderedEpisodes.length;
    if (state.orderedEpisodes[prevIdx]) selectEpisodeById(state.orderedEpisodes[prevIdx].id, { autoplay: true });
  });
}

/* ==========================================================================
   Event Listeners & Bootstrap
   ========================================================================== */

function bindEvents() {
  els.btnSortNearest.addEventListener("click", () => {
    if (state.userLocation) {
      state.sortMode = "nearest";
      recalculateDistancesAndSort({ autoSelectNearest: true });
    } else {
      requestRealGeolocation({ autoSelectNearest: true });
    }
  });

  els.btnSortRoute.addEventListener("click", () => {
    state.sortMode = "route";
    recalculateDistancesAndSort({ autoSelectNearest: false });
  });

  els.btnLocateMe.addEventListener("click", () => {
    requestRealGeolocation({ autoSelectNearest: true });
  });

  els.btnPlayNearest.addEventListener("click", () => {
    if (state.orderedEpisodes[0]) {
      selectEpisodeById(state.orderedEpisodes[0].id, { autoplay: true });
    }
  });

  els.btnPlay.addEventListener("click", () => {
    setAudioNotice("");
    if (els.audio.paused) {
      els.audio.play().catch(() => setAudioNotice("無法播放音檔，請確認 MP3 已生成。"));
    } else {
      els.audio.pause();
    }
  });

  els.btnRewind.addEventListener("click", () => seekBy(-SKIP_SECONDS));
  els.btnForward.addEventListener("click", () => seekBy(SKIP_SECONDS));

  els.btnSpeed.addEventListener("click", () => {
    state.speedIndex = (state.speedIndex + 1) % SPEED_OPTIONS.length;
    const rate = SPEED_OPTIONS[state.speedIndex];
    els.audio.playbackRate = rate;
    els.btnSpeed.textContent = `${rate.toFixed(rate === 1.25 ? 2 : 1)}x`;
    updateMediaSessionPosition();
  });

  els.btnNextEp.addEventListener("click", () => {
    switchToNextEpisode(!els.audio.paused);
  });

  els.btnRotateAd.addEventListener("click", () => {
    state.adRotationOffset += 1;
    renderAdSlot(getActiveEpisode());
  });

  els.slider.addEventListener("input", () => {
    state.isSeeking = true;
    const previewTime = Number(els.slider.value);
    const dur = Number(els.slider.max) || getActiveEpisode()?.duration_sec || 0;
    updateSliderVisual(previewTime, dur);
  });

  els.slider.addEventListener("change", () => {
    const targetTime = Number(els.slider.value);
    state.isSeeking = false;
    seekToPosition(targetTime, { playAfter: !els.audio.paused });
  });

  els.audio.addEventListener("loadedmetadata", () => {
    const dur = Number.isFinite(els.audio.duration) ? els.audio.duration : getActiveEpisode()?.duration_sec || 0;
    updateSliderVisual(els.audio.currentTime || 0, dur);
    updateMediaSessionPosition();
  });

  els.audio.addEventListener("play", () => {
    updatePlayButtonUI(true);
    if ("mediaSession" in navigator) navigator.mediaSession.playbackState = "playing";
    syncPoiCards(els.audio.currentTime || 0);
    updateMediaSessionPosition();
  });

  els.audio.addEventListener("pause", () => {
    updatePlayButtonUI(false);
    if ("mediaSession" in navigator) navigator.mediaSession.playbackState = "paused";
    updateMediaSessionPosition();
  });

  els.audio.addEventListener("timeupdate", () => {
    const dur = Number.isFinite(els.audio.duration) && els.audio.duration > 0
      ? els.audio.duration
      : getActiveEpisode()?.duration_sec || 0;
    if (!state.isSeeking) updateSliderVisual(els.audio.currentTime || 0, dur);
    syncPoiCards(els.audio.currentTime || 0);
  });

  els.audio.addEventListener("ended", () => {
    updatePlayButtonUI(false);
    if ("mediaSession" in navigator) navigator.mediaSession.playbackState = "none";
  });

  els.audio.addEventListener("error", () => {
    updatePlayButtonUI(false);
    setAudioNotice("音檔載入失敗，請確認 web/audio/ 內已生成對應 MP3。");
  });
}

async function init() {
  bindEvents();
  initMediaSessionHandlers();

  if (window.location.protocol === "file:") {
    showStatusError(
      "請透過本機 HTTP 伺服器開啟此頁面",
      "瀏覽器禁止直接以 file:// 讀取 JSON。請執行以下指令後開啟 http://127.0.0.1:4173：",
      "python -m http.server 4173 --bind 127.0.0.1 -d web"
    );
    return;
  }

  try {
    const [epResp, evtResp] = await Promise.all([
      fetch(EPISODES_URL, { cache: "no-cache" }),
      fetch(EVENTS_URL, { cache: "no-cache" }).catch(() => null),
    ]);

    if (!epResp.ok) throw new Error(`HTTP ${epResp.status}`);
    const catalog = await epResp.json();
    if (!catalog || !Array.isArray(catalog.episodes) || catalog.episodes.length === 0) {
      throw new Error("episodes.json 內沒有可用的導覽集數資料");
    }

    state.catalog = catalog;
    state.rawEpisodes = catalog.episodes;
    state.orderedEpisodes = [...catalog.episodes].sort((a, b) => (a.order ?? 99) - (b.order ?? 99));

    if (evtResp && evtResp.ok) {
      state.eventsData = await evtResp.json().catch(() => null);
    }

    if (catalog.site?.title) {
      els.siteTitle.textContent = catalog.site.title;
      document.title = `${catalog.site.title}｜${catalog.site.subtitle || "AI 導覽"}`;
    }
    if (catalog.site?.subtitle) els.siteSubtitle.textContent = catalog.site.subtitle;
    if (catalog.site?.language) els.siteLangBadge.textContent = catalog.site.language;
    if (catalog.site?.source_url) els.sourceLink.href = catalog.site.source_url;
    if (catalog.site?.source_name) els.sourceLink.textContent = catalog.site.source_name;

    renderSimulatorChips();
    els.statusPanel.hidden = true;
    els.appMain.hidden = false;

    selectEpisodeById(state.orderedEpisodes[0].id, { autoplay: false });
  } catch (err) {
    showStatusError(
      "無法載入導覽資料（./data/episodes.json）",
      `讀取失敗（${err.message}）。請確認已執行語音管線並使用 HTTP 伺服器預覽：`,
      "python pipeline/run_all.py --mode seed && python -m http.server 4173 --bind 127.0.0.1 -d web"
    );
  }
}

init();
