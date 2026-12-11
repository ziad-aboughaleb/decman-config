"""Gaming: compositor helpers, compatibility layers, and launchers."""

PACKAGES = [
  # compositor & performance helpers
  "gamemode",
  "gamescope",
  "lib32-gamemode",
  # compatibility layers
  "protonup-qt",
  "wine-staging",
  # launchers
  "epic-games-launcher-bin",
  "lutris",
  "steam",
  # fps overlay
  "mangohud",
  "mangojuice",
]

SYSTEMD_UNITS = []
SYSTEMD_USER_UNITS = []
CHANGE_HOOKS = []
POST_HOOKS = []
CRITICAL = False
