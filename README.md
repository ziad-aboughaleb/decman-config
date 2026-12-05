# decman-config

**Declarative, reproducible Arch/CachyOS system configuration driven by [decman](https://github.com/ziad87/decman).**

Run `source.py` to converge the live machine to the declared state: packages, services, system files, and user configs — all with hardware auto-detection, drift auditing, and snapshot-based rollback.

---

## Quickstart

### Prerequisites

- **CachyOS** (or Arch with CachyOS repos enabled)
- **root** for system deployment (`sudo ./source.py`)
- **decman** installed (provided by `aur:decman` in the base module)

### Install & Apply

```bash
# 1. Clone to a persistent location
git clone https://github.com/ziad87/decman-config.git
cd decman-config

# 2. First run: installs packages, enables services, deploys files, creates symlinks
sudo ./source.py

# 3. Optional: upgrade packages on subsequent runs
sudo ./source.py upgrade

# 4. Dry-run to preview changes without applying
sudo ./source.py --dry-run
```

> The script auto-detects the repo location via `/var/lib/decman/store.json` or `CWD`. Run from the clone directory.

---

## Usage

| Command                      | Effect                                                      |
| ---------------------------- | ----------------------------------------------------------- |
| `sudo ./source.py`           | Full convergence (packages, units, files, symlinks, audits) |
| `sudo ./source.py upgrade`   | Same + `pacman -Syu` before applying                        |
| `sudo ./source.py --dry-run` | Print summary, show drift, **no changes**                   |
| `sudo ./source.py --print`   | Alias for `--dry-run`                                       |

**Interactive prompts** (only when stdin is a TTY and not `--dry-run`):

- Pull live `/etc` edits back into the repo
- Move unmanaged system files to `~/.local/share/Trash`

---

## Configuration Model

This repo uses a **module system** (`modules/*.py`, loaded in lexical order). Each module declares:

- `PACKAGES` — native packages; prefix `aur:` for AUR
- `SYSTEMD_UNITS` — system services to enable
- `SYSTEMD_USER_UNITS` — user services (enabled for `SUDO_USER`)
- `CHANGE_HOOKS` — shell commands run on any file change
- `POST_HOOKS` — shell commands run after package updates

**File deployment:**

- `files/` → deployed to `/` as `root:root` (executable bits preserved; prefix filename with `NNN.` for explicit mode, e.g. `755.limine.conf`)
- `home/` → symlinked into `$HOME` as `$USER:$USER`

**Drift exclusions** (hardcoded in `source.py`): identity files (`/etc/passwd*`, `/etc/shadow*`, etc.), boot config, keys/certs, network state, and generated artifacts (`*.pacsave`, `*.log`, `*cache*`).

---

## Development

```bash
# Syntax check (stdlib only, no decman required)
python3 -m py_compile modules/*.py source.py

# Run hardware detection standalone
python3 modules/00-hardware.py

# Lint (if ruff installed)
ruff check source.py modules/
```

No formal test suite; the **dry-run** (`sudo ./source.py --dry-run`) is the primary verification.

---

## Customizing

1. Edit modules under `modules/` to add/remove packages and services
2. Edit system files under `files/` (preserve mode prefixes)
3. Edit user config under `home/`
4. Test with `sudo ./source.py --dry-run`
5. Apply with `sudo ./source.py`

---

## License

No explicit `LICENSE` file. Configuration is personal/system-specific; adapt freely.
