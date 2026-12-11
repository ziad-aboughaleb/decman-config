"""Development: CLI tooling, runtimes, and formatters/linters."""

PACKAGES = [
  # cli utilities
  "aur:graphify-bin",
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

SYSTEMD_UNITS = []
SYSTEMD_USER_UNITS = []
CHANGE_HOOKS = []
POST_HOOKS = []
CRITICAL = False
