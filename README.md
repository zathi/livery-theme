# livery-theme

App themes built on [livery](https://github.com/zathi/livery). Five variants, one source: dark, light, high-contrast, night and oled.

![livery-theme preview](preview.png)

## livery and livery-theme

[livery](https://github.com/zathi/livery) is a design system: a set of colours, type, spacing, motion and rules for building calm interfaces. Its ground is matte asphalt, light only means state, and colour is a flag (red critical, yellow caution, green ok, blue information, purple selection and focus). Small racing references sit in the details, never literally. It ships as tokens, in five variants.

livery-theme takes those tokens and turns them into themes for apps you already use, the way Catppuccin does for its palette. One build script reads livery's palette and writes every theme, so when livery changes, all of them follow.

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
