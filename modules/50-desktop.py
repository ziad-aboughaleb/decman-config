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

SYSTEM_UNITS = [
  "greetd.service",
]

USER_UNITS = []

CHANGE_HOOKS = {
  "/usr/share/fonts/": ["fc-cache -f"],
  "/usr/share/icons/": ["gtk-update-icon-cache -f /usr/share/icons"],
  "/usr/share/applications/": ["update-desktop-database -q"],
  "/etc/greetd/": ["systemctl daemon-reload"],
}
POST_HOOKS = []
