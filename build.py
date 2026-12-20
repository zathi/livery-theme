#!/usr/bin/env python3
"""livery-theme build.

Reads livery's tokens (palette/livery.json, a copy of livery's dist/livery.json),
derives the few colours apps need that livery does not name (terminal colours),
and writes one theme per app and variant into themes/.

No dependencies. Run: python3 build.py
"""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent
OUT = ROOT / "themes"
TOKENS = json.loads((ROOT / "palette" / "livery.json").read_text())

VARIANTS = ["dark", "light", "high-contrast", "night", "oled"]
TITLE = {"dark": "Dark", "light": "Light", "high-contrast": "High Contrast",
         "night": "Night", "oled": "OLED"}


# colour helpers -----------------------------------------------------------

def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def hexc(c):
    return "#" + "".join(f"{max(0, min(255, round(v))):02X}" for v in c)


def mix(a, b, t):
    """t = share of b."""
    a, b = rgb(a), rgb(b)
    return hexc([x + (y - x) * t for x, y in zip(a, b)])


def alpha(h, a):
    return h.upper() + f"{round(a * 255):02X}"


def rgba_to_hex(v):
    m = re.match(r"rgba\((\d+),\s*(\d+),\s*(\d+),\s*([\d.]+)\)", v)
    if not m:
        return v
    r, g, b, a = m.groups()
    return alpha(hexc((int(r), int(g), int(b))), float(a))


def luminance(h):
    def ch(c):
        c /= 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(c) for c in rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


# palette ----------------------------------------------------------------

def palette(v):
    t = dict(TOKENS["themes"][v])
    t["line.hairline"] = rgba_to_hex(t["line.hairline"])
    p = {k: t[k] for k in t}
    p["variant"] = v
    p["is_light"] = v == "light"
    hc = TOKENS["themes"]["high-contrast"]

    # cyan is the one terminal colour livery has no flag for: halfway between ok and ask
    p["derived.cyan"] = mix(t["signal.ok"], t["signal.ask"], 0.5)

    normal = {
        "red": t["signal.critical"], "green": t["signal.ok"],
        "yellow": t["signal.caution"], "blue": t["signal.ask"],
        "magenta": t["signal.select"], "cyan": p["derived.cyan"],
    }
    if v in ("dark", "oled"):
        # bright = livery's own high contrast flags
        bright = {"red": hc["signal.critical"], "green": hc["signal.ok"],
                  "yellow": hc["signal.caution"], "blue": hc["signal.ask"],
                  "magenta": hc["signal.select"],
                  "cyan": mix(hc["signal.ok"], hc["signal.ask"], 0.5)}
    elif v == "light":
        bright = {k: mix(c, "#000000", 0.2) for k, c in normal.items()}
    else:
        bright = {k: mix(c, t["text.primary"], 0.3) for k, c in normal.items()}

    if p["is_light"]:
        black, bblack = t["text.body"], t["text.tertiary"]
        white, bwhite = t["bg.control"], t["bg.float"]
    else:
        black, bblack = t["bg.control"], t["data.3"] if v != "night" else t["text.tertiary"]
        white, bwhite = t["text.body"], t["text.primary"]

    ansi = [black] + [normal[k] for k in ("red", "green", "yellow", "blue", "magenta", "cyan")] + [white]
    ansi += [bblack] + [bright[k] for k in ("red", "green", "yellow", "blue", "magenta", "cyan")] + [bwhite]
    p["ansi"] = ansi
    p["selection"] = alpha(t["signal.select"], 0.28)
    return p


# syntax: "quiet". code is neutral, colour only for things that are a signal ----

def syntax(p):
    strong, body = p["text.primary"], p["text.body"]
    soft, faint = p["text.secondary"], p["text.tertiary"]
    return {
        "keyword": (strong, None, 600),
        "function": (strong, None, None),
        "type": (strong, None, None),
        "constructor": (strong, None, None),
        "tag": (strong, None, None),
        "title": (strong, None, 600),
        "emphasis.strong": (strong, None, 700),
        "emphasis": (body, "italic", None),
        "variable": (body, None, None),
        "property": (body, None, None),
        "namespace": (body, None, None),
        "label": (body, None, None),
        "enum": (strong, None, None),
        "variant": (body, None, None),
        "selector": (strong, None, None),
        "selector.pseudo": (soft, None, None),
        "primary": (body, None, None),
        "variable.parameter": (body, "italic", None),
        "variable.special": (strong, "italic", None),
        "string": (soft, None, None),
        "string.escape": (strong, None, None),
        "string.regex": (soft, None, None),
        "string.special": (soft, None, None),
        "string.special.symbol": (soft, None, None),
        "text.literal": (soft, None, None),
        "number": (soft, None, None),
        "boolean": (soft, None, None),
        "constant": (soft, None, None),
        "attribute": (soft, None, None),
        "preproc": (soft, None, None),
        "embedded": (body, None, None),
        "comment": (faint, "italic", None),
        "comment.doc": (faint, "italic", None),
        "operator": (faint, None, None),
        "punctuation": (faint, None, None),
        "punctuation.bracket": (faint, None, None),
        "punctuation.delimiter": (faint, None, None),
        "punctuation.list_marker": (faint, None, None),
        "punctuation.markup": (faint, None, None),
        "punctuation.special": (faint, None, None),
        "link_text": (p["signal.ask"], None, None),
        "link_uri": (p["signal.ask"], None, None),
        "hint": (faint, "italic", None),
        "predictive": (faint, "italic", None),
        "diff.plus": (p["signal.ok"], None, None),
        "diff.minus": (p["signal.critical"], None, None),
    } | tints(p)


# how much colour code gets. "muted" is the published one (chosen 2026-12-20):
# a faint hue for context, far from the strength of a flag.
#   quiet = neutrals only, muted = faint tints, full = catppuccin-like
SYNTAX = "muted"


def tints(p):
    if SYNTAX == "quiet":
        return {}
    if SYNTAX == "full":
        return {"keyword": (p["signal.select"], None, 600), "string": (p["signal.ok"], None, None),
                "number": (p["signal.night"], None, None), "boolean": (p["signal.night"], None, None),
                "constant": (p["signal.night"], None, None), "function": (p["signal.ask"], None, None),
                "type": (p["signal.caution"], None, None), "enum": (p["signal.caution"], None, None),
                "property": (p["derived.cyan"], None, None)}
    t = lambda k, a: mix(p["text.body"], p[k], a)
    string, number = t("signal.ok", 0.35), t("signal.night", 0.45)
    function, kind = t("signal.ask", 0.40), t("signal.select", 0.35)
    return {"string": (string, None, None), "string.special": (string, None, None),
            "string.special.symbol": (string, None, None), "text.literal": (string, None, None),
            "number": (number, None, None), "boolean": (number, None, None),
            "constant": (number, None, None),
            "function": (function, None, None),
            "type": (kind, None, None), "enum": (kind, None, None), "constructor": (kind, None, None)}


def write(path, text):
    path = OUT / path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


HEADER = "livery {v} theme for {app}. generated by livery-theme, do not edit by hand"


# zed ----------------------------------------------------------------------

def zed_theme(p):
    a = lambda c, x: alpha(c, x)
    hx = lambda c: c if len(c) == 9 else c + "FF"
    s = {
        "background.appearance": "opaque",
        "border": p["line.default"], "border.variant": p["line.subtle"],
        "border.focused": p["signal.select"], "border.selected": p["signal.select"],
        "border.transparent": "#00000000", "border.disabled": p["line.subtle"],
        "elevated_surface.background": p["bg.float"] if not p["is_light"] else p["bg.float"],
        "surface.background": p["bg.panel"], "background": p["bg.ground"],
        "element.background": p["bg.control"], "element.hover": p["bg.hover"],
        "element.active": p["bg.hover"], "element.selected": p["bg.hover"],
        "element.disabled": p["bg.group"], "drop_target.background": a(p["signal.select"], 0.12),
        "ghost_element.background": "#00000000", "ghost_element.hover": p["bg.hover"],
        "ghost_element.active": p["bg.hover"], "ghost_element.selected": p["bg.hover"],
        "ghost_element.disabled": "#00000000",
        "text": p["text.primary"], "text.muted": p["text.secondary"],
        "text.placeholder": p["text.tertiary"], "text.disabled": p["text.disabled"],
        "text.accent": p["signal.select"],
        "icon": p["text.body"], "icon.muted": p["text.tertiary"], "icon.disabled": p["text.disabled"],
        "icon.placeholder": p["text.tertiary"], "icon.accent": p["signal.select"],
        "status_bar.background": p["bg.panel"], "title_bar.background": p["bg.panel"],
        "title_bar.inactive_background": p["bg.panel"], "toolbar.background": p["bg.ground"],
        "tab_bar.background": p["bg.panel"], "tab.inactive_background": p["bg.panel"],
        "tab.active_background": p["bg.ground"],
        "search.match_background": a(p["signal.caution"], 0.22),
        "search.active_match_background": a(p["signal.caution"], 0.4),
        "panel.background": p["bg.panel"], "panel.focused_border": p["signal.select"],
        "pane.focused_border": p["signal.select"],
        "scrollbar.thumb.background": a(p["text.primary"], 0.14),
        "scrollbar.thumb.hover_background": a(p["text.primary"], 0.24),
        "scrollbar.thumb.border": "#00000000", "scrollbar.track.background": "#00000000",
        "scrollbar.track.border": "#00000000",
        "editor.foreground": p["text.body"], "editor.background": p["bg.ground"],
        "editor.gutter.background": p["bg.ground"], "editor.subheader.background": p["bg.panel"],
        "editor.active_line.background": a(p["text.primary"], 0.04),
        "editor.highlighted_line.background": a(p["text.primary"], 0.06),
        "editor.line_number": p["text.disabled"] if not p["is_light"] else p["line.default"],
        "editor.active_line_number": p["text.primary"],
        "editor.hover_line_number": p["text.secondary"],
        "editor.invisible": p["line.default"], "editor.wrap_guide": p["line.subtle"],
        "editor.active_wrap_guide": p["line.default"],
        "editor.document_highlight.read_background": a(p["text.primary"], 0.08),
        "editor.document_highlight.write_background": a(p["text.primary"], 0.14),
        "terminal.background": p["bg.ground"], "terminal.foreground": p["text.body"],
        "terminal.bright_foreground": p["text.primary"], "terminal.dim_foreground": p["text.tertiary"],
        "link_text.hover": p["signal.ask"],
    }
    names = ["black", "red", "green", "yellow", "blue", "magenta", "cyan", "white"]
    for i, n in enumerate(names):
        s[f"terminal.ansi.{n}"] = p["ansi"][i]
        s[f"terminal.ansi.bright_{n}"] = p["ansi"][i + 8]
        s[f"terminal.ansi.dim_{n}"] = mix(p["ansi"][i], p["bg.ground"], 0.35)
    flags = {
        "error": p["signal.critical"], "warning": p["signal.caution"], "success": p["signal.ok"],
        "info": p["signal.ask"], "hint": p["text.tertiary"],
        "created": p["signal.ok"], "deleted": p["signal.critical"], "modified": p["signal.caution"],
        "renamed": p["signal.ask"], "conflict": p["signal.critical"],
        "hidden": p["text.disabled"], "ignored": p["text.disabled"],
        "predictive": p["text.tertiary"], "unreachable": p["text.disabled"],
    }
    for k, c in flags.items():
        s[k] = c
        s[f"{k}.background"] = a(c, 0.12)
        s[f"{k}.border"] = a(c, 0.4)
    s.update({
        "version_control.added": p["signal.ok"], "version_control.modified": p["signal.caution"],
        "version_control.deleted": p["signal.critical"],
        "version_control.word_added": a(p["signal.ok"], 0.25),
        "version_control.word_deleted": a(p["signal.critical"], 0.25),
        "version_control.conflict_marker.ours": a(p["signal.ok"], 0.15),
        "version_control.conflict_marker.theirs": a(p["signal.ask"], 0.15),
    })
    s = {k: hx(v) for k, v in s.items() if k != "background.appearance"} | {"background.appearance": "opaque"}
    s["players"] = [{"cursor": hx(p["signal.select"]), "background": hx(p["signal.select"]),
                     "selection": p["selection"]}] + [
        {"cursor": hx(c), "background": hx(c), "selection": alpha(c, 0.22)}
        for c in (p["signal.ask"], p["signal.ok"], p["signal.caution"], p["derived.cyan"], p["text.secondary"])
    ]
    s["syntax"] = {k: {"color": hx(c), "font_style": st, "font_weight": w}
                   for k, (c, st, w) in syntax(p).items()}
    return {"name": f"livery {p['variant']}", "appearance": "light" if p["is_light"] else "dark", "style": s}


def build_zed(ps):
    # livery.json = muted syntax (default). livery-quiet.json = neutral syntax, optional
    global SYNTAX
    for level, suffix in (("muted", ""), ("quiet", " quiet")):
        SYNTAX = level
        themes = [zed_theme(p) | {"name": f"livery {p['variant']}{suffix}"} for p in ps]
        doc = {"$schema": "https://zed.dev/schema/themes/v0.2.0.json", "name": "livery" + suffix,
               "author": "mathiasdavilaa", "themes": themes}
        write(f"zed/livery{suffix.replace(' ', '-')}.json", json.dumps(doc, indent=2) + "\n")
    SYNTAX = "muted"


# ghostty ------------------------------------------------------------------

def build_ghostty(ps):
    for p in ps:
        lines = [f"# {HEADER.format(v=p['variant'], app='ghostty')}"]
        lines += [f"palette = {i}={c.lower()}" for i, c in enumerate(p["ansi"])]
        lines += [
            f"background = {p['bg.ground'].lower()}",
            f"foreground = {p['text.body'].lower()}",
            f"cursor-color = {p['signal.select'].lower()}",
            f"cursor-text = {p['text.inverse'].lower()}",
            f"selection-background = {mix(p['signal.select'], p['bg.ground'], 0.7).lower()}",
            f"selection-foreground = {p['text.primary'].lower()}",
        ]
        write(f"ghostty/livery-{p['variant']}", "\n".join(lines) + "\n")


# gtk / libadwaita -----------------------------------------------------------

def gtk_colors(p):
    shade = "rgba(0, 0, 0, 0.36)" if not p["is_light"] else "rgba(0, 0, 0, 0.07)"
    return {
        # accent = livery's primary button (neutral). purple stays for focus and selection
        "accent_color": p["signal.select"],
        "accent_bg_color": p["button.primary.bg"], "accent_fg_color": p["button.primary.text"],
        "destructive_color": p["text.danger"], "destructive_bg_color": p["danger.fill"] if not p["is_light"] else p["signal.critical"],
        "destructive_fg_color": p["text.primary"] if not p["is_light"] else p["bg.float"],
        "success_color": p["signal.ok"], "success_bg_color": p["signal.ok"], "success_fg_color": p["text.inverse"],
        "warning_color": p["signal.caution"], "warning_bg_color": p["signal.caution"], "warning_fg_color": p["text.inverse"],
        "error_color": p["text.danger"], "error_bg_color": p["signal.critical"], "error_fg_color": p["text.inverse"] if not p["is_light"] else p["bg.float"],
        "window_bg_color": p["bg.ground"], "window_fg_color": p["text.primary"],
        "view_bg_color": p["bg.ground"], "view_fg_color": p["text.body"],
        "headerbar_bg_color": p["bg.panel"], "headerbar_fg_color": p["text.primary"],
        "headerbar_border_color": p["line.default"], "headerbar_backdrop_color": p["bg.panel"],
        "headerbar_shade_color": shade, "headerbar_darker_shade_color": shade,
        "sidebar_bg_color": p["bg.panel"], "sidebar_fg_color": p["text.primary"],
        "sidebar_backdrop_color": p["bg.panel"], "sidebar_border_color": p["line.subtle"], "sidebar_shade_color": shade,
        "secondary_sidebar_bg_color": p["bg.group"], "secondary_sidebar_fg_color": p["text.primary"],
        "secondary_sidebar_backdrop_color": p["bg.group"], "secondary_sidebar_border_color": p["line.subtle"],
        "secondary_sidebar_shade_color": shade,
        "card_bg_color": p["bg.group"], "card_fg_color": p["text.primary"], "card_shade_color": shade,
        "overview_bg_color": p["bg.panel"], "overview_fg_color": p["text.primary"],
        "thumbnail_bg_color": p["bg.control"], "thumbnail_fg_color": p["text.primary"],
        "active_toggle_bg_color": p["bg.hover"], "active_toggle_fg_color": p["text.primary"],
        "dialog_bg_color": p["bg.float"] if not p["is_light"] else p["bg.float"], "dialog_fg_color": p["text.primary"],
        "popover_bg_color": p["bg.float"], "popover_fg_color": p["text.primary"], "popover_shade_color": shade,
        "shade_color": shade, "scrollbar_outline_color": "rgba(0, 0, 0, 0.5)" if not p["is_light"] else "rgba(255, 255, 255, 0.5)",
    }


def build_gtk(ps):
    for p in ps:
        c = gtk_colors(p)
        head = f"/* {HEADER.format(v=p['variant'], app='gtk 3, gtk 4 and libadwaita')} */\n"
        defs = "".join(f"@define-color {k} {v};\n" for k, v in c.items())
        vars_ = ":root {\n" + "".join(f"  --{k.replace('_', '-')}: {v};\n" for k, v in c.items()) + "}\n"
        write(f"gtk/livery-{p['variant']}/gtk-3.0/gtk.css", head + defs)
        write(f"gtk/livery-{p['variant']}/gtk-4.0/gtk.css", head + "\n/* libadwaita < 1.6 */\n" + defs + "\n/* libadwaita 1.6+ */\n" + vars_)


# luciole -----------------------------------------------------------------

def luciole_table(p):
    return {
        "primary": p["button.primary.bg"], "on_primary": p["button.primary.text"],
        "primary_container": p["bg.hover"], "on_primary_container": p["text.primary"],
        "secondary": p["text.secondary"], "on_secondary": p["bg.ground"],
        "secondary_container": p["bg.control"], "on_secondary_container": p["text.primary"],
        "tertiary": p["signal.select"], "on_tertiary": p["text.inverse"],
        "tertiary_container": mix(p["signal.select"], p["bg.ground"], 0.75), "on_tertiary_container": p["text.primary"],
        "error": p["signal.critical"], "on_error": p["text.inverse"] if not p["is_light"] else p["bg.float"],
        "error_container": p["bg.danger"], "on_error_container": p["text.danger"],
        "surface": p["bg.ground"], "surface_container_low": p["bg.panel"],
        "surface_container": p["bg.group"], "surface_container_high": p["bg.control"],
        "surface_container_highest": p["bg.hover"],
        "on_surface": p["text.primary"], "on_surface_variant": p["text.secondary"],
        "outline_variant": p["line.default"],
        "hover": p["bg.hover"], "on_hover": p["text.primary"],
        "shadow": "#000000", "scrim": "#00000099",
    }


def build_luciole(ps):
    light = next(p for p in ps if p["is_light"])
    for p in ps:
        dark = p if not p["is_light"] else next(x for x in ps if x["variant"] == "dark")
        auto = p
        out = [f"# {HEADER.format(v=p['variant'], app='luciole')}",
               "# copy to ~/.config/luciole/colors.toml"]
        for name, src in (("colors", auto), ("dark", dark), ("light", light)):
            out.append(f"\n[{name}]")
            out += [f'{k} = "{v}"' for k, v in luciole_table(src).items()]
        write(f"luciole/livery-{p['variant']}.toml", "\n".join(out) + "\n")


# discord (system24) ----------------------------------------------------------

def build_discord(ps):
    options = (ROOT / "templates" / "discord-options.css").read_text()
    for p in ps:
        light = p["is_light"]
        tint = p["text.primary"]

        def ramp(c):
            lift = "#FFFFFF" if not light else "#000000"
            return [mix(c, lift, 0.2), c, c, mix(c, p["bg.ground"], 0.12), mix(c, p["bg.ground"], 0.24)]

        ramps = {"red": ramp(p["signal.critical"]), "green": ramp(p["signal.ok"]),
                 "blue": ramp(p["signal.ask"]), "yellow": ramp(p["signal.caution"]),
                 "purple": ramp(p["signal.select"])}
        base = "".join(f"    --{n}-{i + 1}: {c};\n" for n, r in ramps.items() for i, c in enumerate(r))
        css = f"""/**
 * @name livery {p['variant']}
 * @description livery {p['variant']} for discord, a flavor of system24 by refact0r
 * @author mathiasdavilaa
 * @version 0.1.0
 * @source https://github.com/mathiasdavilaa/livery-theme
*/

/* {HEADER.format(v=p['variant'], app='discord')} */
@import url('https://refact0r.github.io/system24/build/system24.css');

{options}
/* color options */
:root {{
    --colors: on;

    /* text */
    --text-0: {p['text.inverse']}; /* text on coloured elements */
    --text-1: {p['text.primary']};
    --text-2: {p['text.primary']}; /* headings */
    --text-3: {p['text.body']}; /* normal text */
    --text-4: {p['text.secondary']}; /* icons and channels */
    --text-5: {p['text.tertiary']}; /* muted channels and timestamps */

    /* background */
    --bg-1: {p['line.default']}; /* dark buttons when clicked */
    --bg-2: {p['bg.control']}; /* dark buttons */
    --bg-3: {p['bg.panel']}; /* spacing, secondary elements */
    --bg-4: {p['bg.ground']}; /* main background */
    --hover: {alpha(tint, 0.06)};
    --active: {alpha(tint, 0.10)};
    --active-2: {alpha(tint, 0.14)};
    --message-hover: {alpha(tint, 0.03)};

    /* accent = selection and focus */
    --accent-1: var(--purple-1);
    --accent-2: var(--purple-2);
    --accent-3: var(--purple-3);
    --accent-4: var(--purple-4);
    --accent-5: var(--purple-5);
    --accent-new: var(--red-2); /* mute, deafen: a critical state */
    --mention: linear-gradient(to right, color-mix(in hsl, var(--accent-2), transparent 90%) 40%, transparent);
    --mention-hover: linear-gradient(to right, color-mix(in hsl, var(--accent-2), transparent 95%) 40%, transparent);
    --reply: linear-gradient(to right, color-mix(in hsl, var(--text-3), transparent 92%) 40%, transparent);
    --reply-hover: linear-gradient(to right, color-mix(in hsl, var(--text-3), transparent 96%) 40%, transparent);

    /* status */
    --online: var(--green-2);
    --dnd: var(--red-2);
    --idle: var(--yellow-2);
    --streaming: var(--purple-2);
    --offline: var(--text-5);

    /* borders: hover is not a state, so it stays neutral */
    --border-light: var(--hover);
    --border: {p['line.default']};
    --border-hover: {p['text.disabled'] if not light else p['line.default']};
    --button-border: {p['line.hairline']};

    /* flags */
{base}}}
"""
        write(f"discord/livery-{p['variant']}.theme.css", css)


# report -----------------------------------------------------------------

def report(ps):
    rows = ["| variant | body on ground | tertiary on ground | worst flag on ground |", "|---|---|---|---|"]
    for p in ps:
        g = p["bg.ground"]
        flags = {k: contrast(p[k], g) for k in ("signal.critical", "signal.caution", "signal.ok", "signal.ask", "signal.select")}
        worst = min(flags, key=flags.get)
        rows.append(f"| {p['variant']} | {contrast(p['text.body'], g):.1f} | {contrast(p['text.tertiary'], g):.1f} | {worst.split('.')[1]} {flags[worst]:.1f} |")
    return "\n".join(rows)


def main():
    ps = [palette(v) for v in VARIANTS]
    build_zed(ps)
    build_ghostty(ps)
    build_gtk(ps)
    build_luciole(ps)
    build_discord(ps)
    (ROOT / "palette" / "contrast.md").write_text("# contrast on bg.ground (WCAG)\n\n" + report(ps) + "\n")
    print(report(ps))


if __name__ == "__main__":
    main()
