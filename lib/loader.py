"""Module loading, validation, and schema definitions."""

from __future__ import annotations

import dataclasses
import pathlib
import runpy
import sys
from typing import Any

from .utils import colorize

# ─── Module Contract (Typed Schema) ─────────────────────────────────────────


@dataclasses.dataclass(frozen=True)
class ModuleSpec:
  """Validated, normalized module specification."""

  name: str
  packages: tuple[str, ...]  # native package names (no aur: prefix)
  aur_packages: tuple[str, ...]  # AUR package names (no aur: prefix)
  systemd_units: tuple[str, ...]  # system units to enable
  systemd_user_units: tuple[str, ...]  # user units to enable
  change_hooks: tuple[str, ...]  # shell commands run on file changes
  post_hooks: tuple[str, ...]  # shell commands run after update
  critical: bool = False  # if True, packages are protected from removal

  @property
  def all_packages(self) -> tuple[str, ...]:
    """All packages with aur: prefix for AUR ones."""
    return self.packages + tuple(f"aur:{p}" for p in self.aur_packages)


# ─── Validation & Loading ───────────────────────────────────────────────────

# These are the only fields we care about from modules; everything else is ignored
CONTRACT_FIELDS = (
  "PACKAGES",
  "SYSTEMD_UNITS",
  "SYSTEMD_USER_UNITS",
  "CHANGE_HOOKS",
  "POST_HOOKS",
  "CRITICAL",
)

CRITICAL_MODULE_NAMES = {"00-hardware", "10-base"}


def validate_module_contract(mod_globals: dict[str, Any], module_name: str) -> ModuleSpec:
  """
  Extract contract fields from a module's globals.
  Ignores imports, constants, helpers, and other internal names.
  """
  # Extract and normalize fields
  packages_raw = list(mod_globals.get("PACKAGES", ()))
  systemd_units = tuple(mod_globals.get("SYSTEMD_UNITS", ()))
  systemd_user_units = tuple(mod_globals.get("SYSTEMD_USER_UNITS", ()))
  change_hooks = tuple(mod_globals.get("CHANGE_HOOKS", ()))
  post_hooks = tuple(mod_globals.get("POST_HOOKS", ()))
  critical = bool(mod_globals.get("CRITICAL", False))

  # Auto-mark critical modules
  if module_name in CRITICAL_MODULE_NAMES:
    critical = True

  # Split packages into native vs AUR
  native: list[str] = []
  aur: list[str] = []
  for pkg in packages_raw:
    if pkg.startswith("aur:"):
      aur.append(pkg.removeprefix("aur:"))
    else:
      native.append(pkg)

  # Deduplicate while preserving order
  def dedup(seq: list[str]) -> tuple[str, ...]:
    seen = set()
    out = []
    for item in seq:
      if item not in seen:
        seen.add(item)
        out.append(item)
    return tuple(out)

  return ModuleSpec(
    name=module_name,
    packages=dedup(native),
    aur_packages=dedup(aur),
    systemd_units=dedup(list(systemd_units)),
    systemd_user_units=dedup(list(systemd_user_units)),
    change_hooks=dedup(list(change_hooks)),
    post_hooks=dedup(list(post_hooks)),
    critical=critical,
  )


def load_modules(modules_dir: pathlib.Path, user: str, home: str) -> list[ModuleSpec]:
  """
  Load all modules from modules_dir in deterministic order.
  Returns list of validated ModuleSpec.
  """
  paths = sorted(p for p in modules_dir.glob("*.py") if not p.name.startswith("_"))
  if not paths:
    raise ValueError(f"No modules found in {modules_dir}")

  specs: list[ModuleSpec] = []
  seen_names = set()
  mod_globals = {"USER": user, "HOME": home}

  for path in paths:
    name = path.stem
    if name in seen_names:
      raise ValueError(f"Duplicate module name: {name}")
    seen_names.add(name)

    try:
      mod = runpy.run_path(str(path), init_globals=mod_globals)
    except Exception as e:
      raise ValueError(f"Failed to load module {name}: {e}") from e

    try:
      spec = validate_module_contract(mod, name)
    except ValueError as e:
      raise ValueError(f"Module {name} validation failed: {e}") from e

    specs.append(spec)

  # Check for duplicate/conflicting definitions across modules
  _check_cross_module_conflicts(specs)

  return specs


def _check_cross_module_conflicts(specs: list[ModuleSpec]) -> None:
  """Warn on duplicate packages or units across modules."""
  pkg_to_module: dict[str, str] = {}
  unit_to_module: dict[str, str] = {}

  for spec in specs:
    for pkg in spec.packages:
      if pkg in pkg_to_module:
        print(
          f"  {colorize('[WARN]', 'yellow')} Package '{pkg}' defined in both {pkg_to_module[pkg]} and {spec.name}",
          file=sys.stderr,
        )
      else:
        pkg_to_module[pkg] = spec.name

    for pkg in spec.aur_packages:
      key = f"aur:{pkg}"
      if key in pkg_to_module:
        print(
          f"  {colorize('[WARN]', 'yellow')} Package '{key}' defined in both {pkg_to_module[key]} and {spec.name}",
          file=sys.stderr,
        )
      else:
        pkg_to_module[key] = spec.name

    for unit in spec.systemd_units:
      if unit in unit_to_module:
        print(
          f"  {colorize('[WARN]', 'yellow')} Systemd unit '{unit}' defined in both {unit_to_module[unit]} and {spec.name}",
          file=sys.stderr,
        )
      else:
        unit_to_module[unit] = spec.name

    for unit in spec.systemd_user_units:
      key = f"user:{unit}"
      if key in unit_to_module:
        print(
          f"  {colorize('[WARN]', 'yellow')} User unit '{unit}' defined in both {unit_to_module[key]} and {spec.name}",
          file=sys.stderr,
        )
      else:
        unit_to_module[key] = spec.name
