"""Desktop: Hyprland session, display manager, theming, and GUI essentials."""

PACKAGES = [
  # compositor & session
  "greetd",
  "greetd-tuigreet",
  "hyprland",
  "noctalia",
  "qt6-5compat",
  "uwsm",
  "xdg-desktop-portal-gtk",
  "xdg-desktop-portal-hyprland",
  # essentials
  "ghostty",
  "ghostty-nautilus",
  "gvfs",
  "hyprpicker",
  "nautilus",
  "paru",
  "pavucontrol",
  "zsh",
  # theming & fonts
  "adw-gtk-theme",
  "aur:bibata-cursor-theme-bin",
  "noto-fonts",
  "noto-fonts-emoji",
  "papirus-icon-theme",
  "terminus-font",
  "ttf-dejavu",
  "ttf-jetbrains-mono-nerd",
  "ttf-liberation",
]

SYSTEMD_UNITS = [
  "greetd.service",
]

SYSTEMD_USER_UNITS = []
CHANGE_HOOKS = []
POST_HOOKS = []
CRITICAL = False
