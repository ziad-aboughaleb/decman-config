"""Development: CLI tooling, runtimes, and formatters/linters."""

PACKAGES = [
  # cli utilities
  "antigravity-cli",
  "aur:gortex-bin",
  "aur:oh-my-pi-bin",
  "btop",
  "eza",
  "fastfetch",
  "git",
  "github-cli",
  "lazygit",
  "nano",
  "openssh",
  "ripgrep",
  # runtimes & package managers
  "bun",
  "uv",
  # formatters & linters
  "aur:tex-fmt-bin",
  "aur:treefmt",
  "clang",
  "jq",
  "ruff",
  "shfmt",
  "stylua",
  "taplo-cli",
]

SYSTEM_UNITS = []
USER_UNITS = []

CHANGE_HOOKS = {}
POST_HOOKS = []
