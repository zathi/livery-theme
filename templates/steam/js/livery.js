/* livery for steam: the few behaviours css can't do alone.
   every part is switched by a css variable that an option file sets, so the
   theme settings turn them on and off. Steam re-renders often, so marks are
   re-applied from a throttled MutationObserver. nothing here changes what
   Steam does, except hold to confirm, which only delays a click. */
(() => {
    if (window.__livery) return;
    window.__livery = true;

    const root = document.documentElement;
    const css = (name) => getComputedStyle(root).getPropertyValue(name).trim();
    const on = (name) => css(name) === "on";
    const calm = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
    const ms = (name, fallback) => parseFloat(css(name)) || fallback;
    const steam = () => window.SteamUIStore || window.opener?.SteamUIStore;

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

    /* ---- light is state: the shown game is running ---- */

    function running() {
        const store = steam();
        const apps = store?.RunningApps || [];
        const path = (window.opener?.location?.pathname || location.pathname || "") + (location.hash || "");
        const shown = path.match(/library\/app\/(\d+)/)?.[1];
        const isRunning = apps.some((a) => !shown || String(a.appid ?? a.unAppID) === shown);
        root.toggleAttribute("data-livery-running", apps.length > 0 && isRunning);
    }

    /* ---- rain light: offline ---- */

    async function offline() {
        let off = !navigator.onLine;
        try {
            const mode = await window.SteamClient?.User?.GetOfflineMode?.();
            if (mode === true) off = true;
        } catch (e) { /* not available here */ }
        root.toggleAttribute("data-livery-offline", on("--livery-steam-racing") && off);
    }

    /* ---- five lights: pressing Play ---- */

    document.addEventListener("click", (event) => {
        const button = event.target.closest?.(S(".PlayBar .PlayButton"));
        if (!button || !on("--livery-steam-racing") || calm() || root.hasAttribute("data-livery-running")) return;
        const host = button.parentElement;
        if (!host || host.querySelector(".livery-lights")) return;
        host.style.position ||= "relative";
        const lights = document.createElement("div");
        lights.className = "livery-lights";
        lights.innerHTML = "<i></i><i></i><i></i><i></i><i></i>";
        host.appendChild(lights);
        const dots = [...lights.children];
        dots.forEach((dot, i) => setTimeout(() => dot.classList.add("on"), 160 * (i + 1)));
        setTimeout(() => lights.remove(), 160 * 5 + 500);
    }, true);

    /* ---- marks that follow what Steam renders ---- */

    function marks() {
        const racing = on("--livery-steam-racing");

        // purple: rare achievements
        document.querySelectorAll(S(".AchievementListItemBase, .AchievementCarouselItem, .SortableUserAchievement")).forEach((el) => {
            if (el.children.length > 12) return;
            const m = el.textContent.match(/(\d+(?:[.,]\d+)?)\s?%/);
            const rare = racing && m && parseFloat(m[1].replace(",", ".")) <= 5;
            el.toggleAttribute("data-livery-purple", !!rare && !el.querySelector("[data-livery-purple]"));
        });

        // position lights: what waits in each downloads section
        document.querySelectorAll(S(".DownloadsPage .SectionTitle")).forEach((title) => {
            const section = title.parentElement?.parentElement || title.parentElement;
            const items = section ? section.querySelectorAll(S(".SectionItem")) : [];
            const waiting = [...items].filter((i) => !i.querySelector(S(".PlayButtonContainer"))).length;
            const show = racing && waiting > 0;
            title.toggleAttribute("data-livery-queue", show);
            title.style.setProperty("--livery-queue", String(Math.min(waiting, 3)));
        });

        // knockout: games that are not installed, below a thin red line
        let previous = false;
        const uninstalled = S(".Uninstalled");
        document.querySelectorAll(S(".GameListEntryContainer")).forEach((entry) => {
            const out = racing && !!entry.parentElement?.matches(uninstalled);
            entry.classList.toggle("livery-knockout", out);
            entry.classList.toggle("livery-knockout-first", out && !previous);
            previous = out;
        });
    }

    let queued = false;
    new MutationObserver(() => {
        if (queued) return;
        queued = true;
        requestAnimationFrame(() => { queued = false; marks(); });
    }).observe(document.documentElement, { childList: true, subtree: true });

    /* ---- hold to confirm: arm, then hold 1.82 s ---- */

    const DANGER = /^(uninstall|delete|remove|desinstalar|excluir|apagar|remover)\b/i;
    const HOLD = { en: "hold to ", pt: "segure para " };
    let armed = null;
    let disarm = 0;
    let hold = 0;
    let confirmed = null;
    let confirmedAt = 0;

    function label(button) {
        const text = button.textContent.trim();
        const lang = /^(desinstalar|excluir|apagar|remover)/i.test(text) ? "pt" : "en";
        return HOLD[lang] + text.toLowerCase();
    }

    function reset(button) {
        if (!button) return;
        button.classList.remove("livery-armed", "livery-holding");
        if (button.dataset.liveryLabel) {
            button.innerHTML = button.dataset.liveryLabel;
            delete button.dataset.liveryLabel;
        }
        if (armed === button) armed = null;
        clearTimeout(disarm);
        clearTimeout(hold);
    }

    function dangerous(target) {
        const button = target.closest?.(".DialogButton, button");
        if (!button || !on("--livery-steam-hold")) return null;
        return DANGER.test(button.textContent.trim()) ? button : null;
    }

    document.addEventListener("click", (event) => {
        const button = dangerous(event.target);
        if (!button || button === confirmed) return;
        event.preventDefault();
        event.stopImmediatePropagation();
        if (Date.now() - confirmedAt < 800) return; // the release that ends a hold
        if (armed === button) return; // a click after a short press does nothing while armed
        reset(armed);
        armed = button;
        button.dataset.liveryLabel = button.innerHTML;
        button.innerHTML = `<span class="livery-hold-label">${label(button)}</span>`;
        button.classList.add("livery-armed");
        disarm = setTimeout(() => reset(button), ms("--livery-duration-armed", 3000));
    }, true);

    function start(event) {
        const button = dangerous(event.target);
        if (!button || button !== armed) return;
        event.preventDefault();
        clearTimeout(disarm);
        button.classList.add("livery-holding");
        hold = setTimeout(() => {
            reset(button);
            confirmed = button;
            confirmedAt = Date.now();
            button.click();
            confirmed = null;
        }, ms("--livery-duration-hold", 1820));
    }

    function stop() {
        if (!armed || !armed.classList.contains("livery-holding")) return;
        clearTimeout(hold);
        armed.classList.remove("livery-holding");
        const button = armed;
        disarm = setTimeout(() => reset(button), ms("--livery-duration-armed", 3000));
    }

    document.addEventListener("pointerdown", start, true);
    document.addEventListener("pointerup", stop, true);
    document.addEventListener("pointercancel", stop, true);
    document.addEventListener("keydown", (e) => { if ((e.key === "Enter" || e.key === " ") && !e.repeat) start(e); }, true);
    document.addEventListener("keyup", (e) => { if (e.key === "Enter" || e.key === " ") stop(); }, true);
    document.addEventListener("keydown", (e) => { if (e.key === "Escape") reset(armed); }, true);

    /* ---- start ---- */

    addEventListener("online", offline);
    addEventListener("offline", offline);
    setInterval(() => { running(); offline(); }, 2000);
    running();
    offline();
    marks();
})();
