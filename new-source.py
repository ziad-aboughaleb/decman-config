"""Decman declarative system engine driven by ./modules/*.py.

Usage:
    sudo decman                    # sync (default)
    sudo decman --params diff      # non-destructive audit
    sudo decman --params save      # interactive state capture
    sudo decman --params sync      # apply configuration
    sudo decman --params upgrade   # sync + full system upgrade
"""

from __future__ import annotations

import json
import os
import pathlib
import sys
import traceback

import decman

from lib import (
  Mode,
  load_modules,
  run_diff,
  run_save,
  run_sync,
  run_upgrade,
)


def main() -> None:
  # --- Config & Constants -------------------------------------------------
  STORE_FILE = pathlib.Path("/var/lib/decman/store.json")

  def resolve_config_dir() -> pathlib.Path:
    candidates: list[pathlib.Path] = []
    if "__file__" in globals():
      candidates.append(pathlib.Path(__file__).resolve().parent)
    if STORE_FILE.exists():
      try:
        saved = json.loads(STORE_FILE.read_text()).get("source_file")
        if saved:
          candidates.append(pathlib.Path(saved).resolve().parent)
      except (json.JSONDecodeError, OSError):
        pass
    candidates.append(pathlib.Path.cwd().resolve())

    for path in candidates:
      if (path / "modules").is_dir() and ((path / "files").is_dir() or (path / "home").is_dir()):
        return path
    raise decman.SourceError("Could not locate decman-config repository directory.")

  CONFIG_DIR = resolve_config_dir()
  MODULES_DIR = CONFIG_DIR / "modules"
  FILES_DIR = CONFIG_DIR / "files"
  HOME_DIR = CONFIG_DIR / "home"

  USER = os.environ.get("SUDO_USER") or "ziad"
  HOME = pathlib.Path(f"/home/{USER}")
  TRASH_DIR = HOME / ".local/share/Trash"

  # --- Parse --params mode ------------------------------------------------
  mode: Mode = "sync"
  dry_run = False
  force = False

  # decman passes params via decman.prm or command line
  # Check decman.prm first (persisted params)
  prm_file = pathlib.Path("/var/lib/decman/decman.prm")
  if prm_file.exists():
    try:
      prm_content = prm_file.read_text().strip()
      if prm_content in ("diff", "save", "sync", "upgrade"):
        mode = prm_content  # type: ignore[assignment]
    except OSError:
      pass

  # Command line args override
  for arg in sys.argv[1:]:
    if arg.startswith("--params="):
      mode = arg.split("=", 1)[1]  # type: ignore[assignment]
    elif arg == "--params" and len(sys.argv) > sys.argv.index(arg) + 1:
      mode = sys.argv[sys.argv.index(arg) + 1]  # type: ignore[assignment]
    elif arg in ("--dry-run", "--print"):
      dry_run = True
    elif arg == "--force":
      force = True

  # Validate mode
  if mode not in ("diff", "save", "sync", "upgrade"):
    print(f"Unknown mode: {mode}. Valid: diff, save, sync, upgrade", file=sys.stderr)
    sys.exit(1)

  # diff and save imply dry-run (non-mutating)
  if mode in ("diff", "save"):
    dry_run = True

  interactive = sys.stdin.isatty() and not dry_run

  # --- Load modules -------------------------------------------------------
  try:
    specs = load_modules(MODULES_DIR, USER, str(HOME))
  except ValueError as e:
    print(f"Module error: {e}", file=sys.stderr)
    sys.exit(1)

  # --- Build state for aconf workflows ------------------------------------
  from lib.aconf import AConfState

  state = AConfState(
    mode=mode,
    config_dir=CONFIG_DIR,
    files_dir=FILES_DIR,
    home_dir=HOME_DIR,
    modules_dir=MODULES_DIR,
    user=USER,
    home=HOME,
    trash_dir=TRASH_DIR,
    specs=specs,
    dry_run=dry_run,
    force=force,
    interactive=interactive,
  )

  # --- Execute mode -------------------------------------------------------
  try:
    if mode == "diff":
      rc = run_diff(state)
    elif mode == "save":
      rc = run_save(state)
    elif mode == "sync":
      rc = run_sync(state)
    elif mode == "upgrade":
      rc = run_upgrade(state)
    else:
      rc = 1
  except (KeyboardInterrupt, EOFError):
    print("\nAborted.")
    rc = 130
  except Exception as e:
    print(f"Error: {e}", file=sys.stderr)
    if dry_run:
      traceback.print_exc()
    rc = 1

  sys.exit(rc)


if __name__ == "__main__":
  main()
