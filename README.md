# livery-theme

App themes built on [livery](https://github.com/mathiasdavilaa/livery). Five variants, one source: dark, light, high-contrast, night and oled.

![livery-theme preview](preview.png)

## Ports

| App | File | Install |
|---|---|---|
| Zed | `themes/zed/livery.json` | copy to `~/.config/zed/themes/`, then pick `livery dark` in the theme selector. Want code without colour? Use `livery-quiet.json` instead |
| Ghostty | `themes/ghostty/livery-<variant>` | copy to `~/.config/ghostty/themes/`, then `theme = livery-dark` |
| GTK 3, GTK 4, libadwaita | `themes/gtk/livery-<variant>/` | copy `gtk-3.0/gtk.css` and `gtk-4.0/gtk.css` into `~/.config/` |
| Luciole | `themes/luciole/livery-<variant>.toml` | copy to `~/.config/luciole/colors.toml` |
| Discord (system24) | `themes/discord/livery-<variant>.theme.css` | put in your Vencord or BetterDiscord themes folder |

## How colour works here

livery's rule is that colour is a flag: red critical, yellow caution, green ok, blue information, purple selection and focus. The themes keep it.

- Code gets a faint hue for context: functions lean blue, types lean purple, strings lean green, numbers lean amber. Keywords are bright and bold, comments and punctuation are quiet. Full strength colour is kept for errors, warnings, diffs, links and selection, so a flag still stands out. Every syntax colour passes 4.5:1.
- Editors also ship a quiet version, for people who want code in neutrals only.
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
