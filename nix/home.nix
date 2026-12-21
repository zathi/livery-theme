# livery home-manager module. one switch for everything, one per app to opt out.
{ livery }:
{ config, lib, pkgs, ... }:

let
  inherit (lib) mkOption mkEnableOption mkIf mkMerge types optionalString;
  cfg = config.livery;
  themes = "${livery}/themes";

  v = cfg.variant;
  quiet = optionalString (cfg.syntax == "quiet") "-quiet";
  name = "livery-${v}";
  editorName = "livery-${v}${quiet}";
  isLight = v == "light";

  # every app follows livery.enable unless it is switched off on its own
  appOption = app: {
    enable = mkOption {
      type = types.bool;
      default = cfg.enable;
      defaultText = lib.literalExpression "config.livery.enable";
      description = "Whether to theme ${app} with livery.";
    };
  };

  apps = [ "zed" "ghostty" "gtk" "luciole" "discord" "vscode" "neovim" "bat" "delta" "fzf" "btop" "niri" "hyprland" "steam" "icons" ];

  # fzf colours come from the generated shell file, so there is one source
  fzfLine = lib.findFirst (l: lib.hasPrefix "export FZF_DEFAULT_OPTS" l) ""
    (lib.splitString "\n" (builtins.readFile "${themes}/fzf/${name}.sh"));
  fzfColors = lib.removeSuffix "\"" (lib.last (lib.splitString " --color=" fzfLine));

  vscodeExtension = pkgs.vscode-utils.buildVscodeExtension {
    pname = "livery-theme";
    version = "0.1.0";
    src = "${themes}/vscode";
    vscodeExtPublisher = "zathi";
    vscodeExtName = "livery-theme";
    vscodeExtUniqueId = "zathi.livery-theme";
    unpackPhase = "mkdir extension && cp -r $src/. extension/ && chmod -R u+w extension";
  };

  iconName = if isLight then "livery-light" else "livery";
  iconTheme = pkgs.runCommand "livery-icons" { } ''
    mkdir -p $out/share/icons
    cp -r ${themes}/icons/livery ${themes}/icons/livery-light $out/share/icons/
  '';

  neovimPlugin = pkgs.vimUtils.buildVimPlugin {
    pname = "livery-nvim";
    version = "0.1.0";
    src = "${themes}/neovim";
  };
in
{
  options.livery = {
    enable = mkEnableOption "livery themes for every supported app";

    variant = mkOption {
      type = types.enum [ "dark" "light" "high-contrast" "night" "oled" ];
      default = "dark";
      description = "Which livery variant to use.";
    };

    syntax = mkOption {
      type = types.enum [ "muted" "quiet" ];
      default = "muted";
      description = ''
        How much colour code gets in editors (zed, vs code, neovim, bat).
        muted: a faint hue for context. quiet: neutrals only.
      '';
    };

    font.enable = mkOption {
      type = types.bool;
      default = false;
      description = ''
        Whether to set Geist 10 as the GTK interface font. Luciole and other
        GTK apps read it from there. Off by default, since it changes every app.
      '';
    };
  } // lib.recursiveUpdate (lib.genAttrs apps appOption) {
    luciole.preferences = mkOption {
      type = types.bool;
      default = true;
      description = ''
        Whether to also write livery's Luciole config.toml (corner radius,
        compact density, compact menus, 24 h clock). Turn off to keep your own
        config.toml; colors.toml is written either way.
      '';
    };
    steam.stint.enable = mkOption {
      type = types.bool;
      default = false;
      description = ''
        Whether to install livery stint, the Millennium plugin that sends one
        system notification after two hours of one game. Enable it once in
        Millennium's plugin list after the switch.
      '';
    };
  };

  config = mkMerge [
    (mkIf cfg.zed.enable {
      xdg.configFile."zed/themes/livery.json".source = "${themes}/zed/livery.json";
      xdg.configFile."zed/themes/livery-quiet.json".source = "${themes}/zed/livery-quiet.json";
      programs.zed-editor.userSettings.theme = lib.mkDefault "livery ${v}${lib.replaceStrings [ "-" ] [ " " ] quiet}";
    })

    (mkIf cfg.ghostty.enable {
      xdg.configFile."ghostty/themes/${name}".source = "${themes}/ghostty/${name}";
      programs.ghostty.settings.theme = lib.mkDefault name;
    })

    (mkIf cfg.gtk.enable {
      xdg.configFile."gtk-3.0/gtk.css".source = "${themes}/gtk/${name}/gtk-3.0/gtk.css";
      xdg.configFile."gtk-4.0/gtk.css".source = "${themes}/gtk/${name}/gtk-4.0/gtk.css";
      dconf.settings."org/gnome/desktop/interface".color-scheme = lib.mkDefault (if isLight then "prefer-light" else "prefer-dark");
    })

    (mkIf cfg.luciole.enable {
      xdg.configFile."luciole/colors.toml".source = "${themes}/luciole/${name}.toml";
    })

    (mkIf (cfg.luciole.enable && cfg.luciole.preferences) {
      xdg.configFile."luciole/config.toml".source = "${themes}/luciole/config.toml";
    })

    (mkIf cfg.icons.enable {
      gtk.enable = lib.mkDefault true;
      gtk.iconTheme = lib.mkDefault {
        name = iconName;
        package = iconTheme;
      };
      dconf.settings."org/gnome/desktop/interface".icon-theme = lib.mkDefault iconName;
    })

    (mkIf cfg.font.enable {
      gtk.enable = lib.mkDefault true;
      gtk.font = lib.mkDefault {
        name = "Geist";
        size = 10;
        package = pkgs.geist-font;
      };
      dconf.settings."org/gnome/desktop/interface".font-name = lib.mkDefault "Geist 10";
    })

    (mkIf cfg.discord.enable {
      # vesktop and the vencord desktop patch read themes from these folders
      xdg.configFile."vesktop/themes/livery.theme.css".source = "${themes}/discord/${name}.theme.css";
      xdg.configFile."Vencord/themes/livery.theme.css".source = "${themes}/discord/${name}.theme.css";
    })

    (mkIf cfg.vscode.enable {
      programs.vscode.profiles.default = {
        extensions = [ vscodeExtension ];
        userSettings."workbench.colorTheme" = lib.mkDefault "livery ${v}${lib.replaceStrings [ "-" ] [ " " ] quiet}";
      };
    })

    (mkIf cfg.neovim.enable {
      programs.neovim.plugins = [{
        plugin = neovimPlugin;
        type = "lua";
        config = "vim.cmd.colorscheme('${editorName}')";
      }];
    })

    (mkIf cfg.bat.enable {
      programs.bat.themes.${editorName} = {
        src = "${themes}/bat";
        file = "${editorName}.tmTheme";
      };
      programs.bat.config.theme = lib.mkDefault editorName;
    })

    (mkIf cfg.delta.enable {
      xdg.configFile."git/livery.gitconfig".source = "${themes}/delta/livery.gitconfig";
      xdg.configFile."git/livery-feature.gitconfig".text = ''
        [delta]
            features = ${name}
      '';
      programs.git.includes = [
        { path = "${config.xdg.configHome}/git/livery.gitconfig"; }
        { path = "${config.xdg.configHome}/git/livery-feature.gitconfig"; }
      ];
    })

    (mkIf cfg.fzf.enable {
      programs.fzf.defaultOptions = [ "--color=${fzfColors}" ];
    })

    (mkIf cfg.btop.enable {
      xdg.configFile."btop/themes/${name}.theme".source = "${themes}/btop/${name}.theme";
      programs.btop.settings.color_theme = lib.mkDefault name;
    })

    (mkIf cfg.niri.enable {
      # add `include "livery.kdl"` to your niri config (25.11+)
      xdg.configFile."niri/livery.kdl".source = "${themes}/niri/${name}.kdl";
    })

    (mkIf cfg.steam.enable {
      # millennium reads themes from here; pick "livery" and its variant in Millennium's settings
      home.file.".steam/steam/millennium/themes/livery".source = "${themes}/steam";
    })

    (mkIf (cfg.steam.enable && cfg.steam.stint.enable) {
      # millennium's plugin folder on Linux; switch the plugin on in Millennium's settings
      xdg.dataFile."millennium/plugins/livery-stint".source = "${livery}/plugins/livery-stint";
    })

    (mkIf cfg.hyprland.enable {
      # hyprland 0.55+: require("livery") in hyprland.lua. older: source = ~/.config/hypr/livery.conf
      xdg.configFile."hypr/livery.lua".source = "${themes}/hyprland/${name}.lua";
      xdg.configFile."hypr/livery.conf".source = "${themes}/hyprland/${name}.conf";
    })
  ];
}
