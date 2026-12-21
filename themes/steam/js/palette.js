/* livery for steam: the palette.
   Most of Steam's client CSS paints with literal colours, not variables, so
   pointing the ramps at livery (base.css) leaves most of the window in Steam's
   blue-grey. This reads Steam's own stylesheets once they load and writes a
   recoloured copy of every rule that sets a colour, right after the sheet it
   comes from, with the same selectors. Hashed class names never appear here,
   so it follows Steam's updates by itself.

   each colour becomes a livery token by what it does:
   - backgrounds by Steam's own lightness scale: panel, ground, group, control,
     hover, then chalk for the light ones
   - text and icons by lightness: primary, body, secondary, tertiary, disabled
   - lines: subtle, default
   - colour is a flag: reds are critical, yellows and oranges caution, greens
     ok, and Steam's blue, which marks selection and focus, becomes neutral
     ground for fills and purple for rings and underlines
   client.css then does the parts by hand, with !important, on top of this. */
(() => {
    if (window.__liveryPalette) return;
    window.__liveryPalette = true;
    // the client's own windows, and Valve's store and community pages. other
    // sites opened in Steam's browser keep their colours
    const STEAM = /^(steamloopback\.host|store\.steampowered\.com|steamcommunity\.com|help\.steampowered\.com|checkout\.steampowered\.com)$/;
    if (/^https?:$/.test(location.protocol) && !STEAM.test(location.hostname)) return;

    const V = (name) => `var(--livery-${name})`;
    const mix = (token, alpha) => alpha >= 0.995 ? V(token) : `color-mix(in srgb, ${V(token)} ${Math.round(alpha * 1000) / 10}%, transparent)`;

    const NAMED = { white: [255, 255, 255, 1], black: [0, 0, 0, 1] };

    function parse(text) {
        const t = text.toLowerCase();
        if (NAMED[t]) return NAMED[t];
        let m = t.match(/^rgba?\(\s*([\d.]+)[,\s]+([\d.]+)[,\s]+([\d.]+)(?:\s*[,/]\s*([\d.]+%?))?\s*\)$/);
        if (m) {
            let a = m[4] === undefined ? 1 : m[4].endsWith("%") ? parseFloat(m[4]) / 100 : parseFloat(m[4]);
            return [+m[1], +m[2], +m[3], a];
        }
        m = t.match(/^#([0-9a-f]{3,8})$/);
        if (m) {
            let h = m[1];
            if (h.length === 3 || h.length === 4) h = [...h].map((c) => c + c).join("");
            if (h.length !== 6 && h.length !== 8) return null;
            const n = (i) => parseInt(h.slice(i, i + 2), 16);
            return [n(0), n(2), n(4), h.length === 8 ? n(6) / 255 : 1];
        }
        return null;
    }

    const lin = (c) => { c /= 255; return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4; };
    const luminance = (r, g, b) => 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b);

    function hue(r, g, b) {
        const max = Math.max(r, g, b), min = Math.min(r, g, b), d = max - min;
        if (!d) return 0;
        let h = max === r ? ((g - b) / d) % 6 : max === g ? (b - r) / d + 2 : (r - g) / d + 4;
        h *= 60;
        return h < 0 ? h + 360 : h;
    }

    /* Steam's neutrals lean blue (#171a21, #23262e, #3d4450, #8b929a); they
       still count as grey. so does its old navy (#1b2838, #2a475e) */
    function family(r, g, b) {
        const max = Math.max(r, g, b), min = Math.min(r, g, b);
        const chroma = (max - min) / 255;
        const h = hue(r, g, b);
        const l = (max + min) / 510;
        if (chroma < 0.13) return "grey";
        if (h >= 190 && h <= 235 && l < 0.3 && chroma < 0.3) return "grey";
        if (h < 15 || h >= 335) return "red";
        if (h < 65) return "yellow";
        if (h < 170) return "green";
        if (h < 255) return "blue";
        return "purple";
    }

    function grey(role, y, a) {
        if (role === "bg") {
            const t = y < 0.004 ? "bg-panel" : y < 0.009 ? "bg-ground" : y < 0.016 ? "bg-group"
                : y < 0.03 ? "bg-control" : y < 0.09 ? "bg-hover" : y < 0.25 ? "text-disabled"
                : y < 0.55 ? "text-tertiary" : "bg-inverse";
            return mix(t, a);
        }
        if (role === "line") {
            const t = y < 0.03 ? "line-subtle" : y < 0.12 ? "line-default" : y < 0.4 ? "text-disabled" : "text-tertiary";
            return mix(t, a);
        }
        const t = y > 0.9 ? "text-primary" : y > 0.55 ? "text-body" : y > 0.35 ? "text-secondary"
            : y > 0.15 ? "text-tertiary" : y > 0.03 ? "text-disabled" : "text-inverse";
        return mix(t, a);
    }

    function map(text, role) {
        const c = parse(text);
        if (!c) return null;
        const [r, g, b, a] = c;
        if (a === 0) return "transparent";
        const fam = family(r, g, b);
        const y = luminance(r, g, b);

        if (role === "shadow" || role === "glow") {
            // dark shadows and white highlights stay; Steam's blue-grey bevels become hairlines
            if (fam === "grey" && (y < 0.004 || r + g + b === 765)) return null;
            if (role === "glow") return fam === "grey" ? null : "transparent"; // coloured text glows go
            role = "line";
        }

        if (fam === "grey") {
            // pure black stays black (video, scrims, shadows)
            if (r + g + b === 0) return null;
            // white veils are a lift of the text colour, so they turn dark on light
            if (r + g + b === 765 && a < 1) return mix("text-primary", a);
            return grey(role, y, a);
        }

        const dark = y < 0.06;
        switch (fam) {
            case "red":
                if (role === "fg") return mix("text-danger", a);
                if (role === "bg") return mix(dark ? "bg-danger" : "signal-critical", a);
                return mix("signal-critical", a);
            case "yellow":
                if (role === "bg" && dark) return mix("bg-hover", a);
                return mix("signal-caution", a);
            case "green":
                if (role === "fg") return mix("signal-ok", a);
                if (role === "bg") return mix("bg-hover", a);
                return mix("signal-ok", a);
            case "purple":
                return mix("signal-select", a);
            default: // blue: Steam's accent, used for selection, focus and links
                if (role === "fg") return mix("text-primary", a);
                if (role === "bg") return mix("bg-hover", a);
                return mix("signal-select", a);
        }
    }

    const COLOUR = /rgba?\([^)]*\)|#[0-9a-fA-F]{3,8}\b|\b(?:white|black)\b/g;

    function role(prop) {
        if (prop.startsWith("--")) {
            if (/text|fg|font|icon|label|title/i.test(prop)) return "fg";
            if (/border|line|outline|ring|stroke|divider/i.test(prop)) return "line";
            if (/shadow|glow/i.test(prop)) return "shadow";
            return "bg";
        }
        if (prop === "background-color" || prop === "background-image") return "bg";
        if (prop === "color" || prop === "fill" || prop === "stroke" || prop === "caret-color" || prop === "stop-color"
            || prop === "text-decoration-color" || prop === "-webkit-text-fill-color" || prop === "accent-color") return "fg";
        if (/^border(-(top|right|bottom|left|block|inline)(-(start|end))?)?-color$/.test(prop) || prop === "outline-color" || prop === "column-rule-color") return "line";
        if (prop === "box-shadow") return "shadow";
        if (prop === "text-shadow") return "glow";
        return null;
    }

    /* livery's type scale in the client: mono label 11, caption 12, body 13,
       title 14, section 18. Steam's pixel sizes go to the nearest step;
       display sizes (22 px and up) stay as they are */
    const TYPE = !/^https?:$/.test(location.protocol);
    function scale(value) {
        const m = value.match(/^(\d+(?:\.\d+)?)px$/);
        if (!m) return value;
        const px = parseFloat(m[1]);
        const step = px < 11.5 ? 11 : px < 12.5 ? 12 : px < 13.5 ? 13 : px < 16.5 ? 14 : px < 22 ? 18 : px;
        return step === px ? value : step + "px";
    }

    // a fetched copy resolves url() against the page, not the sheet: put the
    // sheet's address back on any image that comes along with a colour
    let base = null;
    const rebase = (value) => base && value.includes("url(")
        ? value.replace(/url\((["']?)([^"')]+)\1\)/g, (m, q, u) => /^(data:|[a-z]+:|\/\/)/i.test(u) ? m : `url("${new URL(u, base).href}")`)
        : value;

    // Steam marks the focused row of a list or the focused field with a white
    // fill and dark text. in livery a focused row is lifted ground, text light
    let focus = false;
    const unwhite = (value) => !focus ? value
        : value.replace("var(--livery-bg-inverse)", "var(--livery-bg-hover)").replace("var(--livery-text-inverse)", "var(--livery-text-primary)");

    function recolour(style, all) {
        const out = [];
        let changed = false;
        for (let i = 0; i < style.length; i++) {
            const prop = style[i];
            const value = style.getPropertyValue(prop);
            const important = style.getPropertyPriority(prop) ? " !important" : "";
            const r = role(prop);
            let next = value;
            if (prop === "font-size" && TYPE) next = scale(value);
            if (r && /rgb|#|white|black/i.test(value)) {
                next = unwhite(value.replace(COLOUR, (m) => map(m, r) ?? m));
            }
            if (next !== value) {
                changed = true;
                out.push(`${prop}: ${rebase(next)}${important}`);
            } else if (all) {
                out.push(`${prop}: ${rebase(value)}${important}`);
            }
        }
        return changed ? out.join("; ") : "";
    }

    /* car number: every move Steam makes takes 330 ms on livery's curve.
       a transition of up to 1.2 s gets livery's length and easing; steps
       and longer ones stay Steam's. written apart, so the racing details
       switch can take it away, and only where motion is welcome */
    const CLIENT = !/^https?:$/.test(location.protocol);
    const EASE = "cubic-bezier(0.2, 0.9, 0.1, 1)";
    const seconds = (t) => t.endsWith("ms") ? parseFloat(t) / 1000 : parseFloat(t);
    function motion(style) {
        const duration = style.getPropertyValue("transition-duration");
        if (!duration || !CLIENT) return "";
        const times = duration.split(",").map((t) => t.trim());
        if (!times.some((t) => seconds(t) > 0 && seconds(t) <= 1.2)) return "";
        const next = times.map((t) => seconds(t) > 0 && seconds(t) <= 1.2 ? "330ms" : t).join(", ");
        const easing = (style.getPropertyValue("transition-timing-function") || "ease").split(/,(?![^(]*\))/)
            .map((e) => /steps|step-/.test(e) ? e.trim() : EASE).join(", ");
        return `transition-duration: ${next} !important; transition-timing-function: ${easing} !important`;
    }

    let moves = "";
    function rules(list) {
        let css = "";
        for (const rule of list) {
            if (rule.type === CSSRule.STYLE_RULE) {
                const move = motion(rule.style);
                if (move) moves += `${rule.selectorText} { ${move} }\n`;
                focus = /focus/i.test(rule.selectorText);
                const body = recolour(rule.style, false);
                focus = false;
                if (body) css += `${rule.selectorText} { ${body} }\n`;
            } else if (rule.type === CSSRule.MEDIA_RULE || rule.type === CSSRule.SUPPORTS_RULE) {
                const inner = rules(rule.cssRules);
                if (inner) css += `@${rule.type === CSSRule.MEDIA_RULE ? "media" : "supports"} ${rule.conditionText} {\n${inner}}\n`;
            } else if (rule.type === CSSRule.KEYFRAMES_RULE) {
                let changed = false;
                let frames = "";
                for (const frame of rule.cssRules) {
                    const body = recolour(frame.style, true);
                    if (body) { changed = true; frames += `${frame.keyText} { ${body} }\n`; }
                    else frames += `${frame.cssText}\n`;
                }
                if (changed) css += `@keyframes ${rule.name} {\n${frames}}\n`;
            }
        }
        return css;
    }

    // every window loads the same sheets: the work is done once and shared
    const top = (() => { try { return window.opener?.__liveryPaletteCache ? window.opener : window; } catch (e) { return window; } })();
    const cache = top.__liveryPaletteCache ||= new Map();
    const done = new WeakSet();

    function translate(node) {
        if (done.has(node) || node.dataset?.livery) return;
        const sheet = node.sheet;
        if (!sheet) return;
        done.add(node);
        const key = node.href || (node.textContent.length + ":" + node.textContent.slice(0, 400));
        let css = cache.get(key);
        if (css === undefined) {
            let list = null;
            try { list = sheet.cssRules; } catch (e) { /* another origin */ }
            if (!list) {
                // a sheet from Valve's CDN can't be read across origins, but the
                // page's own host serves the same file. theme files are skipped
                if (!node.href || !/steamstatic\.com$/.test(new URL(node.href).hostname)) { cache.set(key, null); return; }
                const url = new URL(node.href);
                fetch(location.origin + url.pathname + url.search, { credentials: "omit" })
                    .then((r) => r.ok ? r : fetch(node.href, { mode: "cors", credentials: "omit" }))
                    .then((r) => r.ok ? r.text() : Promise.reject())
                    .then((text) => {
                        const copy = new CSSStyleSheet();
                        copy.replaceSync(text);
                        base = node.href;
                        try { moves = ""; cache.set(key, { css: rules(copy.cssRules), moves }); } finally { base = null; }
                        done.delete(node);
                        translate(node);
                    })
                    .catch(() => cache.set(key, null));
                return;
            }
            moves = "";
            css = { css: rules(list), moves };
            if (cache.size > 400) cache.clear();
            cache.set(key, css);
        }
        if (!css || (!css.css && !css.moves)) return;
        let after = node;
        if (css.css) {
            const style = node.ownerDocument.createElement("style");
            style.dataset.livery = "palette";
            style.textContent = css.css;
            after.after(style);
            after = style;
        }
        if (css.moves) {
            const style = node.ownerDocument.createElement("style");
            style.dataset.livery = "motion";
            style.textContent = `@media (prefers-reduced-motion: no-preference) {\n${css.moves}}\n`;
            style.disabled = !racing();
            after.after(style);
        }
    }

    const racing = () => getComputedStyle(document.documentElement).getPropertyValue("--livery-steam-motion").trim() === "on";
    setInterval(() => {
        const on = racing();
        for (const style of document.querySelectorAll('style[data-livery="motion"]')) if (style.disabled === on) style.disabled = !on;
    }, 2000);

    function scan() {
        for (const node of document.querySelectorAll('link[rel="stylesheet"], style')) {
            if (node.dataset?.livery) continue;
            if (node.sheet) translate(node);
            else if (node.tagName === "LINK") node.addEventListener("load", () => translate(node), { once: true });
        }
    }

    // Steam adds a sheet for each part of the client it loads, in head
    let queued = false;
    const watch = new MutationObserver(() => {
        if (queued) return;
        queued = true;
        queueMicrotask(() => { queued = false; scan(); });
    });
    watch.observe(document.head || document.documentElement, { childList: true });
    if (document.body) watch.observe(document.body, { childList: true });

    scan();
})();

/* livery for steam: text on light keys.
   A primary key is chalk, and its label is asphalt. Steam paints some keys
   (the store's cart and checkout, some dialogs) with a light fill and white
   text, and the palette turns both into chalk. This finds any control whose
   fill is light and whose label is light too, and gives it the dark label of
   livery's primary key. */
(() => {
    if (window.__liveryOnLight) return;
    window.__liveryOnLight = true;
    const STEAM = /^(steamloopback\.host|store\.steampowered\.com|steamcommunity\.com|help\.steampowered\.com|checkout\.steampowered\.com)$/;
    if (/^https?:$/.test(location.protocol) && !STEAM.test(location.hostname)) return;

    const style = document.createElement("style");
    style.dataset.livery = "on-light";
    // repeated class: outranks Steam's own a:hover and id-scoped label rules
    style.textContent = `:root .livery-on-light.livery-on-light.livery-on-light,
:root .livery-on-light.livery-on-light.livery-on-light * {
    color: var(--livery-button-primary-text) !important;
    -webkit-text-fill-color: var(--livery-button-primary-text) !important;
    text-shadow: none !important;
}
.livery-on-light svg, .livery-on-light svg * { fill: currentColor !important; }
.livery-on-light svg [stroke]:not([stroke="none"]) { stroke: currentColor !important; }\n`;
    (document.head || document.documentElement).appendChild(style);

    // computed colours come back as rgb(), rgba() or color(srgb r g b / a)
    function rgb(text) {
        let m = text.match(/^rgba?\(\s*([\d.]+)[,\s]+([\d.]+)[,\s]+([\d.]+)(?:\s*[,/]\s*([\d.]+))?/);
        if (m) return [+m[1] / 255, +m[2] / 255, +m[3] / 255, m[4] === undefined ? 1 : +m[4]];
        m = text.match(/^color\(srgb\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)(?:\s*\/\s*([\d.]+))?/);
        if (m) return [+m[1], +m[2], +m[3], m[4] === undefined ? 1 : +m[4]];
        return null;
    }
    const lin = (c) => c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
    const lum = ([r, g, b]) => 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b);

    // the store's new pages build their keys from links with hashed classes
    const CONTROLS = 'button, a, input[type="submit"], input[type="button"], [role="button"], [class*="button" i], [class*="btn" i]';

    function check(el) {
        const cs = getComputedStyle(el);
        // a masked icon paints its glyph with its own fill: it is not a key
        const masked = (cs.webkitMaskImage || "none") !== "none" || (cs.maskImage || "none") !== "none";
        const bg = rgb(cs.backgroundColor);
        if (masked || !bg || bg[3] < 0.6 || lum(bg) < 0.5) {
            el.classList.remove("livery-on-light");
            return;
        }
        if (el.classList.contains("livery-on-light")) return;
        const fg = rgb(cs.color);
        // contrast below 3:1 against the fill: the label is lost
        if (fg && (lum(bg) + 0.05) / (lum(fg) + 0.05) < 3) el.classList.add("livery-on-light");
    }

    let queued = false;
    function sweep() {
        queued = false;
        if (!document.body) return;
        for (const el of document.body.querySelectorAll(CONTROLS)) check(el);
    }
    const later = () => { if (!queued) { queued = true; setTimeout(sweep, 250); } };
    new MutationObserver(later).observe(document.documentElement, { subtree: true, childList: true });
    // hover can turn a key light: check the one under the pointer
    // and again once a fill transition has settled
    document.addEventListener("pointerover", (e) => { const el = e.target.closest?.(CONTROLS); if (el) { check(el); setTimeout(() => check(el), 350); } }, true);
    document.addEventListener("pointerout", (e) => { const el = e.target.closest?.(CONTROLS); if (el) { requestAnimationFrame(() => check(el)); setTimeout(() => check(el), 350); } }, true);
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", later, { once: true }); else later();
})();
