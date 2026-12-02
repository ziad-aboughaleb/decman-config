"""aconfmgr-style workflow modes: diff, save, sync, upgrade."""

from __future__ import annotations

import dataclasses
import datetime
import fnmatch
import os
import pathlib
import re
import shutil
import subprocess
import urllib.parse
from typing import Literal

import decman

from .loader import ModuleSpec
from .safety import ConfigLintError, CriticalPackageError, run_preflight_checks
from .utils import (
  cmd_lines,
  colorize,
  confirm,
  diff_text,
  is_binary,
  parse_mode_prefix,
  prompt_choice,
  run_cmd,
)

# ─── Mode Enum ──────────────────────────────────────────────────────────────

Mode = Literal["diff", "save", "sync", "upgrade"]


# ─── Shared State ───────────────────────────────────────────────────────────


@dataclasses.dataclass
class AConfState:
  mode: Mode
  config_dir: pathlib.Path
  files_dir: pathlib.Path
  home_dir: pathlib.Path
  modules_dir: pathlib.Path
  user: str
  home: pathlib.Path
  trash_dir: pathlib.Path
  specs: list[ModuleSpec]
  dry_run: bool = False
  force: bool = False
  interactive: bool = True

  # Computed
  managed_files: dict[str, decman.File] = dataclasses.field(default_factory=dict)
  managed_symlinks: dict[str, str] = dataclasses.field(default_factory=dict)
  all_packages: set[str] = dataclasses.field(default_factory=set)
  all_aur_packages: set[str] = dataclasses.field(default_factory=set)
  all_units: set[str] = dataclasses.field(default_factory=set)
  all_user_units: set[str] = dataclasses.field(default_factory=set)
  pkg_drift: list[str] = dataclasses.field(default_factory=list)
  sys_drift: list[str] = dataclasses.field(default_factory=list)

  # Ignore patterns for sysdrift
  ignore_re: re.Pattern = dataclasses.field(init=False)

  def __post_init__(self) -> None:
    _IGNORE_PATTERNS = (
      "/etc/passwd*",
      "/etc/shadow*",
      "/etc/group*",
      "/etc/gshadow*",
      "/etc/subuid*",
      "/etc/subgid*",
      "/etc/sudoers",
      "/etc/sudoers.d/*",
      "/etc/.pwd.lock",
      "/etc/fstab",
      "/etc/crypttab",
      "/etc/machine-id",
      "/etc/.updated",
      "/etc/hostname",
      "/etc/localtime",
      "/etc/locale.gen",
      "/etc/resolv.conf",
      "/etc/os-release",
      "/etc/adjtime",
      "/etc/mkinitcpio.conf",
      "/etc/mkinitcpio.d/*",
      "/etc/conf.d/snapper",
      "/etc/ssh/ssh_host_*",
      "/etc/pacman.d/gnupg/*",
      "/etc/ssl/*",
      "/etc/ca-certificates/*",
      "/etc/ld.so.cache",
      "/etc/udev/hwdb.bin",
      "/etc/NetworkManager/system-connections/*",
      "/etc/iwd/*",
      "/etc/bluetooth/*",
      "/etc/fonts/conf.d/*",
      "/etc/X11/xorg.conf.d/00-keyboard.conf",
      "/etc/pacman.d/*mirrorlist*",
      "/etc/pacman.d/*-backup",
      "/etc/systemd/*/*.wants/*",
      "/etc/systemd/*/*.service",
      "/usr/local/share/applications/mimeinfo.cache",
      "/usr/local/share/mime/*",
      "*.pacsave",
      "*.pacnew",
      "*.old",
      "*.bak",
      "*.log",
      "*history*",
      "*cache*",
    )
    self.ignore_re = re.compile("|".join(fnmatch.translate(p.rstrip("/")) for p in _IGNORE_PATTERNS))

    # Aggregate from specs
    for spec in self.specs:
      self.all_packages.update(spec.packages)
      self.all_aur_packages.update(spec.aur_packages)
      self.all_units.update(spec.systemd_units)
      self.all_user_units.update(spec.systemd_user_units)


# ─── Entry Points ───────────────────────────────────────────────────────────


def run_diff(state: AConfState) -> int:
  """Non-destructive audit: show diffs, drift, exit cleanly."""
  print(f"{colorize('[DIFF]', 'bold', 'cyan')} Non-destructive system audit\n")

  _map_managed_files(state)
  _run_audits(state)

  # 1. File diffs
  _show_file_diffs(state)

  # 2. Sysdrift
  if state.sys_drift:
    print(f"\n{colorize('[SYSDRIFT]', 'bold', 'yellow')} Unmanaged system files ({len(state.sys_drift)}):")
    for path in state.sys_drift:
      print(f"  {colorize('-', 'yellow')} {path}")
  else:
    print(f"\n{colorize('[SYSDRIFT]', 'green')} No unmanaged system files")

  # 3. Pkgdrift
  if state.pkg_drift:
    print(f"\n{colorize('[PKGDRIFT]', 'bold', 'yellow')} Explicitly installed packages not in config ({len(state.pkg_drift)}):")
    for pkg in state.pkg_drift:
      print(f"  {colorize('-', 'yellow')} {pkg}")
  else:
    print(f"\n{colorize('[PKGDRIFT]', 'green')} No package drift")

  print(f"\n{colorize('[DIFF]', 'bold', 'cyan')} Audit complete. No changes made.")
  return 0


def run_save(state: AConfState) -> int:
  """Interactive state capture: pull live edits, add sysdrift, add pkgdrift."""
  print(f"{colorize('[SAVE]', 'bold', 'cyan')} Interactive state capture\n")

  _map_managed_files(state)
  _run_audits(state)

  # 1. Modified managed files
  _save_modified_files(state)

  # 2. Sysdrift -> add to files/ or ignore or trash
  _save_sysdrift(state)

  # 3. Pkgdrift -> add to modules/99-unsorted.py
  _save_pkgdrift(state)

  print(f"\n{colorize('[SAVE]', 'bold', 'cyan')} State capture complete. Review changes in repo.")
  return 0


def run_sync(state: AConfState) -> int:
  """Apply configuration: files, symlinks, packages, units, hooks."""
  print(f"{colorize('[SYNC]', 'bold', 'cyan')} Applying configuration\n")

  # Safety checks first
  try:
    run_preflight_checks(specs=state.specs, files_dir=state.files_dir, dry_run=state.dry_run)
  except (CriticalPackageError, ConfigLintError) as e:
    print(f"  {colorize('[SAFETY]', 'bold', 'red')} Pre-flight failed: {e}")
    return 1

  _map_managed_files(state)
  _apply_files(state)
  _apply_symlinks(state)
  _apply_packages(state)
  _apply_units(state)
  _run_hooks(state, "change")
  _run_hooks(state, "post")

  _clean_broken_symlinks(state)

  print(f"\n{colorize('[SYNC]', 'bold', 'green')} Configuration applied successfully")
  return 0


def run_upgrade(state: AConfState) -> int:
  """Run sync + full system upgrade."""
  print(f"{colorize('[UPGRADE]', 'bold', 'cyan')} Full system upgrade\n")

  # Run sync first
  rc = run_sync(state)
  if rc != 0:
    return rc

  # Then upgrade packages
  print(f"\n{colorize('[UPGRADE]', 'cyan')} Running pacman -Syu...")
  rc, out, err = run_cmd("pacman", "-Syu", "--noconfirm" if not state.interactive else "")
  if rc != 0:
    print(f"  {colorize('[ERROR]', 'red')} pacman upgrade failed: {err}")
    return rc
  print(out)

  # AUR upgrade if available
  if decman.aur is not None:
    print(f"\n{colorize('[UPGRADE]', 'cyan')} Updating AUR packages...")
    # decman handles AUR via its own mechanism
    print(f"  {colorize('[INFO]', 'blue')} AUR packages managed by decman")

  print(f"\n{colorize('[UPGRADE]', 'bold', 'green')} System upgrade complete")
  return 0


# ─── Core Operations ────────────────────────────────────────────────────────


def _map_managed_files(state: AConfState) -> None:
  """Populate state.managed_files and state.managed_symlinks from files/ and home/."""
  state.managed_files.clear()
  state.managed_symlinks.clear()

  # files/ -> managed files
  for path in state.files_dir.rglob("*"):
    if path.is_dir():
      continue
    rel = path.relative_to(state.files_dir)
    mode, name = parse_mode_prefix(rel.name)
    dst_rel = rel.with_name(name).as_posix()
    dst = f"/{dst_rel}"

    if mode is None:
      mode = 0o755 if os.access(path, os.X_OK) else 0o644

    state.managed_files[dst] = decman.File(
      source_file=str(path),
      owner="root",
      group="root",
      permissions=mode,
      bin_file=is_binary(path),
    )

  # home/ -> managed symlinks
  for path in state.home_dir.rglob("*"):
    if path.is_dir():
      continue
    rel = path.relative_to(state.home_dir)
    dst_rel = rel.as_posix()
    dst = str(state.home / dst_rel)
    state.managed_symlinks[dst] = str(path)


def _run_audits(state: AConfState) -> None:
  """Compute pkg_drift and sys_drift."""
  # pkgdrift: explicitly installed packages not in config
  if (explicit := cmd_lines("pacman", "-Qeq")) is not None:
    all_configured = state.all_packages | {f"aur:{p}" for p in state.all_aur_packages}
    state.pkg_drift = sorted(set(explicit) - all_configured)

  # sysdrift: unmanaged files in /etc and /usr/local
  state.sys_drift.clear()

  ql = cmd_lines("pacman", "-Qlq")
  qii = cmd_lines("pacman", "-Qii")
  if ql is None or qii is None:
    return

  managed = set(state.managed_files) | set(state.managed_symlinks)
  prefixes = ("/etc/", "/usr/local/")
  owned = {p for p in ql if p.startswith(prefixes) and not p.endswith("/")}
  modified = {stripped.removesuffix("[modified]").strip() for raw in qii if (stripped := raw.strip()).startswith(prefixes) and stripped.endswith("[modified]")}

  for scan_root in ("/etc", "/usr/local"):
    for root, dirs, files in os.walk(scan_root):
      dirs[:] = sorted(d for d in dirs if not state.ignore_re.match(f"{root}/{d}"))
      for f in sorted(files):
        path = f"{root}/{f}"
        if not state.ignore_re.match(path) and path not in managed and (path not in owned or path in modified):
          state.sys_drift.append(path)


def _show_file_diffs(state: AConfState) -> None:
  """Show unified diffs between repo and live for managed files."""
  diffs_found = False

  for dst, entry in sorted(state.managed_files.items()):
    live = pathlib.Path(dst)
    if entry.bin_file or not entry.source_file or not live.is_file() or live.is_symlink():
      continue

    repo = pathlib.Path(entry.source_file)
    live_lines = live.read_text(errors="replace").splitlines(keepends=True)
    repo_lines = repo.read_text(errors="replace").splitlines(keepends=True)
    live_mode = live.stat().st_mode & 0o7777
    mode_changed = live_mode != entry.permissions

    if live_lines == repo_lines and not mode_changed:
      continue

    diffs_found = True
    print(f"\n{colorize('[DIFF]', 'bold', 'yellow')} {dst}:")
    if mode_changed:
      print(f"  {colorize(f'mode: repo={oct(entry.permissions)} live={oct(live_mode)}', 'yellow')}")

    if live_lines != repo_lines:
      for line in diff_text(
        "".join(repo_lines),
        "".join(live_lines),
        fromfile=f"repo:{repo}",
        tofile=f"live:{live}",
      ):
        print(line)

  if not diffs_found:
    print(f"\n{colorize('[DIFF]', 'green')} No file differences")


def _save_modified_files(state: AConfState) -> None:
  """Interactive pull of live edits into repo."""
  for dst, entry in sorted(state.managed_files.items()):
    live = pathlib.Path(dst)
    if entry.bin_file or not entry.source_file or not live.is_file() or live.is_symlink():
      continue

    repo = pathlib.Path(entry.source_file)
    live_lines = live.read_text(errors="replace").splitlines(keepends=True)
    repo_lines = repo.read_text(errors="replace").splitlines(keepends=True)
    live_mode = live.stat().st_mode & 0o7777
    mode_changed = live_mode != entry.permissions

    if live_lines == repo_lines and not mode_changed:
      continue

    print(f"\n{colorize('[SAVE]', 'bold', 'yellow')} Live edit in {dst}:")
    if mode_changed:
      print(f"  {colorize(f'mode: repo={oct(entry.permissions)} live={oct(live_mode)}', 'yellow')}")

    if live_lines != repo_lines:
      for line in diff_text(
        "".join(repo_lines),
        "".join(live_lines),
        fromfile=f"repo:{repo}",
        tofile=f"live:{live}",
      ):
        print(line)

    choice = prompt_choice(
      "  Action:",
      {
        "p": "Pull into repo (overwrite repo with live)",
        "s": "Skip (keep repo version)",
        "d": "Show diff again",
      },
      default="s",
      allow_skip=True,
    )
    if choice == "p":
      repo.write_text("".join(live_lines))
      print(f"  {colorize('✓ Pulled into repo', 'green')}")
    elif choice == "d":
      _save_modified_files(state)  # Re-show for this file
    # 's' or None -> skip


def _save_sysdrift(state: AConfState) -> None:
  """Interactive handling of sysdrift files."""
  if not state.sys_drift:
    return

  print(f"\n{colorize('[SAVE]', 'bold', 'cyan')} Unmanaged system files ({len(state.sys_drift)}):")
  for path in state.sys_drift:
    src = pathlib.Path(path)
    if not src.exists():
      continue

    mode = src.stat().st_mode & 0o7777
    mode_str = f"{mode:04o}"
    rel = src.relative_to("/")
    dest = state.files_dir / rel

    print(f"\n  {colorize(path, 'bold')}")
    print(f"    mode: {mode_str}, size: {src.stat().st_size}, owner: {src.stat().st_uid}:{src.stat().st_gid}")

    choice = prompt_choice(
      "    Action:",
      {
        "a": f"Add to files/ as {mode_str}.{rel.name} (preserve mode)",
        "i": "Ignore (add regex to IGNORE_RE in source.py)",
        "t": "Trash (move to ~/.local/share/Trash)",
        "s": "Skip",
      },
      default="s",
    )

    if choice == "a":
      dest.parent.mkdir(parents=True, exist_ok=True)
      if mode != 0o644 and mode != 0o755:
        dest_name = f"{mode:04o}.{rel.name}"
        dest = dest.with_name(dest_name)
      shutil.copy2(src, dest)
      print(f"    {colorize('✓ Added to repo', 'green')}")
    elif choice == "i":
      # Append to IGNORE_RE in source.py
      _append_ignore_pattern(state.config_dir / "source.py", path)
      print(f"    {colorize('✓ Added to ignore patterns', 'green')}")
    elif choice == "t":
      _move_to_trash(src, state.trash_dir, state.user)
      print(f"    {colorize('✓ Moved to Trash', 'green')}")


def _append_ignore_pattern(source_py: pathlib.Path, path: str) -> None:
  """Append a pattern to _IGNORE_PATTERNS in source.py."""
  content = source_py.read_text(encoding="utf-8")
  # Find _IGNORE_PATTERNS tuple and append before closing )
  pattern_line = f'    "{path}",'
  if pattern_line in content:
    return

  # Simple approach: insert before the closing ) of _IGNORE_PATTERNS
  lines = content.splitlines(keepends=True)
  for i, line in enumerate(lines):
    if "_IGNORE_PATTERNS = (" in line:
      # Find the closing )
      for j in range(i + 1, len(lines)):
        if lines[j].strip() == ")":
          lines.insert(j, pattern_line + "\n")
          break
      break
  source_py.write_text("".join(lines), encoding="utf-8")


def _save_pkgdrift(state: AConfState) -> None:
  """Interactive addition of pkgdrift packages to 99-unsorted.py."""
  if not state.pkg_drift:
    return

  unsorted = state.modules_dir / "99-unsorted.py"
  if not unsorted.exists():
    _create_unsorted_template(unsorted)

  content = unsorted.read_text(encoding="utf-8")
  lines = content.splitlines(keepends=True)

  # Find PACKAGES list
  pkg_start = -1
  pkg_end = -1
  for i, line in enumerate(lines):
    if line.strip().startswith("PACKAGES = ["):
      pkg_start = i
    if pkg_start != -1 and line.strip().endswith("]") and pkg_end == -1:
      pkg_end = i
      break

  if pkg_start == -1 or pkg_end == -1:
    print(f"  {colorize('[WARN]', 'yellow')} Could not find PACKAGES in 99-unsorted.py")
    return

  for pkg in state.pkg_drift:
    if pkg in content:
      continue
    print(f"\n  {colorize('[SAVE]', 'cyan')} Package drift: {pkg}")
    choice = prompt_choice(
      "    Action:",
      {"a": "Add to 99-unsorted.py", "s": "Skip"},
      default="s",
    )
    if choice == "a":
      # Determine if AUR
      rc, _, _ = run_cmd("pacman", "-Si", pkg)
      is_aur = rc != 0
      pkg_str = f'"aur:{pkg}"' if is_aur else f'"{pkg}"'
      lines.insert(pkg_end, f"  {pkg_str},\n")
      pkg_end += 1
      print(f"    {colorize('✓ Added', 'green')}")

  unsorted.write_text("".join(lines), encoding="utf-8")


def _create_unsorted_template(path: pathlib.Path) -> None:
  """Create a basic 99-unsorted.py template."""
  template = '''"""Unsorted: packages captured via 'decman --params save'."""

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
'''
  path.write_text(template, encoding="utf-8")
  print(f"  {colorize('[SAVE]', 'cyan')} Created {path}")


def _apply_files(state: AConfState) -> None:
  """Deploy managed files to / with interactive diff confirmation."""
  for dst, entry in sorted(state.managed_files.items()):
    live = pathlib.Path(dst)
    repo = pathlib.Path(entry.source_file)

    if not repo.exists():
      print(f"  {colorize('[WARN]', 'yellow')} Source missing: {repo}")
      continue

    # Check if different
    needs_update = True
    if live.exists() and not live.is_symlink():
      if entry.bin_file:
        needs_update = live.read_bytes() != repo.read_bytes()
      else:
        live_text = live.read_text(errors="replace") if live.exists() else ""
        repo_text = repo.read_text(errors="replace")
        live_mode = live.stat().st_mode & 0o7777
        needs_update = live_text != repo_text or live_mode != entry.permissions

    if not needs_update:
      continue

    # Show diff and confirm
    if state.interactive and not state.dry_run and not state.force:
      print(f"\n{colorize('[SYNC]', 'bold', 'yellow')} File differs: {dst}")
      if not entry.bin_file:
        live_text = live.read_text(errors="replace") if live.exists() else ""
        repo_text = repo.read_text(errors="replace")
        for line in diff_text(repo_text, live_text, fromfile=f"repo:{repo}", tofile=f"live:{live}"):
          print(line)

      if not confirm(f"  Overwrite {dst}?", default=True):
        print(f"  {colorize('Skipped', 'dim')}")
        continue

    if state.dry_run:
      print(f"  {colorize('[DRY-RUN]', 'blue')} Would update {dst}")
      continue

    # Deploy
    live.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(repo, live)
    live.chmod(entry.permissions)
    shutil.chown(live, user="root", group="root")
    print(f"  {colorize('✓', 'green')} Updated {dst}")


def _apply_symlinks(state: AConfState) -> None:
  """Create symlinks from home/ to ~."""
  for dst, src in sorted(state.managed_symlinks.items()):
    dst_path = pathlib.Path(dst)
    src_path = pathlib.Path(src)

    if dst_path.is_symlink() and dst_path.resolve() == src_path.resolve():
      continue

    if state.dry_run:
      print(f"  {colorize('[DRY-RUN]', 'blue')} Would symlink {dst} -> {src}")
      continue

    if dst_path.exists() or dst_path.is_symlink():
      if dst_path.is_symlink():
        dst_path.unlink()
      else:
        print(f"  {colorize('[WARN]', 'yellow')} {dst} exists and is not a symlink, skipping")
        continue

    dst_path.parent.mkdir(parents=True, exist_ok=True)
    dst_path.symlink_to(src_path)
    shutil.chown(dst_path, user=state.user, group=state.user)
    print(f"  {colorize('✓', 'green')} Linked {dst} -> {src}")


def _apply_packages(state: AConfState) -> None:
  """Configure pacman/AUR packages via decman."""
  # This is handled by decman's execution; we just set up the state
  pacman = decman.pacman
  if pacman is None:
    raise RuntimeError("pacman plugin unavailable")

  if not state.dry_run:
    pacman.packages |= state.all_packages
    if decman.aur is not None:
      decman.aur.makepkg_user = state.user
      decman.aur.packages |= state.all_aur_packages
    else:
      decman.execution_order = [s for s in decman.execution_order if s != "aur"]

  print(f"  {colorize('[SYNC]', 'cyan')} Packages: {len(state.all_packages)} native, {len(state.all_aur_packages)} AUR")


def _apply_units(state: AConfState) -> None:
  """Enable systemd units via decman."""
  if (systemd := decman.systemd) is None:
    return

  if not state.dry_run:
    systemd.enabled_units |= state.all_units
    if state.all_user_units:
      systemd.enabled_user_units.setdefault(state.user, set()).update(state.all_user_units)

  print(f"  {colorize('[SYNC]', 'cyan')} Units: {len(state.all_units)} system, {len(state.all_user_units)} user")


def _run_hooks(state: AConfState, hook_type: Literal["change", "post"]) -> None:
  """Run change_hooks or post_hooks."""
  hooks = []
  for spec in state.specs:
    if hook_type == "change":
      hooks.extend(spec.change_hooks)
    else:
      hooks.extend(spec.post_hooks)

  if not hooks:
    return

  print(f"  {colorize('[SYNC]', 'cyan')} Running {hook_type} hooks...")
  for cmd in hooks:
    print(f"    {colorize('$', 'dim')} {cmd}")
    if state.dry_run:
      continue
    rc = subprocess.run(cmd, shell=True, check=False).returncode
    if rc != 0:
      print(f"    {colorize('[WARN]', 'yellow')} Hook exited {rc}: {cmd}")


def _clean_broken_symlinks(state: AConfState) -> None:
  """Remove broken symlinks in ~ that point into the repo."""
  if state.dry_run:
    return

  SKIP_WALK_DIRS = {
    ".cache",
    ".git",
    ".cargo",
    ".rustup",
    ".npm",
    "Trash",
    "Steam",
    "umu",
    "node_modules",
  }

  for root, dirs, files in state.home.walk(on_error=lambda _: None):
    dirs[:] = [d for d in dirs if d not in SKIP_WALK_DIRS]
    for name in (*dirs, *files):
      entry = root / name
      if entry.is_symlink() and not entry.exists():
        raw_target = os.readlink(entry)
        target = pathlib.Path(os.path.abspath(raw_target if os.path.isabs(raw_target) else root / raw_target))
        if target.is_relative_to(state.config_dir):
          entry.unlink(missing_ok=True)
          print(f"  {colorize('[SYNC]', 'cyan')} Removed broken symlink: {entry}")


def _move_to_trash(src: pathlib.Path, trash_dir: pathlib.Path, user: str) -> None:
  """Move a file/directory to freedesktop Trash."""
  files_dir = trash_dir / "files"
  info_dir = trash_dir / "info"
  files_dir.mkdir(parents=True, exist_ok=True)
  info_dir.mkdir(parents=True, exist_ok=True)

  name = src.name
  idx = 1
  while (files_dir / name).exists() or (info_dir / f"{name}.trashinfo").exists():
    name = f"{src.stem}.{idx}{src.suffix}"
    idx += 1

  dest = files_dir / name
  info_file = info_dir / f"{name}.trashinfo"

  shutil.move(str(src), str(dest))
  stamp = datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
  info_file.write_text(f"[Trash Info]\nPath={urllib.parse.quote(str(src))}\nDeletionDate={stamp}\n")

  # chown to user
  try:
    import pwd

    uid = pwd.getpwnam(user).pw_uid
    gid = pwd.getpwnam(user).pw_gid
    os.chown(dest, uid, gid)
    os.chown(info_file, uid, gid)
  except OSError:
    pass
