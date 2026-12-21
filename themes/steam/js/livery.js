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

    /* the client's language, from the address Steam opened the window with */
    const language = () => {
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

    /* ---- rain light: offline ---- */

    async function offline() {
        let off = !navigator.onLine;
        try {
            const mode = await window.SteamClient?.User?.GetOfflineMode?.();
            if (mode === true) off = true;
        } catch (e) { /* not available here */ }
        root.toggleAttribute("data-livery-offline", racing() && off);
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
            const section = title.parentElement?.parentElement || title.parentElement;
            const items = section ? section.querySelectorAll(S(".SectionItem")) : [];
            const waiting = [...items].filter((i) => !i.querySelector(S(".PlayButtonContainer"))).length;
            title.toggleAttribute("data-livery-queue", show && waiting > 0);
            title.style.setProperty("--livery-queue", String(Math.min(waiting, 3)));
        });

        // knockout: games that are not installed, below a thin red line.
        // garage 56: a game on a beta branch carries a small chip by its name
        let previous = false;
        const uninstalled = S(".Uninstalled");
        document.querySelectorAll(S(".GameListEntryContainer")).forEach((entry) => {
            const out = show && !!entry.parentElement?.matches(uninstalled);
            entry.classList.toggle("livery-knockout", out);
            entry.classList.toggle("livery-knockout-first", out && !previous);
            previous = out;
            const name = entry.querySelector(":scope > span:last-of-type");
            if (name) name.toggleAttribute("data-livery-beta", show && betas.has(name.textContent.trim()));
        });

        // the game page: garage 56 by the play bar's stats, personal best by last played
        const id = shownApp();
        const onTheBeta = show && onBeta(id);
        document.querySelectorAll(S(".AppDetailsMain .PlayBar .StatusAndStats")).forEach((el) => {
            el.toggleAttribute("data-livery-beta", onTheBeta);
        });
        const pb = show && !!id && best(id);
        document.querySelectorAll(S(".AppDetailsMain .PlayBar .LastPlayed") + ":not(" + S(".SuperimposedGridItems") + ")").forEach((el) => {
            el.toggleAttribute("data-livery-best", pb);
        });
    }

    let queued = false;
    const schedule = () => {
        if (queued) return;
        queued = true;
        requestAnimationFrame(() => { queued = false; marks(); });
    };
    new MutationObserver(schedule).observe(document.documentElement, { childList: true, subtree: true });

    /* ---- hold to confirm: arm, then hold 1.82 s ----
       the first press arms: the label says "hold to uninstall" and three
       sectors drain, one a second, then it disarms. press and hold fills the
       key; letting go early cancels, Esc disarms. only a full hold lets the
       original click through. Steam's own text is never touched: the label is
       a layer of ours over it, removed when the key disarms */

    /* only the key that commits asks for the hold: a destructive button
       inside Steam's own confirmation dialog. a menu item that only opens
       that dialog is a plain click, so nothing asks twice */
    const DANGER_BUTTON = /^(uninstall|delete|remove|desinstalar|excluir|apagar|remover)\b/i;
    const HOLD = { en: "hold to ", pt: "segure para " };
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
        if (!button || !DANGER_BUTTON.test(own(button))) return null;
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
        return HOLD[lang] + verb;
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
    setInterval(() => { running(); offline(); scanBetas(); schedule(); }, 2000);
    scanBetas();
    running();
    offline();
    marks();
})();
