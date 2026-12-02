"""decman-config internal helpers."""

from .aconf import Mode, run_diff, run_save, run_sync, run_upgrade
from .loader import ModuleSpec, load_modules, validate_module_contract
from .safety import (
  ConfigLintError,
  CriticalPackageError,
  backup_managed_files,
  run_preflight_checks,
)
from .utils import (
  colorize,
  confirm,
  diff_text,
  prompt_choice,
  read_lines,
  write_atomic,
)

__all__ = [
  "ConfigLintError",
  "CriticalPackageError",
  "Mode",
  "ModuleSpec",
  "backup_managed_files",
  "colorize",
  "confirm",
  "diff_text",
  "load_modules",
  "prompt_choice",
  "read_lines",
  "run_diff",
  "run_preflight_checks",
  "run_save",
  "run_sync",
  "run_upgrade",
  "validate_module_contract",
  "write_atomic",
]
