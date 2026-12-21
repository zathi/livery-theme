# livery-theme

App themes built on [livery](https://github.com/zathi/livery). Five variants, one source: dark, light, high-contrast, night and oled.

![livery-theme preview](preview.png)

## Ports

| App | File | Install |
|---|---|---|
| Zed | `themes/zed/livery.json` | copy to `~/.config/zed/themes/`, then pick `livery dark` in the theme selector. Want code without colour? Use `livery-quiet.json` instead |
| Ghostty | `themes/ghostty/livery-<variant>` | copy to `~/.config/ghostty/themes/`, then `theme = livery-dark` |
| GTK 3, GTK 4, libadwaita | `themes/gtk/livery-<variant>/` | copy `gtk-3.0/gtk.css` and `gtk-4.0/gtk.css` into `~/.config/` |
| Luciole | `themes/luciole/livery-<variant>.toml` | copy to `~/.config/luciole/colors.toml` |
| Discord (system24) | `themes/discord/livery-<variant>.theme.css` | put in your Vencord or BetterDiscord themes folder |
| VS Code | `themes/vscode/` | copy the folder to `~/.vscode/extensions/livery-theme`, restart, then pick `livery dark` (or `livery dark quiet`) |
| Neovim | `themes/neovim/` | add the folder to your runtimepath (lazy.nvim: `{ dir = "/path/to/themes/neovim" }`), then `:colorscheme livery-dark` |
| bat | `themes/bat/livery-<variant>.tmTheme` | copy to `$(bat --config-dir)/themes/`, run `bat cache --build`, then `--theme=livery-dark` |
| delta | `themes/delta/livery.gitconfig` | include it in `~/.gitconfig` and set `features = livery-dark` under `[delta]` (needs the bat theme) |
| fzf | `themes/fzf/livery-<variant>.sh` or `.fish` | source it from your shell config |
| btop | `themes/btop/livery-<variant>.theme` | copy to `~/.config/btop/themes/`, then pick it in options |
| Firefox | `themes/firefox/livery-<variant>/` | `about:debugging` > load temporary add-on > `manifest.json`. A permanent install needs the add-on signed on addons.mozilla.org |
| niri | `themes/niri/livery-<variant>.kdl` | niri 25.11+: copy to `~/.config/niri/` and add `include "livery-dark.kdl"` at the end of `config.kdl`. Older niri: paste the blocks |
| Hyprland | `themes/hyprland/livery-<variant>.lua` (0.55+) or `.conf` (older) | copy to `~/.config/hypr/`, then `require("livery-dark")` in `hyprland.lua`, or `source = ~/.config/hypr/livery-dark.conf` |
| Steam (Millennium) | `themes/steam/` | copy the folder to `~/.steam/steam/millennium/themes/livery` (Windows: `Steam/millennium/themes/livery`), then pick livery in Millennium's settings |

## Steam

The Steam theme needs [Millennium](https://steambrew.app) 3.7 or later. Most of Steam's client paints with fixed colours, so `js/palette.js` reads Steam's own stylesheets and writes a recoloured copy of every rule that sets a colour, mapped to livery's tokens by role (ground, panel, control, text, line) and by flag (red critical, yellow caution, green ok; Steam's blue becomes neutral ground, and purple where it marks selection or focus). It never names a hashed class, so it follows Steam's updates by itself. It also points Steam's colour ramps at livery, then styles the parts by hand with the readable class names Millennium maps to Steam's current ones: library, game page, downloads, friends and chat, settings, menus, dialogs, notifications, sign-in, and the store and community pages. Big Picture is not covered yet.

Settings, in Millennium's theme settings under "livery":

- **Variant**: Dark, Light, High Contrast, Night or OLED
- **Grain**: the asphalt grain on the ground (Dark and Night only)
- **Hold to confirm**: the last uninstall or delete key, in Steam's own confirmation dialog, asks for a hold; the menu item that opens the dialog stays a plain click. The first press arms the key: it says "hold to uninstall" (in the client's language) and three sectors drain over 3 s. Then you hold it for 1.82 s. Letting go early cancels, and Esc disarms
- **Racing details**: small details that show only when something happens
  - rain light: offline
  - pit limiter: a throttled download
  - parc fermé: Play locked while the game updates
  - chequer: a finished download
  - five lights: pressing Play turns the key into the gantry, five red points light and go out, then the key lights green
  - heartbeat: a running game's point in the library list beats slowly
  - purple: a rare achievement
  - sectors: achievement progress in three segments
  - personal best: a purple point by "Last played" when the last session was that game's longest. Steam keeps no per-session history, so the theme keeps the last ten session lengths per game in the client's local storage, from when a game starts and stops; the first session never shows it
  - garage 56: a small "56" chip on games that run a beta branch
  - timing tower: in the friends list, friends in a game rise to the top of their group
  - position lights: what waits in the download queue
  - knockout: games that are not installed

Play is neutral chalk, like every main action in livery, and lights green only while the game runs.

Menus are livery's menu part: a rounded panel with a hairline edge, rows inset with their own corners, separators inset and checks in chalk. Most of Steam's menus (the title bar menus, the nav menus, the account menu, submenus) open as small windows of their own, which Steam makes opaque on Linux; `js/livery.js` asks Steam to make those windows composited, the same kind it uses for its toasts, so their corners are truly see-through. The few menu windows Steam has already made when the theme loads are made again, hidden, the moment the theme starts; a menu window that somehow stays opaque keeps square corners rather than show black ones. Controls follow livery's parts too: the toggle is the key in a slot, checkboxes are 18 px with r5, the danger key is deep red with soft red words, tooltips and tabs are panels and pills.

![livery for steam](themes/steam/assets/splash.png)

## Nix (home-manager)

```nix
# flake.nix
inputs.livery-theme.url = "github:zathi/livery-theme";

# in your home-manager modules
imports = [ inputs.livery-theme.homeModules.default ];

livery = {
  enable = true;
  variant = "dark";    # dark, light, high-contrast, night, oled
  syntax = "muted";    # muted or quiet, for zed, vs code, neovim and bat
  # every app follows livery.enable; switch one off with e.g.
  # gtk.enable = false;
};
```

What it does per app:

| App | How |
|---|---|
| Zed, Ghostty, btop | theme file in place, and the theme is selected when `programs.<app>` is used |
| VS Code | the extension is added to `programs.vscode.profiles.default` and selected |
| Neovim | a plugin is added to `programs.neovim.plugins` with `colorscheme` |
| bat | `programs.bat.themes`, selected |
| delta | gitconfig included through `programs.git.includes` |
| fzf | colours added to `programs.fzf.defaultOptions` |
| GTK | writes `gtk-3.0/gtk.css` and `gtk-4.0/gtk.css`, and sets the dark or light preference |
| Luciole, Discord (Vesktop and Vencord) | the file in its config folder |
| Steam | the theme folder in `~/.steam/steam/millennium/themes/livery`. The variant is picked in Millennium's settings |
| niri, Hyprland | `~/.config/niri/livery.kdl` and `~/.config/hypr/livery.lua` (+ `.conf`). Add the `include` or `require` line yourself |

Firefox themes are not installed by the module, because Firefox wants signed add-ons.

## How colour works here

livery's rule is that colour is a flag: red critical, yellow caution, green ok, blue information, purple selection and focus. The themes keep it.

- Code gets a faint hue for context: functions lean blue, types lean purple, strings lean green, numbers lean amber. Keywords are bright and bold, comments and punctuation are quiet. Full strength colour is kept for errors, warnings, diffs, links and selection, so a flag still stands out. Every syntax colour passes 4.5:1.
- Editors (Zed, VS Code, Neovim, bat) also ship a quiet version, for people who want code in neutrals only.
- In niri and Hyprland the focused window is purple, a window asking for you is red, and everything else is a quiet line.
- In btop, load and heat are signals: calm while low, caution then critical when they need you. Everything else there is data and stays neutral.
- Purple is the cursor, the focus ring and the selection, everywhere.
- The main button is neutral (chalk on asphalt), like in livery.
- Terminals need 16 colours. The normal ones are livery's flags, the bright ones are livery's high contrast flags, and cyan, the one colour livery has no flag for, sits halfway between ok and info.

## Build

```sh
python3 build.py
```

`palette/livery.json` is a copy of livery's `dist/livery.json`. Update it from livery, run the build, and every theme follows. `palette/contrast.md` lists the contrast of each variant.

## Credits

The Discord theme is a flavor of [system24](https://github.com/refact0r/system24) by refact0r (MIT).

## License

MIT
