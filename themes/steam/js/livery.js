/* livery for steam: the few behaviours css can't do alone.
   every part is switched by a css variable that an option file sets, so the
   theme settings turn them on and off. Steam re-renders often, so marks are
   re-applied from a throttled MutationObserver. nothing here changes what
   Steam does, except hold to confirm, which only delays a click. nothing here
   replaces what Steam draws either: marks are attributes, classes and a few
   small children of our own, removed again when they are done */
(() => {
    if (window.__livery) return;
    window.__livery = true;

    const root = document.documentElement;
    const css = (name) => getComputedStyle(root).getPropertyValue(name).trim();
    const on = (name) => css(name) === "on";
    const racing = () => on("--livery-steam-racing");
    const calm = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
    const ms = (name, fallback) => parseFloat(css(name)) || fallback;
    const steam = () => window.SteamUIStore || window.opener?.SteamUIStore;
    const apps = () => window.appStore || window.opener?.appStore;
    const details = () => window.appDetailsStore || window.opener?.appDetailsStore;

    /* the client's language: Steam's own locale, or the address Steam opened
       the window with. words of ours exist in English and Portuguese; any
       other language gets no words of ours, only shapes */
    const language = () => {
        try {
            const locale = String((window.LocalizationManager || window.opener?.LocalizationManager)?.m_rgLocalesToUse?.[0] || "");
            if (locale) return /^pt/i.test(locale) ? "pt" : /^en/i.test(locale) ? "en" : locale.slice(0, 2).toLowerCase();
        } catch (e) { /* fall back to the address */ }
        const search = (window.opener?.location?.search || "") + location.search;
        return /LANGUAGE=(portuguese|brazilian)/i.test(search) ? "pt" : "en";
    };

    /* Steam's class names are hashed. Millennium keeps a table from the
       readable names to the current hashes; S() turns ".PlayBar .PlayButton"
       into a selector that matches either */
    const api = () => window.MILLENNIUM_API || window.opener?.MILLENNIUM_API;
    const known = new Map();
    function hashes(name) {
        if (known.has(name)) return known.get(name);
        const list = new Set();
        for (const module of api()?.classMapList || []) if (module?.[name]) list.add(module[name]);
        const out = [...list].map((h) => "." + CSS.escape(h)).concat("." + name).join(", ");
        if (list.size) known.set(name, out);
        return out;
    }
    const S = (selector) => selector.replace(/\.([A-Za-z][\w-]*)/g, (m, name) => `:is(${hashes(name)})`);

    /* ---- clear menu windows ----
       most menus open as their own small window, and on Linux Steam makes
       those opaque: a rounded menu would show black square corners. Steam
       already builds composited, see-through windows for its toasts; this
       asks for the same when a menu window is created, and marks the window
       so client.css rounds only the menus that really are see-through. the
       windows are made by the shared context, the main window's opener */
    (function clearMenus() {
        const manager = window.opener?.g_PopupManager;
        const Popup = manager?.constructor;
        if (typeof Popup?.CreatePopup !== "function" || Popup.__liveryMenus) return;
        // only where it was tried: on Linux the flags give a see-through
        // window. on Windows and macOS (where the top menus are the system's
        // own) Steam's windows are left as they are, and client.css keeps
        // those menus square, so nothing can show a black corner
        if (!/Linux/i.test(navigator.userAgent) || /Android|CrOS/i.test(navigator.userAgent)) return;
        Popup.__liveryMenus = true;
        const COMPOSITED = 256, TRANSPARENT_PARENT = 4194304;
        const isMenu = (params) => /\bContextMenuPopupBody\b/.test(params?.body_class || "");
        const isClear = (params) => /\blivery-clear\b/.test(params?.html_class || "");
        const clear = (params) => {
            params.eCreationFlags = (params.eCreationFlags || 0) | COMPOSITED | TRANSPARENT_PARENT;
            if (!isClear(params)) params.html_class = ((params.html_class || "") + " livery-clear").trim();
        };
        const create = Popup.CreatePopup;
        Popup.CreatePopup = function (name, params) {
            try { if (isMenu(params)) clear(params); } catch (e) { /* leave Steam's own */ }
            return create.call(this, name, params);
        };

        /* the title bar and nav menus are made, hidden, before this runs. a
           hidden one is closed and made again at once with the same name, so
           Steam's menu keeps its window; one that is open waits for later */
        const wait = (test) => new Promise((done) => {
            let n = 0;
            const tick = () => (test() || ++n > 80) ? done() : setTimeout(tick, 25);
            tick();
        });
        async function remake() {
            let left = 0;
            for (const popup of [...manager.GetPopups()]) {
                const params = popup?.m_rgParams;
                if (!isMenu(params) || typeof popup.Show !== "function") continue;
                if (isClear(params) || popup.window?.document?.documentElement?.classList.contains("livery-clear")) continue;
                if (popup.BIsVisible?.() || !popup.m_bCreated) { left++; continue; }
                const name = popup.GetName?.();
                try {
                    clear(params);
                    popup.window?.SteamClient?.Window?.SetHideOnClose?.(false);
                    popup.Close();
                    // Show() would reuse a window that is closing: wait until
                    // Steam has let go of the old one
                    await wait(() => popup.BIsClosed() && !manager.GetExistingPopup(name));
                    for (let i = 0; i < 3 && !popup.window?.document?.body; i++) {
                        popup.Show(0);
                        await wait(() => popup.window?.document?.body);
                    }
                    popup.window?.SteamClient?.Window?.SetHideOnClose?.(!!params.bHideOnClose);
                } catch (e) { /* this one stays square */ }
            }
            return left;
        }
        let tries = 0;
        const again = async () => { if (await remake() && ++tries < 30) setTimeout(again, 2000); };
        setTimeout(again, 1500);
    })();

    /* the page the main window shows: Steam routes in memory, not in the address */
    const shownApp = () => {
        let path = "";
        try {
            const main = steam()?.WindowStore?.MainWindowInstance;
            path = main?.m_history?.location?.pathname || main?.m_locationPathname || "";
        } catch (e) { /* not ready */ }
        return String(path).match(/library\/app\/(\d+)/)?.[1] || null;
    };

    const runningIds = () => (steam()?.RunningApps || []).map((a) => String(a.appid ?? a.unAppID));

    /* ---- personal best: the longest session so far ----
       Steam keeps no per-session history, so livery keeps one: when a game
       starts, its start time is written down; when it stops, the length goes
       on a short list per game in localStorage. every window runs this, so a
       start is written once and the first window to see the stop takes it */

    const STORE = "livery.sessions";
    const read = () => {
        try { return Object.assign({ run: {}, laps: {} }, JSON.parse(localStorage.getItem(STORE))); }
        catch (e) { return { run: {}, laps: {} }; }
    };
    const write = (data) => { try { localStorage.setItem(STORE, JSON.stringify(data)); } catch (e) { /* full or blocked */ } };

    function laps(ids) {
        if (!steam()) return;
        const data = read();
        let changed = false;
        for (const id of ids) if (!data.run[id]) { data.run[id] = Date.now(); changed = true; }
        for (const id of Object.keys(data.run)) {
            if (ids.includes(id)) continue;
            const seconds = Math.round((Date.now() - data.run[id]) / 1000);
            delete data.run[id];
            if (seconds >= 60) data.laps[id] = [...(data.laps[id] || []), seconds].slice(-10);
            changed = true;
        }
        if (changed) write(data);
    }

    function best(id) {
        const data = read();
        const list = data.laps[id] || [];
        if (data.run[id]) return list.length > 0 && (Date.now() - data.run[id]) / 1000 > Math.max(...list);
        if (list.length < 2) return false;
        return list[list.length - 1] > Math.max(...list.slice(0, -1));
    }

    /* ---- light is state: the shown game is running ---- */

    function running() {
        const ids = runningIds();
        laps(ids);
        const shown = shownApp();
        const isRunning = ids.length > 0 && (!shown || ids.includes(shown));
        root.toggleAttribute("data-livery-running", isRunning);
        if (isRunning) document.querySelectorAll(".livery-lit").forEach((el) => el.classList.remove("livery-lit"));
    }

    /* ---- tyre compounds: the status you chose ----
       your own status is a compound: online soft, away medium, invisible
       hard. choosing offline takes the tyres off and turns the rain light on.
       friends keep their plain status colours */
    const COMPOUND = { 1: "soft", 3: "medium", 4: "medium", 7: "hard", 0: "off" };

    function chosen() {
        try {
            const self = (window.g_FriendsUIApp || window.opener?.g_FriendsUIApp)?.FriendStore?.m_self?.m_persona;
            if (!self?.m_bStatusInitialized) return null;
            return COMPOUND[self.m_ePersonaState] || null;
        } catch (e) { return null; }
    }

    let lastTyre;
    function compound() {
        const show = racing();
        const tyre = show ? chosen() : null;
        if (tyre) root.setAttribute("data-livery-compound", tyre); else root.removeAttribute("data-livery-compound");
        if (tyre !== lastTyre) { lastTyre = tyre; offline(); }
        // the status menu lists Online, Away, Invisible and Offline, in that order
        const entries = [...document.querySelectorAll(S(".StatusEntry"))];
        entries.forEach((el, i) => {
            const mark = show && entries.length === 4 ? ["soft", "medium", "hard", null][i] : null;
            if (mark) el.setAttribute("data-livery-compound", mark); else el.removeAttribute("data-livery-compound");
        });
    }

    /* ---- rain light: offline ---- */

    async function offline() {
        let off = !navigator.onLine;
        try {
            const mode = await window.SteamClient?.User?.GetOfflineMode?.();
            if (mode === true) off = true;
        } catch (e) { /* not available here */ }
        root.toggleAttribute("data-livery-offline", racing() && (off || chosen() === "off"));
    }

    /* ---- five lights: pressing Play turns the key into the gantry ----
       five red points light one by one, 200 ms apart, then all go out
       together and the key lights green until the game reports running.
       with reduced motion there is no sequence, the key only lights */

    function lit(key) {
        if (root.hasAttribute("data-livery-running")) return;
        key.classList.add("livery-lit");
        setTimeout(() => key.classList.remove("livery-lit"), 30000);
    }

    function lights(key) {
        if (key.querySelector(":scope > .livery-lights")) return;
        const gantry = document.createElement("span");
        gantry.className = "livery-lights";
        gantry.setAttribute("aria-hidden", "true");
        gantry.innerHTML = "<i></i><i></i><i></i><i></i><i></i>";
        key.classList.add("livery-launching");
        key.appendChild(gantry);
        [...gantry.children].forEach((dot, i) => setTimeout(() => dot.classList.add("on"), 200 * (i + 1)));
        setTimeout(() => {
            gantry.remove();
            key.classList.remove("livery-launching");
            lit(key);
        }, 1200);
    }

    document.addEventListener("click", (event) => {
        const button = event.target.closest?.(S(".PlayBar .PlayButton"));
        if (!button || !racing() || root.hasAttribute("data-livery-running")) return;
        if (button.matches(S(".Disabled")) || button.disabled) return;
        const id = shownApp();
        const app = id && apps()?.GetAppOverviewByAppID?.(Number(id));
        if (app && app.installed === false) return; // that key says Install
        const key = button.closest(S(".PlayButtonContainer")) || button;
        if (calm()) lit(key);
        else lights(key);
    }, true);

    /* ---- garage 56: a game on a beta branch ---- */

    const beta = (name) => !!name && !/^(public|default)$/i.test(name);
    let betas = new Map(); // display name -> appid, only games on a beta
    function scanBetas() {
        const out = new Map();
        try {
            for (const app of apps()?.allApps || []) if (beta(app.active_beta)) out.set(app.display_name, String(app.appid));
        } catch (e) { /* store not ready */ }
        betas = out;
    }
    function onBeta(id) {
        if (!id) return false;
        for (const value of betas.values()) if (value === String(id)) return true;
        try { return beta(details()?.GetAppDetails?.(Number(id))?.strSelectedBeta); } catch (e) { return false; }
    }

    /* ---- small helpers for the references below ---- */

    const now = () => (typeof window.__liveryNow === "function" ? new Date(window.__liveryNow()) : new Date());
    const clock = (seconds) => {
        const s = Math.max(0, Math.round(seconds));
        const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60);
        return `${h}:${String(m).padStart(2, "0")}`; // a session in h:mm, like 2:14
    };
    // a length, not a time of day: "15m05s", "1h04m", so it never reads as a clock
    const span = (seconds) => {
        const s = Math.max(0, Math.round(seconds));
        const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), r = s % 60;
        return h > 0 ? `${h}h${String(m).padStart(2, "0")}m` : `${m}m${String(r).padStart(2, "0")}s`;
    };
    const MINUS = "−";
    const signed = (n, text) => (n > 0 ? "+" : n < 0 ? MINUS : "±") + text;
    const keep = (key, fallback) => {
        try { return Object.assign(fallback, JSON.parse(localStorage.getItem(key))); } catch (e) { return fallback; }
    };
    const put = (key, value) => { try { localStorage.setItem(key, JSON.stringify(value)); } catch (e) { /* full */ } };

    /* a small child of ours, made once and found again on the next pass */
    function mine(parent, cls, tag = "span") {
        let el = parent.querySelector(`:scope > .${cls}`);
        if (!el) {
            el = document.createElement(tag);
            el.className = cls;
            el.setAttribute("aria-hidden", "true");
            parent.appendChild(el);
        }
        return el;
    }
    // writes only when it changes: a write is a mutation, and marks() runs on mutations
    const text = (el, value) => { if (el.textContent !== value) el.textContent = value; };
    const drop = (scope, cls) => scope.querySelectorAll(`.${cls}`).forEach((el) => el.remove());

    /* sizes as Steam prints them, in bytes: "1.44 GB", "773,1 MB" */
    function bytes(text) {
        const m = String(text).replace(/\s/g, " ").match(/([\d.,]+)\s*([KMGT]?i?B)\b/i);
        if (!m) return null;
        let n = m[1];
        n = /,\d{1,2}$/.test(n) ? n.replace(/\./g, "").replace(",", ".") : n.replace(/,/g, "");
        const unit = { B: 0, KB: 1, MB: 2, GB: 3, TB: 4 }[m[2].toUpperCase().replace("I", "")] ?? 0;
        return parseFloat(n) * 1024 ** unit;
    }
    function size(n) {
        const units = ["B", "KB", "MB", "GB", "TB"];
        let i = 0;
        while (n >= 1024 && i < units.length - 1) { n /= 1024; i++; }
        return `${n >= 100 || i === 0 ? Math.round(n) : n.toFixed(n >= 10 ? 1 : 2)} ${units[i]}`;
    }

    /* ---- the calendar: one dot a year, and the orange weekend ----
       30 September: every date Steam shows carries a tiny orange point.
       the last weekend of August (Friday to Sunday, the Dutch race at
       Zandvoort, last run in 2026): red turns orange for three days.
       worked out from the date alone, no network */
    function oranje(d) {
        const y = d.getFullYear();
        const sunday = new Date(y, 7, 31);
        sunday.setDate(31 - sunday.getDay()); // the last Sunday of August
        const friday = new Date(y, 7, sunday.getDate() - 2);
        const end = new Date(y, 7, sunday.getDate() + 1);
        return d >= friday && d < end;
    }
    const birthday = (d) => d.getMonth() === 8 && d.getDate() === 30;

    function calendar() {
        const d = now();
        root.toggleAttribute("data-livery-oranje", racing() && oranje(d));
        root.toggleAttribute("data-livery-dot", racing() && birthday(d));
    }

    /* ---- personal best: the last session, in green, and the gap ---- */
    function personalBest(id) {
        const data = read();
        const list = data.laps[id] || [];
        if (data.run[id] || list.length < 2) return null;
        const last = list[list.length - 1], before = Math.max(...list.slice(0, -1));
        return last > before ? { last, gap: last - before } : null;
    }

    /* ---- delta: play time since the last visit to the game page ---- */
    const VISITS = "livery.visits";
    let visit = { id: null, delta: 0 };
    function visited(id) {
        if (!id || visit.id === id) return;
        const app = apps()?.GetAppOverviewByAppID?.(Number(id));
        const minutes = app?.minutes_playtime_forever;
        if (typeof minutes !== "number") return;
        const seen = keep(VISITS, {});
        visit = { id, delta: typeof seen[id] === "number" ? minutes - seen[id] : 0 };
        seen[id] = minutes;
        put(VISITS, seen);
    }

    /* ---- downloads: how long each update took, and when one ends ----
       Steam keeps when an update ended, not when it began. livery notes
       the start the first time it sees the game downloading, and keeps
       the last five lengths per game */
    const UPDATES = "livery.updates";
    const started = Date.now() / 1000;
    const finishing = new Set(); // appids whose chequer is still to show
    let ended = null; // appid -> completed_time already counted
    const downloads = () => window.downloadsStore || window.opener?.downloadsStore;

    function updates() {
        const store = downloads();
        if (!store) return;
        const data = keep(UPDATES, { start: {}, took: {} });
        let changed = false;
        let items = [];
        try { items = store.AllTransfers || []; } catch (e) { /* not ready */ }
        for (const item of items) {
            const id = String(item.appid);
            if (item.active && !item.completed && !data.start[id]) { data.start[id] = Date.now() / 1000; changed = true; }
        }
        let done = [];
        try { done = [...(store.RecentlyCompleted || []), ...items.filter((i) => i.completed)]; } catch (e) { /* not ready */ }
        if (!ended) { ended = new Map(done.map((i) => [String(i.appid), i.completed_time])); return changed && put(UPDATES, data); }
        for (const item of done) {
            const id = String(item.appid), t = item.completed_time;
            if (!t || ended.get(id) >= t) continue;
            ended.set(id, t);
            if (t >= started - 5) finishing.add(id);
            if (data.start[id] && data.start[id] < t) {
                data.took[id] = [...(data.took[id] || []), { t, s: Math.round(t - data.start[id]) }].slice(-5);
            }
            delete data.start[id];
            changed = true;
        }
        if (changed) put(UPDATES, data);
    }

    /* ---- shift lights: the download meters are six strokes ----
       network against the peak, the peak against the speed limit when one
       is set, disk against the fastest it has written. a meter that reaches
       its limit flashes blue once, and not again for half a minute */
    const shift = { disk: 0, flashed: [0, 0, 0], full: [false, false, false] };
    function shiftLights(show) {
        const page = document.querySelector(S(".DownloadsPage"));
        if (!page) return;
        const stats = [...page.querySelectorAll(S(".DownloadGraphStats .SingleStat"))];
        if (!show || stats.length < 3) { drop(page, "livery-shift"); return; }
        let o = {};
        try { o = downloads()?.CurrentViewingDownloadOverview || {}; } catch (e) { /* not ready */ }
        const net = o.update_network_bytes_per_second || 0, peak = o.update_peak_network_bytes_per_second || 0;
        const disk = o.update_disc_bytes_per_second || 0;
        shift.disk = Math.max(shift.disk, disk);
        let limit = 0;
        try { limit = (downloads()?.CurrentViewingDownloadThrottleRate || 0) * 1024; } catch (e) { /* none */ }
        const ratios = [peak ? net / peak : 0, limit ? peak / limit : peak ? 1 : 0, shift.disk ? disk / shift.disk : 0];
        stats.slice(0, 3).forEach((stat, i) => {
            const row = stat.querySelector(S(".LegendRow .LegendBox")) || stat.querySelector(S(".LegendRow")) || stat;
            const meter = mine(row, "livery-shift");
            if (meter.children.length !== 6) meter.innerHTML = "<i></i><i></i><i></i><i></i><i></i><i></i>";
            const lit = Math.max(0, Math.min(6, Math.round(ratios[i] * 6)));
            [...meter.children].forEach((stroke, k) => stroke.classList.toggle("on", k < lit));
            const full = lit === 6 && (i !== 1 || limit > 0);
            if (full && !shift.full[i] && Date.now() - shift.flashed[i] > 30000 && !calm()) {
                shift.flashed[i] = Date.now();
                meter.classList.remove("livery-flash");
                void meter.offsetWidth;
                meter.classList.add("livery-flash");
            }
            shift.full[i] = full;
        });
    }

    /* ---- the downloads page: chequer, yellow sector, team radio ---- */
    function downloadsPage(show) {
        const page = document.querySelector(S(".DownloadsPage"));
        if (!page) return;
        const data = keep(UPDATES, { start: {}, took: {} });
        page.querySelectorAll("[data-rfd-draggable-id]").forEach((wrap) => {
            const id = wrap.getAttribute("data-rfd-draggable-id");
            const item = wrap.querySelector(S(".SectionItem"));
            const done = !!wrap.closest(S(".Section.Completed"));
            if (!item) return;
            // chequer: shown once, the first time the finished game is seen here
            if (show && done && finishing.has(id) && !item.classList.contains("livery-chequer")) {
                finishing.delete(id);
                item.classList.add("livery-chequer");
                setTimeout(() => item.classList.remove("livery-chequer"), calm() ? 0 : 2000);
            }
            // yellow sector: the update took longer than the one before it
            const status = item.querySelector(S(".SectionItemStatus"));
            const took = data.took[id] || [];
            const last = took[took.length - 1];
            if (status && show && done && last) {
                const prev = took[took.length - 2];
                const el = mine(status, "livery-took");
                text(el, span(last.s));
                el.classList.toggle("livery-slower", !!prev && last.s > prev.s);
            } else if (status) drop(status, "livery-took");
        });
        // team radio: an empty list says so in two words
        page.querySelectorAll(S(".EmptyTransfers .Text")).forEach((el) => el.toggleAttribute("data-livery-radio", show));
    }

    /* ---- chequer in the footer: when a download finishes, the bottom
       bar's progress stays one second longer, its bar a chequered strip.
       Steam drops its progress the moment the download ends, so a copy of
       the last one is kept and put back for that second ---- */
    const footer = { last: null };
    function footerFlag(show) {
        const status = document.querySelector(S(".BottomBar .DownloadStatus"));
        if (!status) return;
        const live = status.querySelector(S(".DownloadStatusContent .DetailedDownloadProgress"));
        if (live) { footer.last = live.cloneNode(true); return; }
        if (!footer.last || status.querySelector(".livery-flag")) return;
        const copy = footer.last;
        footer.last = null;
        if (!show) return;
        const now = Date.now() / 1000;
        let recent = false;
        try {
            const store = downloads();
            const done = [...(store.RecentlyCompleted || []), ...(store.AllTransfers || []).filter((i) => i.completed)];
            recent = done.some((i) => i.completed_time && now - i.completed_time < 15);
        } catch (e) { /* not ready */ }
        if (!recent) return;
        copy.classList.add("livery-flag");
        copy.querySelectorAll(S(".Status.Percentage")).forEach((el) => { el.textContent = "100 %"; });
        status.appendChild(copy);
        status.classList.add("livery-flagged");
        setTimeout(() => { copy.remove(); status.classList.remove("livery-flagged"); }, 1000);
    }

    /* ---- tear-off: Clear All on Completed peels the list away ---- */
    let tearing = false;
    document.addEventListener("click", (event) => {
        const button = event.target.closest?.(S(".Section.Completed .RemoveAllButton"));
        if (!button || tearing || !racing() || calm()) return;
        const list = button.closest(S(".Section"))?.querySelector(S(".SectionList"));
        if (!list) return;
        event.preventDefault();
        event.stopImmediatePropagation();
        tearing = true;
        list.classList.add("livery-tearoff");
        setTimeout(() => {
            button.click();
            tearing = false;
            setTimeout(() => list.classList.remove("livery-tearoff"), 1200);
        }, ms("--livery-duration-morph", 330));
    }, true);

    /* ---- timing tower: Settings, Storage, sorted by size ----
       the leader shows its size; every row below shows its gap to the
       leader. a row that moved up since the last visit shows a small
       triangle, once. the list is only a tower while it is sorted by size */
    const TOWER = "livery.tower";
    let tower = null; // this visit: { leader, before: {name: index}, order: {}, shown: Set }
    function storageTower(show) {
        const rows = [...document.querySelectorAll(S(".LibraryInventory .AppBody"))];
        if (!rows.length) {
            tower = null;
            return;
        }
        const list = rows.map((row) => {
            const name = row.querySelector(S(".AppName"))?.textContent.trim() || "";
            const sizeEl = row.querySelector(S(".AppSize"));
            const top = parseFloat(row.parentElement?.style.top || row.style.top || "NaN");
            return { row, name, sizeEl, n: bytes(sizeEl?.getAttribute("aria-label") || sizeEl?.textContent), top };
        }).filter((r) => r.sizeEl && r.n !== null);
        const sorted = list.length > 1 && list.every((r, i) => i === 0 || r.n <= list[i - 1].n + 1);
        if (!tower) tower = { leader: 0, before: keep(TOWER, {}), order: {}, shown: new Set() };
        tower.leader = Math.max(tower.leader, ...list.map((r) => r.n));
        list.forEach((r) => {
            const index = Number.isNaN(r.top) ? null : Math.round(r.top / (r.row.offsetHeight || 58));
            if (index !== null && sorted) tower.order[r.name] = index;
            const on = show && sorted;
            const gap = tower.leader - r.n;
            r.sizeEl.toggleAttribute("data-livery-gap", on && gap > 0);
            if (on && gap > 0) r.sizeEl.setAttribute("data-livery-gap", MINUS + size(gap));
            const was = tower.before[r.name];
            const up = on && index !== null && typeof was === "number" && index < was && !tower.shown.has(r.name);
            if (up) {
                tower.shown.add(r.name);
                r.row.classList.add("livery-up");
                setTimeout(() => r.row.classList.remove("livery-up"), 3000);
            }
        });
        // kept as it goes: a closed window never gets to say goodbye
        const order = JSON.stringify(Object.assign({}, tower.before, tower.order));
        if (order !== tower.saved) { tower.saved = order; try { localStorage.setItem(TOWER, order); } catch (e) { /* full */ } }
    }

    /* ---- P1: the library sorted by hours played ----
       a shelf whose games run from most played down gets P1, P2 and P3 on
       its first three. checked against Steam's own play time, so it never
       shows on a list sorted by anything else */
    function podium(show) {
        const store = apps();
        document.querySelectorAll(S(".CSSGrid")).forEach((grid) => {
            const boxes = [...grid.querySelectorAll(S(".LibraryItemBox"))];
            const cards = boxes.map((box) => {
                const sub = box.parentElement?.querySelector(S(".LibraryItemBoxSubscript"));
                const name = box.parentElement?.querySelector(':scope > div[style*="none"]')?.textContent.trim();
                return { box, sub, name };
            });
            let on = show && cards.length >= 3 && cards.slice(0, 3).every((c) => c.sub && /\d/.test(c.sub.textContent));
            if (on && store?.allApps) {
                const minutes = cards.slice(0, 6).map((c) => store.allApps.find((a) => a.display_name === c.name)?.minutes_playtime_forever);
                on = minutes.every((m) => typeof m === "number") && minutes.every((m, i) => i === 0 || m <= minutes[i - 1])
                    && minutes[0] > 0 && cards.slice(0, 3).every((c, i) => {
                        const shown = parseFloat(c.sub.textContent.replace(",", ".").match(/[\d.]+/)?.[0]);
                        return Math.abs(shown - minutes[i] / 60) < 1 || Math.abs(shown - minutes[i]) < 1;
                    });
            }
            cards.forEach((c, i) => {
                if (on && i < 3) c.box.setAttribute("data-livery-p", `P${i + 1}`);
                else c.box.removeAttribute("data-livery-p");
            });
        });
    }

    /* ---- noted: Steam Cloud conflicts read like a steward's note ----
       a conflict is noted; the sync that follows is under review; when it
       is back up to date, no action needed, for five seconds. Steam's own
       button and dialog stay as they are */
    const NOTED = {
        en: ["Noted", "Under review", "No action needed"],
        pt: ["Anotado", "Em análise", "Nenhuma ação necessária"],
    };
    const cloud = { id: null, state: 0, since: 0 };
    function noted(show, id) {
        const words = NOTED[language()];
        const els = document.querySelectorAll(S(".AppDetailsMain .PlayBarCloudStatusContainer .LastPlayedInfo"));
        if (!els.length) return;
        let status = null;
        try { status = details()?.GetAppDetails?.(Number(id))?.eCloudStatus; } catch (e) { /* none */ }
        if (cloud.id !== id) Object.assign(cloud, { id, state: 0, since: 0 });
        if (status === 9) cloud.state = 1;
        else if (cloud.state && [4, 6, 7].includes(status)) cloud.state = 2;
        else if (cloud.state && cloud.state < 3 && status === 3) Object.assign(cloud, { state: 3, since: Date.now() });
        else if (cloud.state === 3 && Date.now() - cloud.since > 5000) cloud.state = 0;
        const label = show && words && cloud.state ? words[cloud.state - 1] : null;
        els.forEach((el) => {
            if (label) el.setAttribute("data-livery-noted", label);
            else el.removeAttribute("data-livery-noted");
        });
    }

    /* ---- MAX: a value at its top reads MAX ---- */
    function maxed(show) {
        document.querySelectorAll(S(".SliderControlAndNotches")).forEach((slider) => {
            const v = parseFloat(slider.style.getPropertyValue("--normalized-slider-value"));
            const text = slider.getAttribute("aria-valuetext") || slider.getAttribute("aria-valuenow") || "";
            slider.setAttribute("data-livery-value", show && v >= 0.999 ? "MAX" : text);
        });
        // achievements at 100%: the words "100%" alone, in the achievement parts
        document.querySelectorAll(S(".UnlockedLabelPercent, .AchievementsSection, .AchievementProgressPercent")).forEach((box) => {
            const walker = document.createTreeWalker(box, NodeFilter.SHOW_TEXT);
            for (let node = walker.nextNode(); node; node = walker.nextNode()) {
                const t = node.nodeValue;
                if (show && /^\s*\(?100\s?%\)?\s*$/.test(t)) {
                    node.__liveryWas = t;
                    node.nodeValue = t.replace(/100\s?%/, "MAX");
                } else if (!show && node.__liveryWas && /MAX/.test(t)) {
                    node.nodeValue = node.__liveryWas;
                    delete node.__liveryWas;
                }
            }
        });
    }

    /* ---- kerbs: keep pushing past the end of a slider ----
       dragging on past either end, or pressing the arrow or turning the
       wheel again there, grows a red and white kerb at that end with the
       overshoot, up to 12 px. letting go, it springs back */
    const KERB = 12, KERB_STEP = 4;
    let kerbRelease = 0;
    function kerb(slider, side, length) {
        if (!slider) return;
        if (!racing() || calm()) length = 0;
        slider.setAttribute("data-livery-kerb", side);
        slider.style.setProperty("--livery-kerb", Math.max(0, Math.min(KERB, length)) + "px");
    }
    function kerbBack(slider) {
        if (!slider) return;
        slider.style.setProperty("--livery-kerb", "0px");
    }
    const edge = (slider) => {
        const v = parseFloat(slider.style.getPropertyValue("--normalized-slider-value"));
        return v >= 0.999 ? "end" : v <= 0.001 ? "start" : null;
    };
    let dragging = null;
    document.addEventListener("pointerdown", (e) => {
        dragging = e.target.closest?.(S(".SliderControlAndNotches")) || null;
    }, true);
    document.addEventListener("pointermove", (e) => {
        if (!dragging || !(e.buttons & 1)) return;
        const track = dragging.querySelector(S(".SliderControl")) || dragging;
        const r = track.getBoundingClientRect();
        const side = edge(dragging);
        const over = side === "end" ? e.clientX - r.right : side === "start" ? r.left - e.clientX : 0;
        if (over > 0) kerb(dragging, side, over * KERB / 160);
        else kerbBack(dragging);
    }, true);
    const letGo = () => { kerbBack(dragging); dragging = null; };
    document.addEventListener("pointerup", letGo, true);
    document.addEventListener("pointercancel", letGo, true);
    const nudge = (slider, towardsEnd) => {
        const side = edge(slider);
        if (!side || (side === "end") !== towardsEnd) return;
        const was = parseFloat(slider.style.getPropertyValue("--livery-kerb")) || 0;
        kerb(slider, side, was + KERB_STEP);
        clearTimeout(kerbRelease);
        kerbRelease = setTimeout(() => kerbBack(slider), 300);
    };
    document.addEventListener("keydown", (e) => {
        const slider = e.target.closest?.(S(".SliderControlAndNotches"));
        if (!slider) return;
        if (e.key === "ArrowRight" || e.key === "ArrowUp") nudge(slider, true);
        if (e.key === "ArrowLeft" || e.key === "ArrowDown") nudge(slider, false);
    }, true);
    document.addEventListener("wheel", (e) => {
        const slider = e.target.closest?.(S(".SliderControlAndNotches"));
        if (slider) nudge(slider, e.deltaY < 0);
    }, { capture: true, passive: true });

    /* ---- 24 hours: the auto-update window as a day ruler ----
       Settings, Downloads, when updates are held to a window: 24 ticks,
       the hours inside the window lit, the current hour filling with its
       minutes, and the 16:00 tick yellow */
    function dayRuler(show) {
        const settings = window.settingsStore || window.opener?.settingsStore;
        const cs = settings?.m_ClientSettings;
        const body = document.querySelector(S(".DialogBody.DownloadBody"));
        if (!body) return;
        const on = show && cs?.restrict_auto_updates;
        if (!on) { drop(body, "livery-ruler"); return; }
        // the hour pickers Steam shows under the switch sit in the same
        // section as the update timing drop-down
        const anchor = body.querySelector(S(".DialogControlsSection .FakeContainer"))?.parentElement;
        if (!anchor) return;
        const ruler = mine(anchor, "livery-ruler", "div");
        if (ruler.children.length !== 24) ruler.innerHTML = "<i></i>".repeat(24);
        const start = cs.restrict_auto_updates_start, end = cs.restrict_auto_updates_end;
        const inside = (h) => start === end ? true : start < end ? h >= start && h < end : h >= start || h < end;
        const d = now(), hour = d.getHours();
        [...ruler.children].forEach((tick, h) => {
            tick.className = (inside(h) ? "lit" : "") + (h === 16 ? " sixteen" : "") + (h % 6 === 0 ? " major" : "") + (h === hour ? " now" : "");
            if (h === hour) tick.style.setProperty("--livery-fill", Math.round((d.getMinutes() / 60) * 100) + "%");
        });
        ruler.setAttribute("aria-label", `${String(start).padStart(2, "0")}:00 to ${String(end).padStart(2, "0")}:00`);
        ruler.removeAttribute("aria-hidden");
        ruler.setAttribute("role", "img");
    }

    /* ---- one dot a year: the dates Steam shows ---- */
    const DATES = ".AppDetailsMain .PlayBar .LastPlayed .LastPlayedInfo, .AppUsageValue, .DownloadsPage .SectionItemStatus > div:first-child, .AchievementUnlockTime, .UnlockDate, .EventDate, .LibraryHomeWhatsNew .DateAndTime, .PartnerEventDate";
    function dates(show) {
        document.querySelectorAll(S(DATES)).forEach((el) => {
            const cloudy = el.closest(S(".SuperimposedGridItems, .PlayBarCloudStatusContainer"));
            el.toggleAttribute("data-livery-date", show && !cloudy);
        });
    }

    /* ---- the install dialog's drive list: the picked drive ----
       Steam marks the picked row with a class that has no readable name, so
       the row says it itself, from the "active" its own component holds */
    function pickedFolder() {
        document.querySelectorAll(S(".FolderSelector .FolderOption")).forEach((row) => {
            let fiber = row[Object.keys(row).find((k) => k.startsWith("__reactFiber"))];
            // the node keeps the fiber it was made with; the live one carries its current class
            const props = row[Object.keys(row).find((k) => k.startsWith("__reactProps"))];
            if (fiber?.alternate && fiber.memoizedProps?.className !== props?.className) fiber = fiber.alternate;
            for (let i = 0; fiber && i < 6; i++, fiber = fiber.return) {
                const props = fiber.memoizedProps;
                if (props && "folder" in props && "active" in props) {
                    row.toggleAttribute("data-livery-picked", !!props.active);
                    return;
                }
            }
        });
    }

    /* ---- marks that follow what Steam renders ---- */

    function marks() {
        const show = racing();

        // purple: rare achievements
        document.querySelectorAll(S(".AchievementListItemBase, .AchievementCarouselItem, .SortableUserAchievement")).forEach((el) => {
            if (el.children.length > 12) return;
            const m = el.textContent.match(/(\d+(?:[.,]\d+)?)\s?%/);
            const rare = show && m && parseFloat(m[1].replace(",", ".")) <= 5;
            el.toggleAttribute("data-livery-purple", !!rare && !el.querySelector("[data-livery-purple]"));
        });

        // position lights: what waits in each downloads section
        document.querySelectorAll(S(".DownloadsPage .SectionTitle")).forEach((title) => {
            const section = title.closest(S(".Section")) || title.parentElement;
            const items = section && !section.matches(S(".Completed")) ? section.querySelectorAll(S(".SectionItem")) : [];
            const waiting = [...items].filter((i) => !i.querySelector(S(".PlayButtonContainer"))).length;
            title.toggleAttribute("data-livery-queue", show && waiting > 0);
            title.style.setProperty("--livery-queue", String(Math.min(waiting, 3)));
        });

        // knockout: games that are not installed are dimmed; the thin red
        // line marks the one place where installed games end and the rest
        // begin, so it only shows when the uninstalled ones follow together.
        // garage 56: a game on a beta branch carries a small chip by its name
        const uninstalled = S(".Uninstalled");
        const entries = [...document.querySelectorAll(S(".GameListEntryContainer"))];
        const out = entries.map((entry) => show && !!entry.parentElement?.matches(uninstalled));
        // a run of uninstalled games that lasts to the end of its collection
        let tail = out.length;
        for (let i = out.length - 1; i >= 0 && out[i]; i--) tail = i;
        entries.forEach((entry, i) => {
            entry.classList.toggle("livery-knockout", out[i]);
            entry.classList.toggle("livery-knockout-first", out[i] && i === tail && i > 0 && !out[i - 1]);
            const name = entry.querySelector(":scope > span:last-of-type");
            if (name) name.toggleAttribute("data-livery-beta", show && betas.has(name.textContent.trim()));
        });

        // the game page: garage 56, personal best, delta, noted
        const id = shownApp();
        const onTheBeta = show && onBeta(id);
        document.querySelectorAll(S(".AppDetailsMain .PlayBar .StatusAndStats")).forEach((el) => {
            el.toggleAttribute("data-livery-beta", onTheBeta);
        });
        if (id) visited(id);
        const pb = show && id ? personalBest(id) : null;
        document.querySelectorAll(S(".AppDetailsMain .PlayBar .LastPlayed") + ":not(" + S(".SuperimposedGridItems") + ")").forEach((el) => {
            const info = el.querySelector(S(".LastPlayedInfo")) || el;
            if (!pb) { drop(info, "livery-pb"); return; }
            const chip = mine(info, "livery-pb");
            text(mine(chip, "livery-time", "b"), clock(pb.last));
            text(mine(chip, "livery-gap"), signed(pb.gap, clock(pb.gap)));
        });
        document.querySelectorAll(S(".AppDetailsMain .PlayBar .Playtime .PlayBarDetailLabel")).forEach((el) => {
            const delta = show && visit.id === id ? visit.delta : 0;
            if (delta < 6) { drop(el, "livery-delta"); return; } // a tenth of an hour or more
            text(mine(el, "livery-delta"), signed(delta, (delta / 60).toFixed(1) + " h"));
        });
        // each part on its own: one that fails never stops the others
        for (const part of [() => noted(show, id), shiftLights, footerFlag, downloadsPage, storageTower, podium, maxed, dayRuler, dates, pickedFolder, compound]) {
            try { part(show); } catch (e) { /* Steam changed under this part; it waits for the next pass */ }
        }
    }

    let queued = false;
    const schedule = () => {
        if (queued) return;
        queued = true;
        requestAnimationFrame(() => { queued = false; marks(); });
    };
    new MutationObserver(schedule).observe(document.documentElement, { childList: true, subtree: true });
    // picking a drive only swaps a class: look again right after
    for (const type of ["click", "keyup"]) document.addEventListener(type, () => setTimeout(pickedFolder, 50), true);

    /* ---- hold to confirm: arm, then hold 1.82 s ----
       the first press arms: the label says "Hold to uninstall" and three
       sectors drain, one a second, then it disarms. press and hold fills the
       key; letting go early cancels, Esc disarms. only a full hold lets the
       original click through. Steam's own text is never touched: the label is
       a layer of ours over it, removed when the key disarms */

    /* only the key that commits asks for the hold: a destructive button
       inside Steam's own confirmation dialog. a menu item that only opens
       that dialog is a plain click, so nothing asks twice */
    const DANGER_BUTTON = /^(uninstall|delete|remove|desinstalar|excluir|apagar|remover)\b/i;
    const HOLD = { en: "Hold to ", pt: "Segure para " };
    /* the same keys in any language: Steam's own words for them, from its
       localisation table, so the hold does not depend on English */
    const DANGER_TOKENS = ["UninstallDialog_Uninstall", "ContentManagement_UninstallButton", "Button_Delete",
        "GroupSettings_Permissions_ConfirmDeleteButton", "GroupSettings_Invite_ConfirmDeleteButton",
        "Settings_Internet_WebBrowserDataDeleteButton", "AppControllerConfiguration_DeleteConfig_Confirm"];
    let dangerWords = null;
    function isDangerWord(text) {
        if (DANGER_BUTTON.test(text)) return true;
        if (!dangerWords) {
            const table = (window.LocalizationManager || window.opener?.LocalizationManager)?.m_mapTokens;
            if (!table) return false;
            dangerWords = new Set(DANGER_TOKENS.map((t) => String(table.get(t) || "").trim().toLowerCase()).filter(Boolean));
        }
        return dangerWords.has(text.replace(/[.…]+$/, "").trim().toLowerCase());
    }
    const DIALOG = ".ModalPosition, .ModalDialogPopup, .DialogContent, .GenericConfirmDialog";
    let armed = null;
    let disarm = 0;
    let hold = 0;
    let confirmed = null;
    let confirmedAt = 0;

    /* Steam's own label, without the layer of ours */
    function own(el) {
        let text = "";
        for (const node of el.childNodes) if (!node.classList?.contains("livery-hold")) text += node.textContent;
        return text.trim();
    }

    function dangerous(target) {
        if (!target?.closest || !on("--livery-steam-hold")) return null;
        const button = target.closest(".DialogButton, button");
        if (!button || !isDangerWord(own(button))) return null;
        if (button.closest(S(".contextMenu, .contextMenuItem, .MenuItem"))) return null;
        const inDialog = button.closest(S(DIALOG)) || button.closest('[role="dialog"], [role="alertdialog"]')
            || document.body.matches(S(".ModalDialogPopup, .PopupFullWindow"));
        return inDialog ? button : null;
    }

    function words(el) {
        const verb = own(el).replace(/[.…]+$/, "").toLowerCase();
        const lang = language();
        if (lang === "pt" && /^uninstall/.test(verb)) return HOLD.pt + "desinstalar";
        if (lang === "en" && /^desinstalar/.test(verb)) return HOLD.en + "uninstall";
        return lang in HOLD && DANGER_BUTTON.test(verb) ? HOLD[lang] + verb : verb;
    }

    function layer(el) {
        const label = words(el);
        el.querySelector(":scope > .livery-hold")?.remove();
        const span = document.createElement("span");
        span.className = "livery-hold";
        span.setAttribute("aria-hidden", "true");
        span.innerHTML = '<b></b><span class="livery-hold-sectors"><i></i><i></i><i></i></span>';
        span.firstChild.textContent = label;
        el.appendChild(span);
        el.setAttribute("aria-label", label);
    }

    function reset(el) {
        if (!el) return;
        el.classList.remove("livery-armed", "livery-holding");
        el.querySelector(":scope > .livery-hold")?.remove();
        el.removeAttribute("aria-label");
        if (armed === el) armed = null;
        clearTimeout(disarm);
        clearTimeout(hold);
    }

    function arm(el) {
        clearTimeout(disarm);
        el.classList.remove("livery-holding");
        el.classList.add("livery-armed");
        layer(el);
        disarm = setTimeout(() => reset(el), ms("--livery-duration-armed", 3000));
    }

    document.addEventListener("click", (event) => {
        const el = dangerous(event.target);
        if (!el || el === confirmed) return;
        event.preventDefault();
        event.stopImmediatePropagation();
        if (Date.now() - confirmedAt < 800) return; // the release that ends a hold
        if (armed === el) return; // a click after a short press does nothing while armed
        reset(armed);
        armed = el;
        arm(el);
    }, true);

    function start(event) {
        const el = dangerous(event.target);
        if (!el || el !== armed) return;
        event.preventDefault();
        clearTimeout(disarm);
        layer(el); // the sectors come back full while the key is held
        el.classList.add("livery-holding");
        hold = setTimeout(() => {
            reset(el);
            confirmed = el;
            confirmedAt = Date.now();
            el.click();
            confirmed = null;
        }, ms("--livery-duration-hold", 1820));
    }

    function stop() {
        if (!armed || !armed.classList.contains("livery-holding")) return;
        clearTimeout(hold);
        arm(armed); // let go early: armed again, three fresh seconds
    }

    document.addEventListener("pointerdown", start, true);
    document.addEventListener("pointerup", stop, true);
    document.addEventListener("pointercancel", stop, true);
    document.addEventListener("keydown", (e) => {
        if ((e.key === "Enter" || e.key === " ") && !e.repeat) start(e);
        if (e.key === "Escape" && armed) {
            reset(armed);
            e.preventDefault();
            e.stopImmediatePropagation();
        }
    }, true);
    document.addEventListener("keyup", (e) => { if (e.key === "Enter" || e.key === " ") stop(); }, true);

    /* ---- start ---- */

    addEventListener("online", offline);
    addEventListener("offline", offline);
    setInterval(() => { running(); compound(); offline(); scanBetas(); updates(); calendar(); schedule(); }, 2000);
    scanBetas();
    updates();
    calendar();
    running();
    offline();
    marks();
})();
