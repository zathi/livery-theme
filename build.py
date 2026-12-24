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

def zed_selected(p):
    return mix(p["signal.select"], p["bg.ground"], 0.8 if p["is_light"] else 0.72)


def zed_theme(p):
    a = lambda c, x: alpha(c, x)
    hx = lambda c: c if len(c) == 9 else c + "FF"
    # selection is purple in livery: ground tinted with signal.select, never the
    # grey of hover (the same mix as luciole's selected files)
    sel = zed_selected(p)
    s = {
        "background.appearance": "opaque",
        "border": p["line.default"], "border.variant": p["line.subtle"],
        "border.focused": p["signal.select"], "border.selected": p["signal.select"],
        "border.transparent": "#00000000", "border.disabled": p["line.subtle"],
        "elevated_surface.background": p["bg.float"] if not p["is_light"] else p["bg.float"],
        "surface.background": p["bg.panel"], "background": p["bg.ground"],
        "element.background": p["bg.control"], "element.hover": p["bg.hover"],
        "element.active": p["bg.hover"], "element.selected": sel,
        "element.disabled": p["bg.group"], "drop_target.background": a(p["signal.select"], 0.12),
        "ghost_element.background": "#00000000", "ghost_element.hover": p["bg.hover"],
        "ghost_element.active": p["bg.hover"], "ghost_element.selected": sel,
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
        "pane_group.border": p["line.subtle"],
        "scrollbar.thumb.active_background": a(p["text.primary"], 0.32),
        "editor.indent_guide": p["line.subtle"], "editor.indent_guide_active": p["line.default"],
        "panel.indent_guide": p["line.subtle"], "panel.indent_guide_active": p["line.default"],
        "panel.indent_guide_hover": p["line.default"],
        "editor.document_highlight.bracket_background": a(p["text.primary"], 0.1),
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
        # luciole fills selected files and the selected place with primary_container:
        # in livery selection is purple, so it is ground tinted with signal.select,
        # never the same grey as hover
        "primary_container": mix(p["signal.select"], p["bg.ground"], 0.8 if p["is_light"] else 0.72),
        "on_primary_container": p["text.primary"],
        "secondary": p["text.secondary"], "on_secondary": p["bg.ground"],
        "secondary_container": p["bg.control"], "on_secondary_container": p["text.primary"],
        # tertiary paints group headers, busy jobs and the admin location bar:
        # none of them is a signal, so it stays neutral (no colour without a flag)
        "tertiary": p["text.secondary"], "on_tertiary": p["bg.ground"],
        "tertiary_container": p["bg.control"], "on_tertiary_container": p["text.primary"],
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


LUCIOLE_CONFIG = """# livery preferences for luciole. generated by livery-theme, do not edit by hand
# copy to ~/.config/luciole/config.toml, or merge these keys into yours.
# luciole never writes this file; what you change in Settings goes to settings.toml
schema_version = 1

[browser]
# luciole's radii are 3, 6, 9 and 12 px: x1.65 gives livery's 5, 10, 15 and 20
# (controls 10, cards 20)
corner_radius_scale = 1.65
# livery's pointer density
density = "compact"
compact_menus = true
context_menu_icons = true
# livery writes 24 h times and short dates ("30 Sep")
time_format = "24h"
date_format = "friendly"
"""


def build_luciole_config():
    write("luciole/config.toml", LUCIOLE_CONFIG)


# icons ---------------------------------------------------------------------

# freedesktop names -> lucide glyphs. one glyph per job, the same stroke for all
ICONS = {
    "places": {
        "folder": "folder", "inode-directory": "folder", "folder-open": "folder-open",
        "folder-documents": "file-text", "folder-download": "download", "folder-music": "music",
        "folder-pictures": "image", "folder-videos": "film", "folder-publicshare": "share-2",
        "folder-templates": "file", "folder-remote": "cloud", "folder-cloud": "cloud",
        "user-home": "house", "user-desktop": "monitor", "user-trash": "trash-2", "user-trash-full": "trash-2",
        "user-bookmarks": "star", "folder-recent": "clock", "document-open-recent": "clock",
        "network-workgroup": "network", "network-server": "server", "start-here": "app-window",
    },
    "devices": {
        "drive-harddisk": "hard-drive", "drive-harddisk-solidstate": "hard-drive", "drive-removable-media": "usb",
        "drive-removable-media-usb": "usb", "media-optical": "disc-3", "drive-optical": "disc-3",
        "computer": "monitor", "phone": "smartphone", "camera-photo": "camera", "network-wired": "network",
    },
    "mimetypes": {
        "text-x-generic": "file-text", "text-plain": "file-text", "application-octet-stream": "file",
        "unknown": "file", "text-x-script": "file-code", "text-x-source": "file-code", "application-x-executable": "file-terminal",
        "application-x-shellscript": "file-terminal", "image-x-generic": "file-image", "video-x-generic": "file-video",
        "audio-x-generic": "file-audio", "package-x-generic": "package", "application-x-archive": "file-archive",
        "application-zip": "file-archive", "application-x-compressed-tar": "file-archive",
        "application-pdf": "book-open", "x-office-document": "file-text", "x-office-spreadsheet": "file-spreadsheet",
        "font-x-generic": "file-type", "text-html": "globe", "application-x-desktop": "app-window",
        "inode-symlink": "link",
    },
    "actions": {
        "go-previous": "arrow-left", "go-next": "arrow-right", "go-up": "arrow-up", "go-down": "arrow-down",
        "go-home": "house", "view-refresh": "rotate-cw", "window-close": "x", "process-stop": "x",
        "list-add": "plus", "list-remove": "minus", "edit-copy": "copy", "edit-cut": "scissors",
        "edit-paste": "clipboard-paste", "edit-rename": "pencil", "document-edit": "pencil", "edit-delete": "trash-2",
        "edit-find": "search", "system-search": "search", "edit-undo": "undo-2", "edit-redo": "redo-2",
        "folder-new": "folder-plus", "document-new": "file", "view-list": "list", "view-grid": "layout-grid",
        "view-column": "columns-3", "view-sort": "arrow-up-down", "view-filter": "funnel", "sidebar-show": "panel-left",
        "open-menu": "menu", "view-more": "ellipsis-vertical", "preferences-system": "settings",
        "document-properties": "info", "view-reveal": "eye", "view-conceal": "eye-off", "emblem-symbolic-link": "link",
        "bookmark-new": "star", "pin": "pin", "utilities-terminal": "square-terminal", "external-link": "external-link",
        "archive-insert": "archive", "user-info": "user",
    },
    "status": {
        "dialog-information": "info", "dialog-warning": "triangle-alert", "dialog-error": "circle-alert",
        "emblem-ok": "circle-check", "emblem-readonly": "lock", "changes-prevent": "lock",
        "content-loading": "refresh-cw", "emblem-shared": "share-2",
    },
}

# livery's stroke is 1.25 px at 16 px. a scaled glyph would thicken with its
# size (7.5 px at 96), so each size gets its own drawing with the stroke set in
# screen pixels, and luciole and GTK pick the one for the size they draw.
# ColorScheme-Text follows the palette in apps that honour FollowsColorScheme
# (KDE, luciole); others get the fallback colour written in the <style>
ICON_SIZES = {16: 1.25, 24: 1.5, 32: 1.5, 48: 1.75, 64: 2.0, 96: 2.5, 128: 3.0, 256: 4.0}

ICON_SVG = """<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 24 24">
<style id="current-color-scheme" type="text/css">.ColorScheme-Text {{ color:{text}; }}</style>
<g class="ColorScheme-Text" fill="none" stroke="currentColor" stroke-width="{stroke}" stroke-linecap="round" stroke-linejoin="round">
{body}
</g>
</svg>
"""


def build_icons(ps):
    src = ROOT / "templates" / "icons" / "lucide"
    dark = next(p for p in ps if p["variant"] == "dark")
    light = next(p for p in ps if p["is_light"])
    glyphs = {}
    for names in ICONS.values():
        for glyph in names.values():
            body = (src / f"{glyph}.svg").read_text()
            glyphs[glyph] = re.sub(r"(?s)^.*?<svg[^>]*>|</svg>\s*$|<!--.*?-->", "", body).strip()
    for theme, p in (("livery", dark), ("livery-light", light)):
        dirs, sections = [], []
        for size, px in ICON_SIZES.items():
            stroke = round(px * 24 / size, 3)
            for context, names in ICONS.items():
                d = f"{size}x{size}/{context}"
                dirs.append(d)
                sections.append(f"\n[{d}]\nContext={context.capitalize()}\nSize={size}\nType=Fixed\n")
                for name, glyph in names.items():
                    svg = ICON_SVG.format(size=size, text=p["text.primary"], stroke=stroke, body=glyphs[glyph])
                    for n in (name, name + "-symbolic"):
                        write(f"icons/{theme}/{d}/{n}.svg", svg)
        index = (f"[Icon Theme]\nName={theme}\nComment=livery icons: lucide glyphs at livery's stroke. generated by livery-theme\n"
                 f"Inherits=Adwaita,hicolor\nFollowsColorScheme=true\nDirectories={','.join(dirs)}\n" + "".join(sections))
        write(f"icons/{theme}/index.theme", index)
        write(f"icons/{theme}/LICENSE-lucide", (src / "LICENSE").read_text())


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
 * @source https://github.com/zathi/livery-theme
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


# second batch -------------------------------------------------------------

LEVELS = (("muted", ""), ("quiet", "-quiet"))


def each_level():
    """yield (suffix) with SYNTAX set, for editors that ship muted + quiet."""
    global SYNTAX
    for level, suffix in LEVELS:
        SYNTAX = level
        yield suffix
    SYNTAX = "muted"


# textmate scopes, shared by vs code and bat
SCOPES = {
    "comment": ["comment", "punctuation.definition.comment"],
    "string": ["string", "string.quoted", "punctuation.definition.string"],
    "string.escape": ["constant.character.escape"],
    "string.regex": ["string.regexp"],
    "number": ["constant.numeric"],
    "constant": ["constant.language", "constant.other", "variable.other.constant", "support.constant"],
    "keyword": ["keyword", "storage.type", "storage.modifier", "keyword.control"],
    "operator": ["keyword.operator", "punctuation.separator", "punctuation.accessor"],
    "function": ["entity.name.function", "support.function", "meta.function-call entity.name.function"],
    "type": ["entity.name.type", "support.type", "entity.name.class", "support.class",
             "entity.other.inherited-class", "storage.type.class"],
    "tag": ["entity.name.tag"],
    "attribute": ["entity.other.attribute-name"],
    "property": ["variable.other.property", "support.variable.property", "meta.object-literal.key",
                 "support.type.property-name"],
    "variable": ["variable", "variable.other"],
    "variable.parameter": ["variable.parameter"],
    "variable.special": ["variable.language"],
    "namespace": ["entity.name.namespace", "entity.name.module"],
    "punctuation": ["punctuation", "meta.brace"],
    "title": ["markup.heading", "entity.name.section"],
    "emphasis": ["markup.italic"],
    "emphasis.strong": ["markup.bold"],
    "link_uri": ["markup.underline.link"],
    "text.literal": ["markup.inline.raw", "markup.raw"],
    "preproc": ["meta.preprocessor", "keyword.control.directive"],
    "diff.plus": ["markup.inserted", "meta.diff.header.to-file"],
    "diff.minus": ["markup.deleted", "meta.diff.header.from-file"],
}


def scope_rules(p):
    s = syntax(p)
    rules = []
    for role, scopes in SCOPES.items():
        c, st, w = s[role]
        style = " ".join(x for x in ((st or ""), "bold" if (w or 0) >= 600 else "") if x)
        rules.append((role, scopes, c, style))
    rules.append(("changed", ["markup.changed"], p["signal.caution"], ""))
    rules.append(("invalid", ["invalid", "invalid.illegal"], p["signal.critical"], ""))
    return rules


def vscode_theme(p, name):
    a = alpha
    c = {
        "focusBorder": p["signal.select"], "foreground": p["text.body"],
        "disabledForeground": p["text.disabled"], "descriptionForeground": p["text.secondary"],
        "errorForeground": p["text.danger"], "icon.foreground": p["text.body"],
        "selection.background": p["selection"], "widget.shadow": "#00000066",
        "textLink.foreground": p["signal.ask"], "textLink.activeForeground": p["signal.ask"],
        "textPreformat.foreground": p["text.primary"], "textBlockQuote.background": p["bg.group"],
        "textCodeBlock.background": p["bg.group"],
        "window.activeBorder": p["line.default"], "window.inactiveBorder": p["line.subtle"],
        "button.background": p["button.primary.bg"], "button.foreground": p["button.primary.text"],
        "button.hoverBackground": mix(p["button.primary.bg"], p["text.tertiary"], 0.15),
        "button.secondaryBackground": p["button.secondary.bg"], "button.secondaryForeground": p["button.secondary.text"],
        "button.secondaryHoverBackground": p["bg.hover"], "button.border": p["line.hairline"],
        "checkbox.background": p["bg.control"], "checkbox.border": p["line.default"], "checkbox.foreground": p["text.primary"],
        "dropdown.background": p["bg.control"], "dropdown.border": p["line.default"], "dropdown.foreground": p["text.primary"],
        "input.background": p["bg.control"], "input.border": p["line.default"], "input.foreground": p["text.primary"],
        "input.placeholderForeground": p["text.tertiary"],
        "inputOption.activeBorder": p["signal.select"], "inputOption.activeBackground": a(p["signal.select"], 0.18),
        "inputValidation.errorBackground": p["bg.danger"], "inputValidation.errorBorder": p["signal.critical"],
        "inputValidation.warningBackground": p["bg.control"], "inputValidation.warningBorder": p["signal.caution"],
        "inputValidation.infoBackground": p["bg.control"], "inputValidation.infoBorder": p["signal.ask"],
        "scrollbarSlider.background": a(p["text.primary"], 0.12), "scrollbarSlider.hoverBackground": a(p["text.primary"], 0.2),
        "scrollbarSlider.activeBackground": a(p["text.primary"], 0.28), "scrollbar.shadow": "#00000000",
        "badge.background": p["bg.hover"], "badge.foreground": p["text.primary"],
        "progressBar.background": p["signal.select"],
        "list.activeSelectionBackground": p["bg.hover"], "list.activeSelectionForeground": p["text.primary"],
        "list.inactiveSelectionBackground": p["bg.control"], "list.inactiveSelectionForeground": p["text.primary"],
        "list.hoverBackground": a(p["text.primary"], 0.05), "list.focusOutline": p["signal.select"],
        "list.highlightForeground": p["text.primary"], "list.errorForeground": p["text.danger"],
        "list.warningForeground": p["signal.caution"], "tree.indentGuidesStroke": p["line.default"],
        "activityBar.background": p["bg.panel"], "activityBar.foreground": p["text.primary"],
        "activityBar.inactiveForeground": p["text.tertiary"], "activityBar.border": p["line.subtle"],
        "activityBar.activeBorder": p["signal.select"], "activityBarBadge.background": p["bg.inverse"],
        "activityBarBadge.foreground": p["text.inverse"],
        "sideBar.background": p["bg.panel"], "sideBar.foreground": p["text.body"], "sideBar.border": p["line.subtle"],
        "sideBarTitle.foreground": p["text.secondary"], "sideBarSectionHeader.background": p["bg.panel"],
        "sideBarSectionHeader.foreground": p["text.secondary"], "sideBarSectionHeader.border": p["line.subtle"],
        "editorGroup.border": p["line.subtle"], "editorGroupHeader.tabsBackground": p["bg.panel"],
        "editorGroupHeader.tabsBorder": p["line.subtle"],
        "tab.activeBackground": p["bg.ground"], "tab.activeForeground": p["text.primary"],
        "tab.inactiveBackground": p["bg.panel"], "tab.inactiveForeground": p["text.tertiary"],
        "tab.border": p["line.subtle"], "tab.activeBorderTop": p["signal.select"], "tab.hoverBackground": p["bg.group"],
        "tab.unfocusedActiveBorderTop": p["line.default"],
        "editor.background": p["bg.ground"], "editor.foreground": p["text.body"],
        "editorLineNumber.foreground": p["text.disabled"] if not p["is_light"] else p["line.default"],
        "editorLineNumber.activeForeground": p["text.primary"],
        "editorCursor.foreground": p["signal.select"],
        "editor.selectionBackground": p["selection"], "editor.inactiveSelectionBackground": a(p["signal.select"], 0.14),
        "editor.selectionHighlightBackground": a(p["text.primary"], 0.08),
        "editor.wordHighlightBackground": a(p["text.primary"], 0.08), "editor.wordHighlightStrongBackground": a(p["text.primary"], 0.14),
        "editor.findMatchBackground": a(p["signal.caution"], 0.4), "editor.findMatchHighlightBackground": a(p["signal.caution"], 0.2),
        "editor.lineHighlightBackground": a(p["text.primary"], 0.04), "editor.lineHighlightBorder": "#00000000",
        "editorWhitespace.foreground": p["line.default"], "editorIndentGuide.background1": p["line.subtle"],
        "editorIndentGuide.activeBackground1": p["line.default"], "editorRuler.foreground": p["line.subtle"],
        "editorBracketMatch.background": a(p["text.primary"], 0.1), "editorBracketMatch.border": p["line.default"],
        "editorBracketHighlight.foreground1": p["text.tertiary"], "editorBracketHighlight.foreground2": p["text.tertiary"],
        "editorBracketHighlight.foreground3": p["text.tertiary"], "editorBracketHighlight.unexpectedBracket.foreground": p["signal.critical"],
        "editorError.foreground": p["signal.critical"], "editorWarning.foreground": p["signal.caution"],
        "editorInfo.foreground": p["signal.ask"], "editorHint.foreground": p["text.tertiary"],
        "editorGutter.addedBackground": p["signal.ok"], "editorGutter.modifiedBackground": p["signal.caution"],
        "editorGutter.deletedBackground": p["signal.critical"],
        "editorWidget.background": p["bg.float"], "editorWidget.border": p["line.default"],
        "editorSuggestWidget.background": p["bg.float"], "editorSuggestWidget.border": p["line.default"],
        "editorSuggestWidget.selectedBackground": p["bg.hover"], "editorSuggestWidget.highlightForeground": p["text.primary"],
        "editorHoverWidget.background": p["bg.float"], "editorHoverWidget.border": p["line.default"],
        "editorInlayHint.foreground": p["text.tertiary"], "editorInlayHint.background": "#00000000",
        "editorGhostText.foreground": p["text.tertiary"],
        "diffEditor.insertedTextBackground": a(p["signal.ok"], 0.14), "diffEditor.removedTextBackground": a(p["signal.critical"], 0.14),
        "diffEditor.insertedLineBackground": a(p["signal.ok"], 0.08), "diffEditor.removedLineBackground": a(p["signal.critical"], 0.08),
        "peekView.border": p["line.default"], "peekViewEditor.background": p["bg.group"],
        "peekViewResult.background": p["bg.panel"], "peekViewTitle.background": p["bg.panel"],
        "panel.background": p["bg.panel"], "panel.border": p["line.subtle"],
        "panelTitle.activeForeground": p["text.primary"], "panelTitle.inactiveForeground": p["text.tertiary"],
        "panelTitle.activeBorder": p["signal.select"],
        "statusBar.background": p["bg.panel"], "statusBar.foreground": p["text.secondary"], "statusBar.border": p["line.subtle"],
        "statusBar.debuggingBackground": p["bg.danger"], "statusBar.debuggingForeground": p["text.danger"],
        "statusBar.noFolderBackground": p["bg.panel"], "statusBarItem.remoteBackground": p["bg.panel"],
        "statusBarItem.remoteForeground": p["text.primary"], "statusBarItem.hoverBackground": p["bg.hover"],
        "statusBarItem.errorBackground": p["bg.danger"], "statusBarItem.errorForeground": p["text.danger"],
        "statusBarItem.warningBackground": p["bg.panel"], "statusBarItem.warningForeground": p["signal.caution"],
        "titleBar.activeBackground": p["bg.panel"], "titleBar.activeForeground": p["text.secondary"],
        "titleBar.inactiveBackground": p["bg.panel"], "titleBar.inactiveForeground": p["text.tertiary"],
        "titleBar.border": p["line.subtle"],
        "menu.background": p["bg.float"], "menu.foreground": p["text.primary"], "menu.selectionBackground": p["bg.hover"],
        "menu.selectionForeground": p["text.primary"], "menu.border": p["line.default"], "menu.separatorBackground": p["line.default"],
        "quickInput.background": p["bg.float"], "quickInput.foreground": p["text.primary"],
        "quickInputList.focusBackground": p["bg.hover"], "pickerGroup.foreground": p["text.secondary"],
        "pickerGroup.border": p["line.default"],
        "notifications.background": p["bg.float"], "notifications.foreground": p["text.primary"],
        "notifications.border": p["line.default"], "notificationsErrorIcon.foreground": p["signal.critical"],
        "notificationsWarningIcon.foreground": p["signal.caution"], "notificationsInfoIcon.foreground": p["signal.ask"],
        "gitDecoration.addedResourceForeground": p["signal.ok"], "gitDecoration.untrackedResourceForeground": p["signal.ok"],
        "gitDecoration.modifiedResourceForeground": p["signal.caution"], "gitDecoration.deletedResourceForeground": p["signal.critical"],
        "gitDecoration.conflictingResourceForeground": p["signal.critical"], "gitDecoration.ignoredResourceForeground": p["text.disabled"],
        "terminal.background": p["bg.ground"], "terminal.foreground": p["text.body"],
        "terminalCursor.foreground": p["signal.select"], "terminal.selectionBackground": p["selection"],
        "breadcrumb.foreground": p["text.tertiary"], "breadcrumb.focusForeground": p["text.primary"],
        "breadcrumb.activeSelectionForeground": p["text.primary"],
        "minimap.selectionHighlight": a(p["signal.select"], 0.5), "minimap.errorHighlight": p["signal.critical"],
        "minimap.findMatchHighlight": p["signal.caution"],
    }
    names = ["Black", "Red", "Green", "Yellow", "Blue", "Magenta", "Cyan", "White"]
    for i, n in enumerate(names):
        c[f"terminal.ansi{n}"] = p["ansi"][i]
        c[f"terminal.ansiBright{n}"] = p["ansi"][i + 8]
    tokens = [{"name": role, "scope": scopes,
               "settings": {"foreground": col} | ({"fontStyle": style} if style else {})}
              for role, scopes, col, style in scope_rules(p)]
    s = syntax(p)
    sem = {"function": s["function"][0], "method": s["function"][0], "type": s["type"][0],
           "class": s["type"][0], "interface": s["type"][0], "enum": s["enum"][0],
           "enumMember": s["variant"][0], "parameter": {"foreground": s["variable.parameter"][0], "italic": True},
           "property": s["property"][0], "variable": s["variable"][0], "namespace": s["namespace"][0],
           "variable.readonly": s["constant"][0], "keyword": {"foreground": s["keyword"][0], "bold": True}}
    return {"name": name, "type": "light" if p["is_light"] else "dark", "semanticHighlighting": True,
            "colors": c, "tokenColors": tokens, "semanticTokenColors": sem}


def build_vscode(ps):
    contrib = []
    for suffix in each_level():
        for p in ps:
            name = f"livery {p['variant']}{suffix.replace('-', ' ')}"
            fn = f"livery-{p['variant']}{suffix}.json"
            write(f"vscode/themes/{fn}", json.dumps(vscode_theme(p, name), indent=2) + "\n")
            contrib.append({"label": name, "uiTheme": "vs" if p["is_light"] else "vs-dark",
                            "path": f"./themes/{fn}"})
    pkg = {"name": "livery-theme", "displayName": "livery", "description": "livery colour themes",
           "version": "0.1.0", "publisher": "zathi", "license": "MIT",
           "repository": {"type": "git", "url": "https://github.com/zathi/livery-theme"},
           "engines": {"vscode": "^1.70.0"}, "categories": ["Themes"],
           "contributes": {"themes": contrib}}
    write("vscode/package.json", json.dumps(pkg, indent=2) + "\n")


# neovim ---------------------------------------------------------------------

def nvim_groups(p):
    s = syntax(p)
    S = lambda role, **kw: {"fg": s[role][0], **({"italic": True} if s[role][1] == "italic" else {}),
                            **({"bold": True} if (s[role][2] or 0) >= 600 else {}), **kw}
    g = {
        "Normal": {"fg": p["text.body"], "bg": p["bg.ground"]},
        "NormalFloat": {"fg": p["text.primary"], "bg": p["bg.float"]},
        "FloatBorder": {"fg": p["line.default"], "bg": p["bg.float"]},
        "FloatTitle": {"fg": p["text.primary"], "bg": p["bg.float"], "bold": True},
        "NormalNC": {"fg": p["text.body"], "bg": p["bg.ground"]},
        "Cursor": {"fg": p["text.inverse"], "bg": p["signal.select"]},
        "CursorLine": {"bg": mix(p["bg.ground"], p["text.primary"], 0.04)},
        "CursorColumn": {"bg": mix(p["bg.ground"], p["text.primary"], 0.04)},
        "ColorColumn": {"bg": p["bg.group"]},
        "LineNr": {"fg": p["text.disabled"] if not p["is_light"] else p["line.default"]},
        "CursorLineNr": {"fg": p["text.primary"], "bold": True},
        "SignColumn": {"bg": p["bg.ground"]},
        "VertSplit": {"fg": p["line.default"]}, "WinSeparator": {"fg": p["line.default"]},
        "StatusLine": {"fg": p["text.secondary"], "bg": p["bg.panel"]},
        "StatusLineNC": {"fg": p["text.tertiary"], "bg": p["bg.panel"]},
        "TabLine": {"fg": p["text.tertiary"], "bg": p["bg.panel"]},
        "TabLineSel": {"fg": p["text.primary"], "bg": p["bg.ground"], "bold": True},
        "TabLineFill": {"bg": p["bg.panel"]},
        "Pmenu": {"fg": p["text.body"], "bg": p["bg.float"]},
        "PmenuSel": {"fg": p["text.primary"], "bg": p["bg.hover"], "bold": True},
        "PmenuSbar": {"bg": p["bg.control"]}, "PmenuThumb": {"bg": p["line.default"]},
        "Visual": {"bg": mix(p["bg.ground"], p["signal.select"], 0.28)},
        "Search": {"fg": p["text.primary"], "bg": mix(p["bg.ground"], p["signal.caution"], 0.25)},
        "IncSearch": {"fg": p["text.inverse"], "bg": p["signal.caution"]},
        "CurSearch": {"fg": p["text.inverse"], "bg": p["signal.caution"]},
        "MatchParen": {"fg": p["text.primary"], "bg": p["bg.hover"], "bold": True},
        "NonText": {"fg": p["line.default"]}, "Whitespace": {"fg": p["line.default"]},
        "EndOfBuffer": {"fg": p["bg.ground"]},
        "Folded": {"fg": p["text.tertiary"], "bg": p["bg.group"]},
        "FoldColumn": {"fg": p["text.disabled"]},
        "Directory": {"fg": p["text.primary"]},
        "Title": {"fg": p["text.primary"], "bold": True},
        "ErrorMsg": {"fg": p["text.danger"]}, "WarningMsg": {"fg": p["signal.caution"]},
        "MoreMsg": {"fg": p["text.secondary"]}, "ModeMsg": {"fg": p["text.primary"], "bold": True},
        "Question": {"fg": p["signal.ask"]},
        "WildMenu": {"fg": p["text.primary"], "bg": p["bg.hover"]},
        "Comment": S("comment"), "String": S("string"), "Character": S("string"),
        "Number": S("number"), "Boolean": S("boolean"), "Float": S("number"), "Constant": S("constant"),
        "Identifier": S("variable"), "Function": S("function"),
        "Statement": S("keyword"), "Keyword": S("keyword"), "Conditional": S("keyword"),
        "Repeat": S("keyword"), "Label": S("label"), "Exception": S("keyword"),
        "Operator": S("operator"), "PreProc": S("preproc"), "Include": S("keyword"), "Define": S("preproc"),
        "Macro": S("preproc"), "Type": S("type"), "StorageClass": S("keyword"), "Structure": S("type"),
        "Typedef": S("type"), "Special": S("string.escape"), "SpecialChar": S("string.escape"),
        "Tag": S("tag"), "Delimiter": S("punctuation"), "SpecialComment": S("comment.doc"),
        "Underlined": {"fg": p["signal.ask"], "underline": True}, "Todo": {"fg": p["text.primary"], "bold": True},
        "Error": {"fg": p["signal.critical"]},
        "DiffAdd": {"bg": mix(p["bg.ground"], p["signal.ok"], 0.14)},
        "DiffDelete": {"bg": mix(p["bg.ground"], p["signal.critical"], 0.14)},
        "DiffChange": {"bg": mix(p["bg.ground"], p["signal.caution"], 0.1)},
        "DiffText": {"bg": mix(p["bg.ground"], p["signal.caution"], 0.22)},
        "Added": {"fg": p["signal.ok"]}, "Removed": {"fg": p["signal.critical"]}, "Changed": {"fg": p["signal.caution"]},
        "diffAdded": {"fg": p["signal.ok"]}, "diffRemoved": {"fg": p["signal.critical"]},
        "GitSignsAdd": {"fg": p["signal.ok"]}, "GitSignsChange": {"fg": p["signal.caution"]},
        "GitSignsDelete": {"fg": p["signal.critical"]},
        "SpellBad": {"sp": p["signal.critical"], "undercurl": True}, "SpellCap": {"sp": p["signal.caution"], "undercurl": True},
        "SpellRare": {"sp": p["signal.ask"], "undercurl": True}, "SpellLocal": {"sp": p["signal.ask"], "undercurl": True},
        "LspInlayHint": {"fg": p["text.tertiary"], "italic": True},
        "LspReferenceText": {"bg": p["bg.hover"]}, "LspReferenceRead": {"bg": p["bg.hover"]},
        "LspReferenceWrite": {"bg": p["bg.hover"], "bold": True},
    }
    for lvl, col in (("Error", p["signal.critical"]), ("Warn", p["signal.caution"]),
                     ("Info", p["signal.ask"]), ("Hint", p["text.tertiary"]), ("Ok", p["signal.ok"])):
        g[f"Diagnostic{lvl}"] = {"fg": col}
        g[f"DiagnosticVirtualText{lvl}"] = {"fg": col, "bg": mix(p["bg.ground"], col, 0.08)}
        g[f"DiagnosticUnderline{lvl}"] = {"sp": col, "undercurl": True}
        g[f"DiagnosticSign{lvl}"] = {"fg": col}
    ts = {"@comment": "comment", "@comment.documentation": "comment.doc", "@string": "string",
          "@string.escape": "string.escape", "@string.regexp": "string.regex", "@string.special": "string.special",
          "@character": "string", "@number": "number", "@number.float": "number", "@boolean": "boolean",
          "@constant": "constant", "@constant.builtin": "constant", "@function": "function",
          "@function.call": "function", "@function.method": "function", "@function.method.call": "function",
          "@function.builtin": "function", "@constructor": "constructor", "@keyword": "keyword",
          "@keyword.function": "keyword", "@keyword.return": "keyword", "@keyword.operator": "keyword",
          "@operator": "operator", "@type": "type", "@type.builtin": "type", "@variable": "variable",
          "@variable.parameter": "variable.parameter", "@variable.builtin": "variable.special",
          "@variable.member": "property", "@property": "property", "@module": "namespace",
          "@label": "label", "@punctuation": "punctuation", "@punctuation.bracket": "punctuation.bracket",
          "@punctuation.delimiter": "punctuation.delimiter", "@punctuation.special": "punctuation.special",
          "@tag": "tag", "@tag.attribute": "attribute", "@tag.delimiter": "punctuation",
          "@attribute": "attribute", "@markup.heading": "title", "@markup.strong": "emphasis.strong",
          "@markup.italic": "emphasis", "@markup.link.url": "link_uri", "@markup.link": "link_text",
          "@markup.raw": "text.literal", "@markup.list": "punctuation.list_marker",
          "@diff.plus": "diff.plus", "@diff.minus": "diff.minus"}
    for grp, role in ts.items():
        g[grp] = S(role)
    g["@diff.delta"] = {"fg": p["signal.caution"]}
    g["@lsp.type.function"] = {"link": "@function"}
    g["@lsp.type.method"] = {"link": "@function.method"}
    g["@lsp.type.type"] = {"link": "@type"}
    g["@lsp.type.parameter"] = {"link": "@variable.parameter"}
    g["@lsp.type.property"] = {"link": "@property"}
    return g


def lua_val(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    return f'"{v}"'


def build_neovim(ps):
    for suffix in each_level():
        for p in ps:
            name = f"livery-{p['variant']}{suffix}"
            out = [f"-- {HEADER.format(v=p['variant'] + suffix.replace('-', ' '), app='neovim')}",
                   "vim.cmd('highlight clear')",
                   "if vim.fn.exists('syntax_on') == 1 then vim.cmd('syntax reset') end",
                   f"vim.o.background = '{'light' if p['is_light'] else 'dark'}'",
                   f"vim.g.colors_name = '{name}'", "local hl = vim.api.nvim_set_hl", ""]
            for grp, spec in nvim_groups(p).items():
                body = ", ".join(f"{k} = {lua_val(v)}" for k, v in spec.items())
                out.append(f'hl(0, "{grp}", {{ {body} }})')
            out.append("")
            out += [f'vim.g.terminal_color_{i} = "{c}"' for i, c in enumerate(p["ansi"])]
            write(f"neovim/colors/{name}.lua", "\n".join(out) + "\n")


# bat (tmTheme) and delta -------------------------------------------------------

def xml(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def tmtheme(p, name):
    def d(pairs):
        return "<dict>" + "".join(f"<key>{k}</key><string>{xml(v)}</string>" for k, v in pairs) + "</dict>"
    general = [("background", p["bg.ground"]), ("foreground", p["text.body"]), ("caret", p["signal.select"]),
               ("selection", p["selection"]), ("lineHighlight", alpha(p["text.primary"], 0.05)),
               ("gutter", p["bg.ground"]), ("gutterForeground", p["text.tertiary"]),
               ("findHighlight", alpha(p["signal.caution"], 0.4))]
    items = [f"<dict><key>settings</key>{d(general)}</dict>"]
    for role, scopes, col, style in scope_rules(p):
        pairs = [("foreground", col)] + ([("fontStyle", style)] if style else [])
        items.append(f"<dict><key>name</key><string>{role}</string><key>scope</key>"
                     f"<string>{', '.join(scopes)}</string><key>settings</key>{d(pairs)}</dict>")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n'
            f'<!-- {HEADER.format(v=name, app="bat")} -->\n'
            f'<plist version="1.0"><dict><key>name</key><string>{name}</string>'
            f'<key>settings</key><array>\n' + "\n".join(items) + "\n</array></dict></plist>\n")


def build_bat_delta(ps):
    delta = [f"# {HEADER.format(v='all', app='delta')}",
             "# include from ~/.gitconfig:  [include] path = /path/to/livery.gitconfig",
             "# then pick one:  [delta] features = livery-dark", ""]
    for suffix in each_level():
        for p in ps:
            name = f"livery-{p['variant']}{suffix}"
            write(f"bat/{name}.tmTheme", tmtheme(p, name))
            if suffix:
                continue
            g = p["bg.ground"]
            delta += [f'[delta "{name}"]',
                      f"    {'light' if p['is_light'] else 'dark'} = true",
                      f"    syntax-theme = {name}",
                      f'    plus-style = syntax "{mix(g, p["signal.ok"], 0.12)}"',
                      f'    plus-emph-style = syntax "{mix(g, p["signal.ok"], 0.28)}"',
                      f'    minus-style = syntax "{mix(g, p["signal.critical"], 0.12)}"',
                      f'    minus-emph-style = syntax "{mix(g, p["signal.critical"], 0.28)}"',
                      f'    line-numbers-plus-style = "{p["signal.ok"]}"',
                      f'    line-numbers-minus-style = "{p["signal.critical"]}"',
                      f'    line-numbers-zero-style = "{p["text.tertiary"]}"',
                      f'    line-numbers-left-style = "{p["line.default"]}"',
                      f'    line-numbers-right-style = "{p["line.default"]}"',
                      f'    file-style = "{p["text.primary"]}" bold',
                      f'    file-decoration-style = "{p["line.default"]}" ul',
                      f'    hunk-header-style = file line-number syntax',
                      f'    hunk-header-decoration-style = "{p["line.default"]}" box',
                      f'    hunk-header-file-style = "{p["text.secondary"]}"',
                      f'    hunk-header-line-number-style = "{p["text.tertiary"]}"',
                      f'    commit-decoration-style = "{p["line.default"]}" box',
                      ""]
    write("delta/livery.gitconfig", "\n".join(delta))


# btop ---------------------------------------------------------------------

def build_btop(ps):
    for p in ps:
        low, mid, high = p["data.3"], p["signal.caution"], p["signal.critical"]
        n1, n2, n3 = p["data.3"], p["data.2"], p["data.1"]
        keys = {
            "main_bg": p["bg.ground"], "main_fg": p["text.body"], "title": p["text.primary"],
            "hi_fg": p["signal.select"], "selected_bg": p["bg.hover"], "selected_fg": p["text.primary"],
            "inactive_fg": p["text.disabled"], "graph_text": p["text.tertiary"], "meter_bg": p["bg.control"],
            "proc_misc": p["text.secondary"], "cpu_box": p["line.default"], "mem_box": p["line.default"],
            "net_box": p["line.default"], "proc_box": p["line.default"], "div_line": p["line.default"],
            # load and heat are signals: calm while low, caution then critical when they need you
            "temp_start": low, "temp_mid": mid, "temp_end": high,
            "cpu_start": low, "cpu_mid": mid, "cpu_end": high,
            "used_start": low, "used_mid": mid, "used_end": high,
            "process_start": low, "process_mid": mid, "process_end": high,
            # the rest is data, so it stays neutral
            "free_start": n1, "free_mid": n2, "free_end": n3,
            "cached_start": n1, "cached_mid": n2, "cached_end": n3,
            "available_start": n1, "available_mid": n2, "available_end": n3,
            "download_start": n1, "download_mid": n2, "download_end": n3,
            "upload_start": n1, "upload_mid": n2, "upload_end": n3,
        }
        out = [f"# {HEADER.format(v=p['variant'], app='btop')}"]
        out += [f'theme[{k}]="{v}"' for k, v in keys.items()]
        write(f"btop/livery-{p['variant']}.theme", "\n".join(out) + "\n")


# fzf ----------------------------------------------------------------------

def build_fzf(ps):
    for p in ps:
        c = {"fg": p["text.body"], "bg": p["bg.ground"], "hl": p["signal.caution"],
             "fg+": p["text.primary"], "bg+": p["bg.hover"], "hl+": p["signal.caution"],
             "info": p["text.tertiary"], "prompt": p["text.secondary"], "pointer": p["signal.select"],
             "marker": p["signal.select"], "spinner": p["signal.select"], "header": p["text.tertiary"],
             "border": p["line.default"], "label": p["text.secondary"], "query": p["text.primary"],
             "gutter": p["bg.ground"], "separator": p["line.default"], "scrollbar": p["line.default"],
             "selected-bg": mix(p["bg.ground"], p["signal.select"], 0.2)}
        opts = ",".join(f"{k}:{v}" for k, v in c.items())
        head = HEADER.format(v=p["variant"], app="fzf")
        write(f"fzf/livery-{p['variant']}.sh",
              f'# {head}\n# source from ~/.bashrc or ~/.zshrc\nexport FZF_DEFAULT_OPTS="$FZF_DEFAULT_OPTS --color={opts}"\n')
        write(f"fzf/livery-{p['variant']}.fish",
              f'# {head}\n# source from ~/.config/fish/config.fish\nset -gx FZF_DEFAULT_OPTS "$FZF_DEFAULT_OPTS --color={opts}"\n')


# firefox ------------------------------------------------------------------

def build_firefox(ps):
    for p in ps:
        c = {
            "frame": p["bg.panel"], "frame_inactive": p["bg.panel"],
            "tab_background_text": p["text.tertiary"], "tab_text": p["text.primary"],
            "tab_selected": p["bg.ground"], "tab_line": p["signal.select"], "tab_loading": p["signal.select"],
            "toolbar": p["bg.ground"], "toolbar_text": p["text.body"],
            "toolbar_field": p["bg.control"], "toolbar_field_text": p["text.primary"],
            "toolbar_field_focus": p["bg.control"], "toolbar_field_text_focus": p["text.primary"],
            "toolbar_field_border": p["line.default"], "toolbar_field_border_focus": p["signal.select"],
            "toolbar_field_highlight": p["selection"], "toolbar_field_highlight_text": p["text.primary"],
            "toolbar_top_separator": p["line.subtle"], "toolbar_bottom_separator": p["line.subtle"],
            "toolbar_vertical_separator": p["line.default"],
            "popup": p["bg.float"], "popup_text": p["text.primary"], "popup_border": p["line.default"],
            "popup_highlight": p["bg.hover"], "popup_highlight_text": p["text.primary"],
            "sidebar": p["bg.panel"], "sidebar_text": p["text.body"], "sidebar_border": p["line.subtle"],
            "sidebar_highlight": p["bg.hover"], "sidebar_highlight_text": p["text.primary"],
            "ntp_background": p["bg.ground"], "ntp_text": p["text.body"],
            "icons": p["text.body"], "icons_attention": p["signal.select"],
            "button_background_hover": alpha(p["text.primary"], 0.08),
            "button_background_active": alpha(p["text.primary"], 0.14),
        }
        man = {"manifest_version": 2, "name": f"livery {p['variant']}", "version": "0.1.0",
               "description": f"livery {p['variant']} for firefox",
               "browser_specific_settings": {"gecko": {"id": f"livery-{p['variant']}@zathi.github.io"}},
               "theme": {"colors": c},
               "theme_experiment": None}
        man.pop("theme_experiment")
        write(f"firefox/livery-{p['variant']}/manifest.json", json.dumps(man, indent=2) + "\n")


# compositors ------------------------------------------------------------------
# focus is purple, attention is red, everything else is a quiet line


def build_niri(ps):
    for p in ps:
        kdl = f"""// {HEADER.format(v=p['variant'], app='niri')}
// niri 25.11+: put `include "livery-{p['variant']}.kdl"` at the end of ~/.config/niri/config.kdl
// older niri: paste these blocks into your config

layout {{
    background-color "{p['bg.ground']}"

    focus-ring {{
        active-color "{p['signal.select']}"
        inactive-color "{p['line.default']}"
        urgent-color "{p['signal.critical']}"
    }}

    border {{
        active-color "{p['signal.select']}"
        inactive-color "{p['line.default']}"
        urgent-color "{p['signal.critical']}"
    }}

    shadow {{
        color "#00000070"
    }}

    tab-indicator {{
        active-color "{p['signal.select']}"
        inactive-color "{p['line.default']}"
        urgent-color "{p['signal.critical']}"
    }}

    insert-hint {{
        color "{alpha(p['signal.select'], 0.5)}"
    }}
}}

overview {{
    backdrop-color "{p['bg.panel']}"
}}
"""
        write(f"niri/livery-{p['variant']}.kdl", kdl)


def hypr_colors(p):
    r = lambda c, a=1.0: f"rgba({c.lstrip('#').upper()}{round(a * 255):02X})"
    return {
        "general.col.active_border": r(p["signal.select"]),
        "general.col.inactive_border": r(p["line.default"]),
        "general.col.nogroup_border": r(p["line.default"]),
        "general.col.nogroup_border_active": r(p["signal.select"]),
        "decoration.shadow.color": r("#000000", 0.44),
        "decoration.shadow.color_inactive": r("#000000", 0.28),
        "group.col.border_active": r(p["signal.select"]),
        "group.col.border_inactive": r(p["line.default"]),
        "group.col.border_locked_active": r(p["text.primary"]),
        "group.col.border_locked_inactive": r(p["line.default"]),
        "group.groupbar.col.active": r(p["signal.select"]),
        "group.groupbar.col.inactive": r(p["bg.control"]),
        "group.groupbar.col.locked_active": r(p["text.primary"]),
        "group.groupbar.col.locked_inactive": r(p["bg.control"]),
        "group.groupbar.text_color": r(p["text.primary"]),
        "group.groupbar.text_color_inactive": r(p["text.secondary"]),
        "misc.background_color": r(p["bg.ground"]),
    }


def build_hyprland(ps):
    for p in ps:
        c = hypr_colors(p)
        v = p["variant"]
        # lua (hyprland 0.55+)
        lua = [f"-- {HEADER.format(v=v, app='hyprland')}",
               f"-- copy to ~/.config/hypr/livery-{v}.lua and add require(\"livery-{v}\") to hyprland.lua",
               "-- misc.background_color shows only with misc.disable_hyprland_logo = true", "",
               "hl.config({"]
        lua += [f'    ["{k}"] = "{val}",' for k, val in c.items()]
        lua += ["})", ""]
        write(f"hyprland/livery-{v}.lua", "\n".join(lua))
        # hyprlang (before 0.55)
        conf = [f"# {HEADER.format(v=v, app='hyprland (before 0.55)')}",
                f"# copy to ~/.config/hypr/ and add `source = ~/.config/hypr/livery-{v}.conf` to hyprland.conf", ""]
        sections = {}
        for k, val in c.items():
            parts = k.split(".")
            sec = parts[0]
            key = ".".join(parts[1:])
            if sec == "decoration":
                sec, key = "decoration:shadow", parts[2]
            if sec == "group" and parts[1] == "groupbar":
                sec, key = "group:groupbar", ".".join(parts[2:])
            sections.setdefault(sec, []).append((key, val))
        for sec, items in sections.items():
            for key, val in items:
                conf.append(f"{sec.replace(':', ':')}:{key} = {val}")
        write(f"hyprland/livery-{v}.conf", "\n".join(conf) + "\n")


# steam (millennium) -------------------------------------------------------
# hand-written css and js live in templates/steam; build.py writes the token
# files (one per variant), the fonts sheet and skin.json, then copies the rest.

import base64
import shutil


def steam_shared_tokens():
    css = (ROOT / "palette" / "livery.css").read_text()
    m = re.search(r":root\s*\{(.*?)\n\}", css, re.S)
    return [l.strip() for l in m.group(1).splitlines() if l.strip().startswith("--livery-")]


def steam_tokens(p, shared):
    lines = [f"/* {HEADER.format(v=p['variant'], app='steam')} */", ":root:root {"]
    lines += [f"    {l}" for l in shared]
    for k, v in TOKENS["themes"][p["variant"]].items():
        lines.append(f"    --livery-{k.replace('.', '-')}: {v};")
    extra = {
        "selection": p["selection"],
        "ansi-cyan": p["derived.cyan"],
        "scheme": "light" if p["is_light"] else "dark",
        "scrim": "rgba(0, 0, 0, 0.6)" if not p["is_light"] else "rgba(11, 11, 12, 0.32)",
        "lift": "rgba(236, 234, 228, 0.06)" if not p["is_light"] else "rgba(11, 11, 12, 0.05)",
        "lift-strong": "rgba(236, 234, 228, 0.1)" if not p["is_light"] else "rgba(11, 11, 12, 0.09)",
    }
    if p["variant"] in ("dark", "night"):
        # white specks only, 16%, so the asphalt stays dark (alpha = 3.2 R - 1.9)
        svg = ("<svg xmlns='http://www.w3.org/2000/svg' width='240' height='240'>"
               "<filter id='g'><feTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='2' stitchTiles='stitch'/>"
               "<feColorMatrix values='0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  .512 0 0 0 -.304'/></filter>"
               "<rect width='100%' height='100%' filter='url(%23g)'/></svg>")
        extra["grain-image"] = f'url("data:image/svg+xml,{svg}")'

    for k, v in extra.items():
        lines.append(f"    --livery-steam-{k}: {v};")
    lines.append(f"    color-scheme: {extra['scheme']};")
    lines.append("}")
    return "\n".join(lines) + "\n"


def steam_fonts():
    fonts = ROOT / "templates" / "steam" / "fonts"
    faces = [("Geist", 300, "Geist-Light.woff2"), ("Geist", 400, "Geist-Regular.woff2"),
             ("Geist", 500, "Geist-Medium.woff2"), ("Geist", 600, "Geist-Medium.woff2"),
             ("Geist Mono", 400, "GeistMono-Regular.woff2")]
    out = ["/* Geist and Geist Mono, SIL Open Font License 1.1 (fonts/OFL.txt). generated */"]
    for fam, w, f in faces:
        data = base64.b64encode((fonts / f).read_bytes()).decode()
        out.append(f'@font-face {{ font-family: "{fam}"; font-weight: {w}; font-style: normal; '
                   f'font-display: swap; src: url(data:font/woff2;base64,{data}) format("woff2"); }}')
    return "\n".join(out) + "\n"


def build_steam(ps):
    src = ROOT / "templates" / "steam"
    dst = OUT / "steam"
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns("skin.base.json", "*.woff2"))
    shared = steam_shared_tokens()
    for p in ps:
        write(f"steam/variants/{p['variant']}.css", steam_tokens(p, shared))
    write("steam/fonts.css", steam_fonts())
    skin = json.loads((src / "skin.base.json").read_text())
    skin["Conditions"]["Variant"]["values"] = {
        TITLE[p["variant"]]: {"TargetCss": {"affects": [".*"], "src": f"variants/{p['variant']}.css"}}
        for p in ps
    }
    write("steam/skin.json", json.dumps(skin, indent=4) + "\n")


def build_stint():
    """the max stint plugin: frontend/stint.js wrapped in Millennium's plugin
    loader (the same code its build tool emits), into .millennium/Dist"""
    src = ROOT / "plugins" / "livery-stint"
    front = src / "frontend"
    body = (front / "stint.js").read_text().replace("export default async function main()", "const main = async function ()")
    head = (front / "millennium-head.js").read_text().replace("__NAME__", "livery-stint")
    tail = (front / "millennium-tail.js").read_text()
    dist = src / ".millennium" / "Dist"
    dist.mkdir(parents=True, exist_ok=True)
    (dist / "index.js").write_text(head + "let PluginEntryPointMain=function(){" + body + "\nreturn {default:main};\n" + tail)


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
    build_luciole_config()
    build_icons(ps)
    build_discord(ps)
    build_vscode(ps)
    build_neovim(ps)
    build_bat_delta(ps)
    build_btop(ps)
    build_fzf(ps)
    build_firefox(ps)
    build_niri(ps)
    build_hyprland(ps)
    build_steam(ps)
    build_stint()
    (ROOT / "palette" / "contrast.md").write_text("# contrast on bg.ground (WCAG)\n\n" + report(ps) + "\n")
    print(report(ps))


if __name__ == "__main__":
    main()
