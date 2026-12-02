"""Development: CLI tooling, runtimes, and formatters/linters."""

PACKAGES = [
  # cli utilities
  "aur:oh-my-pi-bin",
  "aur:graphify-bin",
  "aur:k6-bin",
  "btop",
  "fastfetch",
  "github-cli",
  "git",
  "nano",
  # runtimes & package managers
  "bun",
  "uv",
  # formatters & linters
  "aur:tex-fmt-bin",
  "aur:treefmt",
  "jq",
  "ruff",
  "shfmt",
  "stylua",
  "taplo-cli",
]

SYSTEMD_UNITS: list[str] = []
SYSTEMD_USER_UNITS: list[str] = []
CHANGE_HOOKS: list[str] = []
POST_HOOKS: list[str] = []
CRITICAL: bool = False
