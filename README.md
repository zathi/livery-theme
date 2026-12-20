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
