"""Shared utilities: colors, diff, prompts, file I/O."""

from __future__ import annotations

import difflib
import pathlib
import re
import sys
import tempfile

# ─── Color Constants ────────────────────────────────────────────────────────

COLORS: dict[str, str] = {
  "reset": "0",
  "bold": "1",
  "dim": "2",
  "red": "31",
  "green": "32",
  "yellow": "33",
  "blue": "34",
  "magenta": "35",
  "cyan": "36",
  "white": "37",
}

DIFF_COLORS: dict[str, tuple[str, ...]] = {
  "+++": ("bold",),
  "---": ("bold",),
  "@@": ("cyan",),
  "+": ("green",),
  "-": ("red",),
  "?": ("dim",),
}

# ─── Color Helpers ──────────────────────────────────────────────────────────


def colorize(text: object, *styles: str) -> str:
  """Return ANSI-colored text if stdout is a TTY."""
  if not sys.stdout.isatty():
    return str(text)
  codes = [COLORS[s] for s in styles if s in COLORS]
  return f"\033[{';'.join(codes)}m{text}\033[0m" if codes else str(text)


def style_diff_line(line: str) -> str:
  """Colorize a single unified diff line."""
  text = line.rstrip("\n")
  styles = next((s for prefix, s in DIFF_COLORS.items() if text.startswith(prefix)), ("dim",))
  return f"  {colorize(text, *styles)}"


def diff_text(
  from_text: str,
  to_text: str,
  *,
  fromfile: str = "repo",
  tofile: str = "live",
  context: int = 3,
) -> list[str]:
  """Return colorized unified diff lines."""
  from_lines = from_text.splitlines(keepends=True)
  to_lines = to_text.splitlines(keepends=True)
  diff = difflib.unified_diff(from_lines, to_lines, fromfile=fromfile, tofile=tofile, n=context)
  return [style_diff_line(line) for line in diff]


# ─── Prompt Helpers ─────────────────────────────────────────────────────────


def confirm(message: str, default: bool = False) -> bool:
  """Yes/no prompt with default."""
  suffix = " [Y/n] " if default else " [y/N] "
  try:
    return input(f"{message}{suffix}").strip().lower() in ("y", "yes", "") if default else input(f"{message}{suffix}").strip().lower() == "y"
  except (EOFError, KeyboardInterrupt):
    return default


def prompt_choice(
  message: str,
  choices: dict[str, str],
  *,
  default: str | None = None,
  allow_skip: bool = False,
) -> str | None:
  """
  Prompt user to choose from a dict of key -> description.
  Returns the chosen key, or None if skipped/aborted.
  """
  if not sys.stdin.isatty():
    return default

  print(message)
  for key, desc in choices.items():
    print(f"  {colorize(key, 'bold', 'cyan')}) {desc}")
  if allow_skip:
    print(f"  {colorize('s', 'bold', 'dim')}) skip")

  while True:
    try:
      resp = input(f"  {colorize('Choice', 'bold')} ").strip().lower()
      if not resp and default:
        return default
      if resp in choices:
        return resp
      if allow_skip and resp in ("s", "skip"):
        return None
      print(f"  {colorize('Invalid choice', 'red')}. Valid: {', '.join(choices.keys())}" + (" or 's' to skip" if allow_skip else ""))
    except (EOFError, KeyboardInterrupt):
      return default


# ─── File I/O Helpers ───────────────────────────────────────────────────────


def read_lines(path: pathlib.Path) -> list[str]:
  """Read file lines, preserving newlines."""
  return path.read_text(encoding="utf-8", errors="replace").splitlines(keepends=True)


def write_atomic(path: pathlib.Path, content: str) -> None:
  """Write file atomically via temp file + rename."""
  path.parent.mkdir(parents=True, exist_ok=True)
  with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False, encoding="utf-8") as tmp:
    tmp.write(content)
    tmp_path = pathlib.Path(tmp.name)
  try:
    tmp_path.replace(path)
  except Exception:
    tmp_path.unlink(missing_ok=True)
    raise


MODE_PREFIX_RE = re.compile(r"^([0-7]{3,4})\.(.+)$")


def parse_mode_prefix(name: str) -> tuple[int | None, str]:
  """
  Parse octal mode prefix from filename.
  Returns (mode, actual_name) where mode is None if no prefix.
  """
  if match := MODE_PREFIX_RE.match(name):
    return int(match.group(1), 8), match.group(2)
  return None, name


def is_binary(path: pathlib.Path) -> bool:
  """Heuristic: treat common binary extensions as binary."""
  BINARY_EXTS = {
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
    ".ico",
    ".gif",
    ".bin",
    ".ttf",
    ".otf",
    ".woff2",
    ".woff",
    ".pdf",
    ".zip",
    ".gz",
    ".xz",
    ".zst",
  }
  return path.suffix.lower() in BINARY_EXTS


# ─── Command Helpers ────────────────────────────────────────────────────────


def run_cmd(*args: str, check: bool = False) -> tuple[int, str, str]:
  """Run command, return (rc, stdout, stderr)."""
  import subprocess

  res = subprocess.run(args, capture_output=True, text=True, check=False)
  if check and res.returncode != 0:
    raise subprocess.CalledProcessError(res.returncode, args, res.stdout, res.stderr)
  return res.returncode, res.stdout, res.stderr


def cmd_lines(*args: str) -> list[str] | None:
  """Run command, return stdout lines on success, else None."""
  rc, out, _ = run_cmd(*args)
  return out.splitlines() if rc == 0 else None
