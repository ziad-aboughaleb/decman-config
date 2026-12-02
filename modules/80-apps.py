"""Applications: personal, GUI utilities, and misc desktop apps."""

PACKAGES = [
  # gui utilities
  "baobab",
  "bleachbit",
  "gnome-disk-utility",
  "aur:motrix-bin",
  "localsend",
  "loupe",
  "papers",
  "seahorse",
  "showtime",
  # media & creation
  "obs-studio",
  "spotify-launcher",
  # personal & social
  "discord",
  "telegram-desktop",
  "zen-browser-bin",
  # gaming & editors
  "aur:freesmlauncher-bin",
  "zed",
]

SYSTEMD_UNITS: list[str] = []
SYSTEMD_USER_UNITS: list[str] = []
CHANGE_HOOKS: list[str] = []
POST_HOOKS: list[str] = []
CRITICAL: bool = False
