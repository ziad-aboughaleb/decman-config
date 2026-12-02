# decman-config

Declarative Arch/CachyOS Linux system configuration repo powered by [`decman`](https://aur.archlinux.org/packages/decman).

---

## Overview

`decman-config` maintains your entire system state declaratively through Python-based modules and version-controlled config files:

- **Modular Specifications**: `source.py` dynamically loads modular package, unit, and hook definitions from `./modules/*.py` (e.g., `00-hardware`, `10-base`, `50-desktop`, `60-dev`, `70-gaming`, `80-apps`, `99-unsorted`).
- **System File Deployment**: Deploys system configuration files from `./files` to `/` (owned by `root:root`) with support for custom octal permission prefixes (e.g., `440.wheel` → `/etc/sudoers.d/wheel` with mode `0o440`).
- **Dotfile Management**: Symlinks dotfiles from `./home` to your user home directory (`~`) and silently cleans up broken repo-managed symlinks.
- **`aconfmgr`-Style Workflow**: Four explicit modes via `--params`:
  - **`diff`** — Non-destructive audit (diffs, drift)
  - **`save`** — Interactive state capture (pull live edits, add drift)
  - **`sync`** — Apply configuration (default)
  - **`upgrade`** — Full system upgrade + sync
- **Safety Guardrails**: Pre-flight checks, config linting, automatic backups/snapshots, critical package lock.
- **Drift Detection & Safe Trash**: Audits explicitly installed packages (`pkgdrift`) and scans `/etc` and `/usr/local` for unmanaged system files (`sysdrift`), moving deleted drift files to `~/.local/share/Trash`.

---

## Repository Structure

```text
decman-config/
├── source.py              # Decman entrypoint & mode dispatcher
├── setup.sh               # Bootstrap script for fresh installations
├── lib/                   # Internal helper package
│   ├── __init__.py        # Public API
│   ├── loader.py          # Module loading & schema validation
│   ├── safety.py          # Pre-flight checks, backups, linting
│   ├── aconf.py           # diff/save/sync/upgrade implementations
│   └── utils.py           # Colors, diff, prompts, file I/O
├── modules/               # Declarative package & unit definitions
│   ├── 00-hardware.py     # CPU microcode, GPU drivers, laptop tools (CRITICAL)
│   ├── 10-base.py         # Kernel, boot, networking, audio, daemons (CRITICAL)
│   ├── 50-desktop.py      # Hyprland, SDDM, theming, GUI essentials
│   ├── 60-dev.py          # CLI tooling, runtimes, formatters/linters
│   ├── 70-gaming.py       # Compositor helpers, compat layers, launchers
│   ├── 80-apps.py         # Personal apps, GUI utilities, editors
│   └── 99-unsorted.py     # Auto-populated by 'save' workflow
├── files/                 # System files deployed to / (etc/, usr/, boot/)
│   ├── etc/
│   │   ├── sudoers.d/440.wheel
│   │   └── ...
│   └── usr/
└── home/                  # User dotfiles symlinked to ~
    ├── .config/
    └── ...
```

---

## Bootstrap / Fresh Install

1. Clone your repository:

   ```bash
   git clone https://github.com/<your-username>/decman-config.git ~/.local/share/src/decman-config
   cd ~/.local/share/src/decman-config
   ```

2. Run the bootstrap setup script:

   ```bash
   ./setup.sh
   ```

3. Apply the system configuration:
   ```bash
   sudo decman --source source.py
   ```
   > **Note**: `decman` persists the active source path in `/var/lib/decman/store.json`, so subsequent runs only require `sudo decman`.

---

## Daily Usage: The Four Modes

| Command                        | Mode      | Description                                                                                                                                                                                                                          |
| ------------------------------ | --------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `sudo decman`                  | `sync`    | Apply configuration: files, symlinks, packages, units, hooks. Prompts before overwriting changed files.                                                                                                                              |
| `sudo decman --params diff`    | `diff`    | **Non-destructive audit.** Show unified diffs between repo and live `/`, list `sysdrift` (unmanaged files in `/etc`, `/usr/local`), list `pkgdrift` (explicit packages not in config). Exits cleanly, no changes.                    |
| `sudo decman --params save`    | `save`    | **Interactive state capture.** 1) Pull live edits in managed files into repo. 2) Add unmanaged system files to `files/` (preserving mode) or ignore/trash. 3) Add untracked packages to `modules/99-unsorted.py`. No changes to `/`. |
| `sudo decman --params sync`    | `sync`    | Explicit sync (same as default). Runs safety checks, then applies.                                                                                                                                                                   |
| `sudo decman --params upgrade` | `upgrade` | Run `sync` + full system upgrade (`pacman -Syu`) and AUR updates.                                                                                                                                                                    |

### Flags

| Flag                    | Effect                                                                     |
| ----------------------- | -------------------------------------------------------------------------- |
| `--dry-run` / `--print` | Preview all pending changes without applying (works with any mode).        |
| `--force`               | Skip interactive confirmations during `sync`/`upgrade` (use with caution). |

---

## Module Authoring

Each module in `modules/*.py` follows a typed contract (validated at load time):

```python
# Required fields (empty list if unused)
PACKAGES: list[str]  # Native + "aur:" prefixed packages
SYSTEMD_UNITS: list[str]  # System units to enable
SYSTEMD_USER_UNITS: list[str]  # User units to enable
CHANGE_HOOKS: list[str]  # Shell commands run on file changes
POST_HOOKS: list[str]  # Shell commands run after update

# Optional
CRITICAL: bool = False  # If True, packages protected from removal
```

### Conventions

- **Load order**: Deterministic by filename (`00-*` → `99-*`). Hardware/base first.
- **Packages**: Native Arch packages use plain names; AUR packages require `aur:` prefix (e.g., `"aur:yay-bin"`).
- **Critical modules**: `00-hardware.py` and `10-base.py` have `CRITICAL = True`. Their packages are **never** removed by safety checks.
- **Conflicts**: Duplicate packages/units across modules emit warnings but are deduplicated (first wins).

### Example Module

```python
# modules/60-dev.py
"""Development: CLI tooling, runtimes, and formatters/linters."""

PACKAGES = [
    "btop",
    "fastfetch",
    "git",
    "aur:oh-my-pi-bin",
    "bun",
    "uv",
    "ruff",
    "shfmt",
]

SYSTEMD_UNITS = []
SYSTEMD_USER_UNITS = []
CHANGE_HOOKS = []
POST_HOOKS = []
CRITICAL = False
```

---

## System File Deployment (`files/`)

Files under `files/` are deployed to `/` preserving directory structure.

### Permission Prefixes

Prefix filenames with octal mode to set custom permissions:

| Prefix | Example        | Deployed As               | Mode                            |
| ------ | -------------- | ------------------------- | ------------------------------- |
| `644.` | `644.myconfig` | `/etc/myconfig`           | `0o644` (default)               |
| `755.` | `755.myscript` | `/usr/local/bin/myscript` | `0o755` (executable)            |
| `440.` | `440.wheel`    | `/etc/sudoers.d/wheel`    | `0o440` (root read, wheel read) |
| `600.` | `600.secret`   | `/etc/secret`             | `0o600` (root only)             |

Default: `0o644` for regular files, `0o755` if executable bit set.

---

## Dotfile Management (`home/`)

Files under `home/` are symlinked to `~` (e.g., `home/.config/ghostty/config` → `~/.config/ghostty/config`).

- Parent directories created automatically with correct ownership.
- Broken symlinks pointing into the repo are silently cleaned on each run.

---

## Safety Guardrails (`lib/safety.py`)

Before any mutating operation (`sync`, `upgrade`), mandatory pre-flight checks run:

### 1. Critical Package Lock

Verifies that all critical packages are present in the merged `PACKAGES` list:

- `base`, `base-devel`, `sudo`, `python`, `decman`
- Kernel (`linux-cachyos`, `linux`, `linux-lts`, etc.)
- Bootloader (`limine`, `grub`, `systemd-boot`, `refind`, `efistub`)
- Network (`networkmanager`, `iwd`, `bluez`)
- Audio (`pipewire`, `wireplumber`)
- Filesystems (`btrfs-progs`, `snapper`, `zram-generator`)
- Security (`ufw`, `polkit`, `gnome-keyring`, `sbctl`)

**Aborts with clear error** if any critical package would be removed.

### 2. Config Linting

Validates staged files in `files/` before copying to `/`:

- `visudo -cf` on `/etc/sudoers` and `/etc/sudoers.d/*`
- `modprobe --dry-run` on `/etc/modprobe.d/*.conf`
- `systemd-sysctl --validate` on `/etc/sysctl.d/*.conf`
- `systemd-analyze verify` on systemd unit files
- Warns on world-writable critical configs

### 3. Automatic Backup & Snapshot

Before overwriting any live file in `/`:

- Backs up original to `/var/backups/decman/<timestamp>/` with metadata manifest
- Triggers `snapper` pre-snapshot (if configured for root) with description `decman sync <timestamp>`

### 4. Safe Package Removal

Never silently removes explicitly installed packages not in `PACKAGES`:

- Lists all packages to be removed
- Requires interactive confirmation (unless `--force`)

---

## Drift Detection

### `pkgdrift` — Package Drift

Compares `pacman -Qeq` (explicitly installed) against declared `PACKAGES` + `aur:` packages.

- `diff`/`sync`/`upgrade`: Reports count and names.
- `save`: Interactive prompt to add each to `modules/99-unsorted.py`.

### `sysdrift` — System File Drift

Scans `/etc` and `/usr/local` for files not managed by `decman` (via `pacman -Qlq` + `pacman -Qii` `[modified]`), excluding `IGNORE_RE` patterns.

- `diff`: Lists unmanaged paths.
- `save`: Per-file interactive: `[a]dd to files/`, `[i]gnore (add to IGNORE_RE)`, `[t]rash`, `[s]kip`.
- `sync`/`upgrade`: Prompts to trash unmanaged paths (interactive).

### `IGNORE_RE` Customization

Edit `_IGNORE_PATTERNS` in `source.py` to exclude paths from `sysdrift` (machine-specific state, generated files, etc.).

---

## Trash-Based Cleanup

Deleted drift files are moved to `~/.local/share/Trash` (freedesktop.org spec) with `.trashinfo` metadata — recoverable via file manager or `trash-cli`.

---

## Development

### Code Quality

```bash
ruff check .      # Lint
ruff format .     # Format
```

### Testing Modes

```bash
sudo decman --params diff --dry-run   # Safe audit preview
sudo decman --params save --dry-run   # Preview state capture
sudo decman --dry-run                 # Preview sync
```

---

## License

MIT — do whatever, but don't blame me if it breaks. (The safety guards try their best.)
