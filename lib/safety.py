"""Safety guardrails: pre-flight checks, config linting, automatic backups."""

from __future__ import annotations

import datetime
import pathlib
import re
import shutil
from typing import Any

from .utils import colorize, confirm, parse_mode_prefix, run_cmd

# ─── Exceptions ─────────────────────────────────────────────────────────────


class CriticalPackageError(Exception):
  """Raised when a critical package would be removed."""


class ConfigLintError(Exception):
  """Raised when a staged config file fails linting."""


# ─── Constants ──────────────────────────────────────────────────────────────

# Packages that must never be removed (boot, kernel, network, auth, decman itself)
CRITICAL_PACKAGES = frozenset(
  {
    "base",
    "base-devel",
    "sudo",
    "python",
    "networkmanager",
    "limine",
    "limine-snapper-sync",
    "mkinitcpio",
    "systemd",
    "systemd-sysvcompat",
    "glibc",
    "linux-cachyos",
    "linux-firmware",
    "efibootmgr",
    "btrfs-progs",
    "snapper",
    "snap-pac",
    "zram-generator",
    "pipewire",
    "pipewire-pulse",
    "wireplumber",
    "bluez",
    "iwd",
    "ufw",
    "gnome-keyring",
    "polkit",
    "dbus",
    "dbus-broker",
    "cachyos-keyring",
    "cachyos-mirrorlist",
    "cachyos-rate-mirrors",
    "cachyos-v3-mirrorlist",
    "cachyos-v4-mirrorlist",
    "sof-firmware",
    "dosfstools",
    "cryptsetup",
    "lvm2",
    "mdadm",
  }
)

# Critical AUR packages (must be present in aur_packages)
CRITICAL_AUR_PACKAGES = frozenset({"decman"})

# Kernel package patterns (any linux-* kernel)
KERNEL_PATTERNS = (
  re.compile(r"^linux(-[a-z0-9]+)?$"),
  re.compile(r"^linux-[a-z0-9]+-headers$"),
)


# ─── Pre-Flight Checks ──────────────────────────────────────────────────────


def run_preflight_checks(
  *,
  specs: list[Any],  # list[ModuleSpec]
  files_dir: pathlib.Path,
  dry_run: bool = False,
) -> None:
  """
  Run all mandatory pre-flight checks before mutating operations.
  Raises CriticalPackageError or ConfigLintError on failure.
  """
  print(f"{colorize('[SAFETY]', 'bold', 'cyan')} Running pre-flight checks...")

  # 1. Critical package lock
  _check_critical_packages(specs)

  # 2. Config linting for staged files
  _lint_staged_configs(files_dir)

  # 3. Backup managed files (only if not dry-run)
  if not dry_run:
    backup_managed_files(files_dir)

  print(f"  {colorize('✓', 'green')} All pre-flight checks passed")


def _check_critical_packages(specs: list[Any]) -> None:
  """Ensure all critical packages are present in the merged package list."""
  all_packages = set()
  all_aur_packages = set()

  for spec in specs:
    all_packages.update(spec.packages)
    all_aur_packages.update(spec.aur_packages)

  # Check explicit critical packages
  missing = CRITICAL_PACKAGES - all_packages
  if missing:
    raise CriticalPackageError(f"Critical packages missing from configuration: {', '.join(sorted(missing))}\nThese packages are required for a bootable system. Add them to a CRITICAL module (00-hardware, 10-base).")

  # Check critical AUR packages
  missing_aur = CRITICAL_AUR_PACKAGES - all_aur_packages
  if missing_aur:
    raise CriticalPackageError(
      f"Critical AUR packages missing from configuration: {', '.join(sorted(missing_aur))}\nThese packages are required for a bootable system. Add them with 'aur:' prefix to a CRITICAL module (00-hardware, 10-base)."
    )

  # Check at least one kernel package is present
  has_kernel = any(any(p.match(pkg) for p in KERNEL_PATTERNS) for pkg in all_packages)
  if not has_kernel:
    raise CriticalPackageError("No kernel package found (expected linux-cachyos, linux, linux-lts, linux-zen, etc.)\nA kernel package is required for a bootable system.")

  # Check bootloader
  has_bootloader = any(pkg in all_packages for pkg in ("limine", "grub", "systemd-boot", "refind", "efistub"))
  if not has_bootloader:
    raise CriticalPackageError("No bootloader package found (limine, grub, systemd-boot, refind, efistub).\nA bootloader is required for a bootable system.")

  print(f"  {colorize('✓', 'green')} Critical packages verified")


def _lint_staged_configs(files_dir: pathlib.Path) -> None:
  """Validate staged files in files/ before deploying to /."""
  if not files_dir.is_dir():
    return

  errors: list[str] = []
  warnings: list[str] = []

  for path in files_dir.rglob("*"):
    if path.is_dir():
      continue

    rel = path.relative_to(files_dir)
    dst = pathlib.Path("/") / rel
    dst_str = str(dst)

    # Check sudoers files
    if dst_str == "/etc/sudoers" or dst_str.startswith("/etc/sudoers.d/"):
      rc, _, err = run_cmd("visudo", "-cf", str(path))
      if rc != 0:
        errors.append(f"{dst_str}: visudo check failed: {err.strip()}")

    # Check mode prefix validity
    mode, _ = parse_mode_prefix(path.name)
    if mode is not None and (mode & 0o002) and any(dst_str.startswith(p) for p in ("/etc/", "/usr/lib/", "/boot/")):
      warnings.append(f"{dst_str}: world-writable mode {oct(mode)} on critical path")

    # Validate limine config syntax
    if dst_str.endswith("limine.conf") or dst_str == "/boot/limine.conf":
      _lint_limine_config(path, errors, warnings)

    # Validate modprobe config syntax
    if dst_str.startswith("/etc/modprobe.d/") and dst_str.endswith(".conf"):
      _lint_modprobe_config(path, errors, warnings)

    # Validate sysctl config syntax
    if dst_str.startswith("/etc/sysctl.d/") and dst_str.endswith(".conf"):
      _lint_sysctl_config(path, errors, warnings)

    # Validate systemd unit files
    if dst_str.endswith(
      (
        ".service",
        ".socket",
        ".timer",
        ".mount",
        ".automount",
        ".path",
        ".target",
      )
    ):
      _lint_systemd_unit(path, errors, warnings)

  if warnings:
    for w in warnings:
      print(f"  {colorize('[WARN]', 'yellow')} {w}")

  if errors:
    for e in errors:
      print(f"  {colorize('[ERROR]', 'red')} {e}")
    raise ConfigLintError(f"{len(errors)} config lint error(s)")


def _lint_limine_config(path: pathlib.Path, errors: list[str], warnings: list[str]) -> None:
  """Basic limine.conf syntax check."""
  try:
    content = path.read_text(encoding="utf-8", errors="replace")
    # Check for basic required sections
    if "kernel" not in content and "module_path" not in content:
      warnings.append(f"{path}: limine.conf may be missing kernel/module_path")
  except OSError as e:
    errors.append(f"{path}: failed to read limine config: {e}")


def _lint_modprobe_config(path: pathlib.Path, errors: list[str], warnings: list[str]) -> None:
  """Validate modprobe.d config - basic syntax check."""
  try:
    content = path.read_text(encoding="utf-8", errors="replace")
    for i, line in enumerate(content.splitlines(), 1):
      line = line.strip()
      if not line or line.startswith("#"):
        continue
      # Valid directives: options, alias, install, remove, blacklist, softdep
      if not line.startswith(
        (
          "options ",
          "alias ",
          "install ",
          "remove ",
          "blacklist ",
          "softdep ",
        )
      ):
        warnings.append(f"{path}:{i}: unrecognized directive: {line.split()[0] if line.split() else 'unknown'}")
  except OSError as e:
    errors.append(f"{path}: failed to read modprobe config: {e}")


def _lint_sysctl_config(path: pathlib.Path, errors: list[str], warnings: list[str]) -> None:
  """Validate sysctl.d config with systemd-sysctl --validate."""
  rc, _, err = run_cmd("systemd-sysctl", "--validate", str(path))
  if rc != 0:
    errors.append(f"{path}: sysctl config invalid: {err.strip()}")


def _lint_systemd_unit(path: pathlib.Path, errors: list[str], warnings: list[str]) -> None:
  """Validate systemd unit with systemd-analyze verify."""
  rc, _, err = run_cmd("systemd-analyze", "verify", str(path))
  if rc != 0:
    errors.append(f"{path}: systemd unit invalid: {err.strip()}")


# ─── Backup ─────────────────────────────────────────────────────────────────


BACKUP_ROOT = pathlib.Path("/var/backups/decman")


def backup_managed_files(files_dir: pathlib.Path) -> pathlib.Path:
  """
  Back up all managed files that exist in / before overwriting.
  Returns the backup directory path.
  """
  timestamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
  backup_dir = BACKUP_ROOT / timestamp
  backup_dir.mkdir(parents=True, exist_ok=True)

  manifest = backup_dir / "manifest.txt"
  manifest_lines = [f"# decman backup {timestamp}", f"# source: {files_dir}", ""]

  count = 0
  for path in files_dir.rglob("*"):
    if path.is_dir():
      continue

    rel = path.relative_to(files_dir)
    dst = pathlib.Path("/") / rel

    if dst.exists() and not dst.is_symlink():
      # Preserve directory structure in backup
      backup_target = backup_dir / rel
      backup_target.parent.mkdir(parents=True, exist_ok=True)
      shutil.copy2(dst, backup_target)

      # Record metadata
      stat = dst.stat()
      manifest_lines.append(f"{rel}\t{stat.st_mode:o}\t{stat.st_uid}\t{stat.st_gid}\t{stat.st_size}\t{stat.st_mtime:.0f}")
      count += 1

  manifest.write_text("\n".join(manifest_lines) + "\n")

  # Trigger snapper pre-snapshot if available
  _trigger_snapper_pre(backup_dir, timestamp)

  if count:
    print(f"  {colorize('[SAFETY]', 'cyan')} Backed up {count} file(s) to {backup_dir}")
  else:
    print(f"  {colorize('[SAFETY]', 'cyan')} No existing managed files to back up")

  return backup_dir


def _trigger_snapper_pre(backup_dir: pathlib.Path, timestamp: str) -> None:
  """Create a snapper pre-snapshot if snapper is configured for root."""
  rc, out, _ = run_cmd("snapper", "list-configs")
  if rc != 0:
    return

  if "root" not in out:
    return

  # Create pre snapshot with description
  rc, _, err = run_cmd(
    "snapper",
    "create",
    "--config",
    "root",
    "--type",
    "pre",
    "--description",
    f"decman sync {timestamp}",
    "--userdata",
    "decman=pre",
  )
  if rc == 0:
    print(f"  {colorize('[SAFETY]', 'cyan')} Created snapper pre-snapshot")
  else:
    print(f"  {colorize('[WARN]', 'yellow')} Snapper pre-snapshot failed: {err.strip()}")


# ─── Package Removal Guard ──────────────────────────────────────────────────


def confirm_package_removals(
  to_remove: list[str],
  *,
  interactive: bool = True,
  force: bool = False,
) -> bool:
  """
  Prompt for confirmation before removing explicitly installed packages.
  Returns True to proceed, False to abort.
  """
  if not to_remove:
    return True

  print(f"\n{colorize('[SAFETY]', 'bold', 'yellow')} The following explicitly installed packages are not in configuration:")
  for pkg in to_remove:
    print(f"  {colorize('-', 'red')} {pkg}")

  if force:
    print(f"  {colorize('[WARN]', 'yellow')} --force specified, proceeding with removal")
    return True

  if not interactive:
    print(f"  {colorize('[ERROR]', 'red')} Non-interactive mode: refusing to remove packages without --force")
    return False

  return confirm(f"{colorize('Proceed with removal?', 'bold')} [y/N]", default=False)
