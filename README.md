# livery-theme

App themes built on [livery](https://github.com/zathi/livery). Five variants, one source: dark, light, high-contrast, night and oled.

![livery-theme preview](preview.png)

## Apps

Every app below has a step by step guide in [INSTALLATION.md](INSTALLATION.md): where the file goes on each system, how to pick it, how to update and remove it. Click an app to go straight to its guide.

| App | Systems | What you need | Variants | Install |
|---|---|---|---|---|
| Zed | Linux, macOS, Windows | Zed | 5, plus quiet | [Zed](INSTALLATION.md#zed) |
| VS Code | Linux, macOS, Windows | VS Code, or an editor that installs `.vsix` | 5, plus quiet | [VS Code](INSTALLATION.md#vs-code) |
| Neovim | Linux, macOS, Windows | Neovim | 5, plus quiet | [Neovim](INSTALLATION.md#neovim) |
| Ghostty | Linux, macOS | Ghostty | 5 | [Ghostty](INSTALLATION.md#ghostty) |
| Luciole | Linux | Luciole | 5 | [Luciole](INSTALLATION.md#luciole) |
| Discord | Linux, macOS, Windows | Vencord, Vesktop or BetterDiscord | 5 | [Discord](INSTALLATION.md#discord) |
| GTK 3, GTK 4, libadwaita | Linux | nothing else | 5 | [GTK](INSTALLATION.md#gtk) |
| Icons | Linux | a desktop that reads freedesktop icon themes | 2: livery, livery-light | [Icons](INSTALLATION.md#icons) |
| bat | Linux, macOS, Windows | bat | 5, plus quiet | [bat](INSTALLATION.md#bat) |
| delta | Linux, macOS, Windows | delta, and the bat theme | 5 | [delta](INSTALLATION.md#delta) |
| fzf | Linux, macOS, Windows | fzf | 5 | [fzf](INSTALLATION.md#fzf) |
| btop | Linux, macOS | btop | 5 | [btop](INSTALLATION.md#btop) |
| Firefox | Linux, macOS, Windows | nothing else (loads as a temporary add-on until it is signed) | 5 | [Firefox](INSTALLATION.md#firefox) |
| niri | Linux | niri | 5 | [niri](INSTALLATION.md#niri) |
| Hyprland | Linux | Hyprland | 5 | [Hyprland](INSTALLATION.md#hyprland) |
| Steam | Linux, Windows | [Millennium](https://steambrew.app) 3.7 or later; the stint plugin is optional | 5, picked in Millennium | [Steam](INSTALLATION.md#steam) |

Using Nix? One home-manager module installs all of them: see [Nix](INSTALLATION.md#nix).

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
  - five lights: pressing Play turns the key into the gantry, five red points light and go out, then the key lights green
  - heartbeat: a running game's point in the library list beats twice a second, at 60 bpm
  - personal best: by "Last played", the last session's time in green and its gap to the best in mono. Steam keeps no per-session history, so the theme keeps the last ten session lengths per game in the client's local storage; the first session never shows it
  - delta: on a game page, the play time added since your last visit, like "+3.2 h"
  - P1: a shelf sorted by hours played marks its first three games P1, P2 and P3
  - garage 56: a small "56" chip on games that run a beta branch
  - knockout: games that are not installed
  - sectors: every progress bar is three sectors
  - chequer: when a download finishes, its row shows a thin chequered strip once; in the bottom bar, the progress stays one more second with a chequered strip in place of the bar
  - yellow sector: an update that took longer than the one before it shows its time in yellow
  - tear-off: Clear All on finished downloads peels the list away
  - shift lights: the download meters (network, peak, disk) are six strokes, and flash blue once at their limit
  - position lights: what waits in the download queue
  - timing tower: Settings > Storage lists games as a tower, the largest first and the rest as a gap to it; a game that moved up since your last visit shows ▲ once
  - day ruler: Settings > Downloads draws the auto-update window on a 24 hour ruler
  - noted: a Steam Cloud conflict reads "noted, under review", not an alarm
  - kerbs: pushing a slider past its end grows a red and white kerb
  - MAX: a slider or achievement count at 100 reads MAX
  - team radio: an empty list says so in two words
  - car number: every transition takes 330 ms on livery's curve; reduced motion keeps none
  - a small orange dot on 30 September, and the red flag turns orange on the last weekend of August

Play is neutral chalk, like every main action in livery, and lights green only while the game runs.

Menus are livery's menu part: a rounded panel with a hairline edge, rows inset with their own corners, separators inset and checks in chalk. Most of Steam's menus (the title bar menus, the nav menus, the account menu, submenus) open as small windows of their own, which Steam makes opaque on Linux; `js/livery.js` asks Steam to make those windows composited, the same kind it uses for its toasts, so their corners are truly see-through. On Windows the theme leaves Steam's menu windows as they are, so menus there have square corners and everything else the same. The few menu windows Steam has already made when the theme loads are made again, hidden, the moment the theme starts; a menu window that somehow stays opaque keeps square corners rather than show black ones. Controls follow livery's parts too: the toggle is the key in a slot, checkboxes are 18 px with r5, the danger key is deep red with soft red words, tooltips and tabs are panels and pills.

The optional **livery stint** plugin (`plugins/livery-stint`) sends one system notification after two hours straight in one game. Install steps for the theme and the plugin are in [INSTALLATION.md](INSTALLATION.md#steam).

![livery for steam](themes/steam/assets/splash.png)

## Nix

The flake has a home-manager module (`livery.enable`, one switch per app, and `livery.steam.stint.enable` for the Steam plugin). Setup and what it does per app: [INSTALLATION.md](INSTALLATION.md#nix).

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
