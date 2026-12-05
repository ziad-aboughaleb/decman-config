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
  "lutris",
  "steam",
  "epic-games-launcher-bin",
  # fps overlay
  "mangohud",
  "mangojuice",
]

SYSTEMD_UNITS: list[str] = []
SYSTEMD_USER_UNITS: list[str] = []
CHANGE_HOOKS: list[str] = []
POST_HOOKS: list[str] = []
CRITICAL: bool = False
