# Installing livery-theme

Every theme here is a plain file or folder. You copy it to the place your app reads themes from, then pick it in the app. Nothing needs Nix; if you do use Nix, each section ends with the home-manager option, and [Nix](#nix) covers the module.

## Getting the files

Pick one:

- **A release.** Open [the latest release](https://github.com/zathi/livery-theme/releases/latest) and download `livery-theme-all.zip` (every app), or only the zip of the app you want (`livery-zed.zip`, `livery-steam.zip`, and so on). The VS Code extension is there as `livery-vscode.vsix`, and the Steam plugin as `livery-stint.zip`.
- **The repository.** On GitHub, Code > Download ZIP, or `git clone https://github.com/zathi/livery-theme`. The ready files are in `themes/`; you do not need to build anything.

## Picking a variant

There are five variants of every theme: `dark`, `light`, `high-contrast`, `night` and `oled`. Files carry the variant in their name, like `livery-dark.theme`; where one file holds all five (Zed, VS Code, delta, Steam), you pick the variant inside the app.

Editors (Zed, VS Code, Neovim, bat) also have a **quiet** version: code in neutrals only, colour kept for errors, warnings, diffs and selection. It is named `livery-dark-quiet`, or `livery dark quiet` in theme pickers.

In the paths below, `~` is your home folder. On Windows, `%APPDATA%` is `C:\Users\<you>\AppData\Roaming` and `%USERPROFILE%` is `C:\Users\<you>`.

---

## Zed

Works on Linux, macOS and Windows.

1. Copy `themes/zed/livery.json` (and `livery-quiet.json` if you want the quiet version) to Zed's themes folder:
   - Linux and macOS: `~/.config/zed/themes/`
   - Windows: `%APPDATA%\Zed\themes\`
2. In Zed, open the theme selector (`zed: toggle theme selector`) and pick `livery dark`, or any other variant.

Paths from [Zed's theme docs](https://zed.dev/docs/themes).

- **Update:** copy the new files over the old ones; Zed reloads them.
- **Uninstall:** delete the two files and pick another theme.
- **With Nix:** `livery.zed.enable = true;` puts both files in place and selects the theme in `programs.zed-editor`.

A Zed extension (install from Zed's extension list) is planned; until then, the theme folder is the way.

## VS Code

Works on Linux, macOS and Windows, and in editors built on VS Code that install `.vsix` files (VSCodium, Cursor).

1. Download `livery-vscode.vsix` from [the latest release](https://github.com/zathi/livery-theme/releases/latest).
2. In VS Code: Extensions view > `...` menu > Install from VSIX..., and pick the file. Or run `code --install-extension livery-vscode.vsix`.
3. Preferences > Theme > Color Theme, then `livery dark` (or `livery dark quiet`, or another variant).

Without the release file, copy the folder `themes/vscode` to the extensions folder as `livery-theme` and restart VS Code:

- Linux and macOS: `~/.vscode/extensions/livery-theme`
- Windows: `%USERPROFILE%\.vscode\extensions\livery-theme`

- **Update:** install the new `.vsix` over the old one.
- **Uninstall:** Extensions view > livery > Uninstall.
- **With Nix:** `livery.vscode.enable = true;` adds the extension to `programs.vscode.profiles.default` and selects it.

## Neovim

Works on every system Neovim runs on.

Add the folder `themes/neovim` to your runtimepath, then set the colour scheme.

- lazy.nvim: `{ dir = "/path/to/livery-theme/themes/neovim" }`
- without a plugin manager: copy `themes/neovim/colors/*.lua` to the `colors` folder of your config (Linux and macOS: `~/.config/nvim/colors/`; Windows: `%LOCALAPPDATA%\nvim\colors\`)

Then `:colorscheme livery-dark`, or put `vim.cmd.colorscheme("livery-dark")` in your config. Quiet: `livery-dark-quiet`.

- **Update:** replace the files.
- **Uninstall:** remove the folder or files and the `colorscheme` line.
- **With Nix:** `livery.neovim.enable = true;` adds a plugin to `programs.neovim.plugins` and sets the colour scheme.

## Ghostty

Works on Linux and macOS (Ghostty has no Windows version).

1. Copy `themes/ghostty/livery-dark` (or another variant) to `~/.config/ghostty/themes/`.
2. In Ghostty's config file, add `theme = livery-dark`, then reload the config.

Path from [Ghostty's theme docs](https://ghostty.org/docs/features/theme).

- **Update:** replace the file.
- **Uninstall:** remove the file and the `theme` line.
- **With Nix:** `livery.ghostty.enable = true;` puts the file in place and sets it in `programs.ghostty`.

## Luciole

Linux. Luciole has no theme code, so livery reaches it in four places: colours, its own preferences, the interface font and the icon theme.

1. **Colours.** Copy `themes/luciole/livery-dark.toml` (or another variant) to `~/.config/luciole/colors.toml`.
2. **Preferences.** Copy `themes/luciole/config.toml` to `~/.config/luciole/config.toml`: livery corner radii (`corner_radius_scale = 1.65`), compact density, compact menus and a 24 h clock. If you already have a `config.toml`, copy only the `[browser]` keys you want into yours. Luciole never writes this file; whatever you change in its Settings goes to `settings.toml` and wins over it.
3. **Font.** Luciole uses your GTK interface font. Install [Geist](https://vercel.com/font) and pick it (Geist 10) in GNOME Settings > Appearance, GNOME Tweaks > Fonts, or `gtk-font-name="Geist 10"` in `~/.config/gtk-3.0/settings.ini`.
4. **Icons.** Install the [livery icon theme](#icons) and select it.
5. Restart Luciole.

- **Update:** replace the files.
- **Uninstall:** remove `colors.toml` and the livery keys in `config.toml`.
- **With Nix:** `livery.luciole.enable = true;` writes `colors.toml` and `config.toml` (set `livery.luciole.preferences = false;` to keep your own `config.toml`). `livery.icons.enable` and `livery.font.enable` cover steps 3 and 4.

## Icons

A freedesktop icon theme drawn from [Lucide](https://lucide.dev) (ISC) at livery's strokes: 1.25 px at 16, up to 4 px at 256. Two themes: `livery` (chalk lines, for dark variants) and `livery-light` (asphalt lines). Covers folders, places, drives, common file types and the toolbar actions; anything else falls back to Adwaita. Apps that read the colour scheme of the icon theme, like Luciole, recolour the lines from their own palette. Linux.

1. Copy `themes/icons/livery` and `themes/icons/livery-light` into `~/.local/share/icons/`.
2. Select `livery` (or `livery-light`) in GNOME Tweaks > Appearance > Icons, or `gtk-icon-theme-name="livery"` in `~/.config/gtk-3.0/settings.ini`, or `gsettings set org.gnome.desktop.interface icon-theme livery`.
3. Restart the apps.

- **Update:** replace both folders.
- **Uninstall:** pick another icon theme and delete the folders.
- **With Nix:** `livery.icons.enable = true;` installs both and selects the one that matches your variant.

## Discord

A flavour of [system24](https://github.com/refact0r/system24), for client mods that load CSS themes: Vencord, Vesktop and BetterDiscord. Works on Linux, macOS and Windows.

1. In Discord, open the mod's settings: Vencord or Vesktop: Settings > Themes > Open Themes Folder. BetterDiscord: Settings > Themes > Open Themes Folder.
2. Copy `themes/discord/livery-dark.theme.css` (or another variant) into that folder.
3. Switch it on in the same Themes page.

- **Update:** replace the file; the mod reloads it.
- **Uninstall:** switch it off and delete the file.
- **With Nix:** `livery.discord.enable = true;` writes it to Vesktop's and Vencord's theme folders.

## GTK

GTK 3, GTK 4 and libadwaita apps, on Linux.

1. Copy `themes/gtk/livery-dark/gtk-3.0/gtk.css` to `~/.config/gtk-3.0/gtk.css`, and `themes/gtk/livery-dark/gtk-4.0/gtk.css` to `~/.config/gtk-4.0/gtk.css`. If you already have those files, back them up first.
2. Set your desktop's appearance to dark (or light, for the light variant), then restart the apps.

- **Update:** replace the two files.
- **Uninstall:** delete them, or put your backups back.
- **With Nix:** `livery.gtk.enable = true;` writes both files and sets the dark or light preference.

## bat

Works on Linux, macOS and Windows.

1. Copy `themes/bat/livery-dark.tmTheme` (or any variant; all are fine together) to `$(bat --config-dir)/themes/`. Run `bat --config-dir` to see the folder on your system.
2. Run `bat cache --build`.
3. Use `--theme=livery-dark`, or put `--theme="livery-dark"` in bat's config file (`bat --config-file` shows where it is).

Steps from [bat's README](https://github.com/sharkdp/bat#adding-new-themes).

- **Update:** replace the files and run `bat cache --build` again.
- **Uninstall:** delete the files and run `bat cache --build`.
- **With Nix:** `livery.bat.enable = true;` adds the theme to `programs.bat.themes` and selects it.

## delta

Works wherever git and delta do. Needs the [bat](#bat) theme of the same variant, which delta uses for syntax.

1. Copy `themes/delta/livery.gitconfig` somewhere it can stay, for example next to your `.gitconfig`.
2. In `~/.gitconfig` (Windows: `%USERPROFILE%\.gitconfig`), add:

   ```ini
   [include]
       path = /path/to/livery.gitconfig
   [delta]
       features = livery-dark
   ```

- **Update:** replace `livery.gitconfig`.
- **Uninstall:** remove the two blocks.
- **With Nix:** `livery.delta.enable = true;` includes it through `programs.git.includes`.

## fzf

Works wherever fzf does.

- bash or zsh: add `source /path/to/themes/fzf/livery-dark.sh` to `~/.bashrc` or `~/.zshrc`.
- fish: add `source /path/to/themes/fzf/livery-dark.fish` to `~/.config/fish/config.fish`.
- PowerShell on Windows: copy the `--color=...` part of `livery-dark.sh` and set it as the `FZF_DEFAULT_OPTS` environment variable.

- **Update:** replace the file.
- **Uninstall:** remove the line.
- **With Nix:** `livery.fzf.enable = true;` adds the colours to `programs.fzf.defaultOptions`.

## btop

Works on Linux and macOS. (btop has no Windows version; btop4win is a separate app.)

1. Copy `themes/btop/livery-dark.theme` (or another variant) to `~/.config/btop/themes/`.
2. In btop, press `o` (options) and pick `livery-dark` under Color theme.

Path from [btop's README](https://github.com/aristocratos/btop#themes).

- **Update:** replace the file.
- **Uninstall:** remove the file and pick another theme.
- **With Nix:** `livery.btop.enable = true;` puts the file in place and selects it in `programs.btop`.

## Firefox

Works on Linux, macOS and Windows.

Firefox only installs signed add-ons for good, and these themes are not yet published on addons.mozilla.org. Until they are, load one for the current session:

1. Open `about:debugging#/runtime/this-firefox`.
2. Load Temporary Add-on..., then pick `themes/firefox/livery-dark/manifest.json` (or another variant).

It stays until Firefox restarts. In Firefox Developer Edition or Nightly, you can keep it for good: set `xpinstall.signatures.required` to `false` in `about:config`, zip the contents of the variant folder, and install the zip from `about:addons` > gear > Install Add-on From File.

- **Uninstall:** `about:addons` > Themes > remove, or just restart for the temporary one.
- **With Nix:** not installed by the module, because Firefox wants signed add-ons.

## niri

Linux only.

- niri 25.11 or later: copy `themes/niri/livery-dark.kdl` to `~/.config/niri/` and add `include "livery-dark.kdl"` at the end of `config.kdl`.
- Older niri: paste the blocks from the file into `config.kdl`.

- **Update:** replace the file.
- **Uninstall:** remove the file and the `include` line.
- **With Nix:** `livery.niri.enable = true;` writes `~/.config/niri/livery.kdl`; add `include "livery.kdl"` yourself.

## Hyprland

Linux only.

- Hyprland 0.55 or later: copy `themes/hyprland/livery-dark.lua` to `~/.config/hypr/` and add `require("livery-dark")` to `hyprland.lua`.
- Older Hyprland: copy `livery-dark.conf` and add `source = ~/.config/hypr/livery-dark.conf` to `hyprland.conf`.

- **Update:** replace the file.
- **Uninstall:** remove the file and the line.
- **With Nix:** `livery.hyprland.enable = true;` writes `livery.lua` and `livery.conf`; add the `require` or `source` line yourself.

## Steam

The Steam theme runs on [Millennium](https://steambrew.app), a loader for themes and plugins in the Steam client. Millennium 3.7 or later is needed. Millennium runs on **Windows** and **Linux**; it does not support macOS, so on a Mac the Steam theme cannot be used.

### 1. Install Millennium

- **Windows:** download the installer from [steambrew.app](https://steambrew.app) and run it with Steam closed.
- **Linux:** follow [Millennium's install guide](https://docs.steambrew.app/users/getting-started/installation): an install script for most distributions, the AUR package on Arch, and `steamWithMillennium` on NixOS. Millennium does not support Steam from Flatpak or Snap, or ARM machines.

Open Steam once after installing, so Millennium makes its folders.

### 2. Put the theme in place

Unzip `livery-steam.zip` into Millennium's themes folder (it holds one folder, `livery`), or copy the folder `themes/steam` there and name it `livery`:

- Windows: `millennium\themes\livery` inside your Steam folder, usually `C:\Program Files (x86)\Steam\millennium\themes\livery`
- Linux: `~/.steam/steam/millennium/themes/livery`

Folders from [Millennium's docs](https://docs.steambrew.app/users/getting-started/structure).

### 3. Pick it

In Steam: Steam menu > Millennium > Themes, choose **livery**, and let Steam reload. The theme's options are on the same page, under livery:

- **Variant:** Dark, Light, High Contrast, Night or OLED.
- **Grain:** the fine grain on the ground (Dark and Night).
- **Hold to confirm:** the last uninstall or delete key asks to be held.
- **Racing details:** the small details that show only when something happens. Off keeps Steam quiet.

Round, see-through menu corners need Linux. On Windows, Steam's menu windows keep their square corners; everything else looks the same.

### 4. Optional: the stint plugin

`livery-stint` is a small Millennium plugin: after two hours straight in one game, it sends one system notification suggesting a stretch. Once per session, never again until you stop playing.

1. Unzip `livery-stint.zip` into Millennium's plugins folder (it holds one folder, `livery-stint`), or copy the folder `plugins/livery-stint` there:
   - Windows: `millennium\plugins\livery-stint` inside your Steam folder, usually `C:\Program Files (x86)\Steam\millennium\plugins\livery-stint`
   - Linux: `~/.local/share/millennium/plugins/livery-stint`
2. Steam menu > Millennium > Plugins, switch **livery stint** on, and let Steam reload.

On Linux it notifies through your desktop's notifications; on Windows, through the Windows notification centre.

- **Update:** replace the folders, then restart Steam.
- **Uninstall:** pick another theme (or none) and switch the plugin off in Millennium, then delete the folders.
- **With Nix:** `livery.steam.enable = true;` links the theme to `~/.steam/steam/millennium/themes/livery`; add `livery.steam.stint.enable = true;` for the plugin. Pick the theme and switch the plugin on in Millennium as above.

---

## Nix

The flake has a home-manager module that puts every theme in place and, where the app has a home-manager module, selects it. It works on Linux and macOS (apps that are Linux only are skipped on a Mac by the apps' own modules).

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
  steam.stint.enable = true;   # the Steam plugin, off by default
  font.enable = true;          # Geist 10 as the GTK font, off by default
};
```

| App | What the module does |
|---|---|
| Zed, Ghostty, btop | theme file in place, and the theme selected when `programs.<app>` is used |
| VS Code | the extension added to `programs.vscode.profiles.default` and selected |
| Neovim | a plugin added to `programs.neovim.plugins` with `colorscheme` |
| bat | `programs.bat.themes`, selected |
| delta | gitconfig included through `programs.git.includes` |
| fzf | colours added to `programs.fzf.defaultOptions` |
| GTK | `gtk-3.0/gtk.css` and `gtk-4.0/gtk.css`, and the dark or light preference |
| Luciole | `colors.toml` and, unless `luciole.preferences = false`, `config.toml` |
| Icons | the icon theme in `gtk.iconTheme`, `livery` or `livery-light` by variant |
| Font (`font.enable`, off by default) | Geist 10 in `gtk.font` |
| Discord (Vesktop and Vencord) | the file in its config folder |
| Steam | the theme in `~/.steam/steam/millennium/themes/livery`; with `steam.stint.enable`, the plugin in `~/.local/share/millennium/plugins/livery-stint`. Pick both in Millennium |
| niri, Hyprland | `~/.config/niri/livery.kdl` and `~/.config/hypr/livery.lua` (and `.conf`). Add the `include` or `require` line yourself |
| Firefox | not installed, because Firefox wants signed add-ons |
