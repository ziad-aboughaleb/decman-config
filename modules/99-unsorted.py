"""Unsorted: packages captured via 'decman --params save'.

This module is auto-populated by the 'save' workflow. Do not edit manually
unless you want to reorganize captured packages into other modules.
"""

PACKAGES = [
  # Native packages added via save
  # "package-name",
  # AUR packages added via save
  # "aur:package-name",
]

SYSTEMD_UNITS: list[str] = []
SYSTEMD_USER_UNITS: list[str] = []
CHANGE_HOOKS: list[str] = []
POST_HOOKS: list[str] = []
CRITICAL: bool = False
