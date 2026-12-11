"""Base system: kernel, boot, networking, audio, core daemons.

Everything here is machine-independent. Hardware-conditional packages live in
00-hardware.py; per-user applications live in desktop.py, dev.py, apps.py, and gaming.py.
"""

PACKAGES = [
  # aur / meta & package management
  "aur:decman",
  "devtools",
  # bootloader, filesystems & snapshots
  "btrfs-progs",
  "dosfstools",
  "efibootmgr",
  "limine",
  "limine-snapper-sync",
  "snap-pac",
  "snapper",
  # kernel & core tooling
  "base",
  "base-devel",
  "cachyos-keyring",
  "cachyos-mirrorlist",
  "cachyos-rate-mirrors",
  "cachyos-v3-mirrorlist",
  "cachyos-v4-mirrorlist",
  "linux-cachyos",
  "linux-cachyos-headers",
  "linux-firmware",
  "mkinitcpio",
  "sof-firmware",
  # core system packages (declared explicitly for safety checks)
  "cryptsetup",
  "dbus-broker-units",
  "glibc",
  "lvm2",
  "mdadm",
  "polkit",
  "python",
  "systemd",
  "systemd-sysvcompat",
  # networking & security
  "bluez",
  "bluez-utils",
  "gnome-keyring",
  "iwd",
  "networkmanager",
  "sbctl",
  "sudo",
  "ufw",
  # audio (pipewire)
  "gst-plugin-pipewire",
  "libpulse",
  "pipewire",
  "pipewire-alsa",
  "pipewire-jack",
  "pipewire-pulse",
  "wireplumber",
  # system daemons
  "zram-generator",
]

SYSTEMD_UNITS = [
  "NetworkManager.service",
  "bluetooth.service",
  "cachyos-rate-mirrors.timer",
  "fstrim.timer",
  "getty@tty1.service",
  "snapper-cleanup.timer",
  "snapper-timeline.timer",
  "systemd-timesyncd.service",
  "limine-snapper-sync.service",
  "ufw.service",
]

SYSTEMD_USER_UNITS = [
  "pipewire-pulse.socket",
  "pipewire.socket",
  "wireplumber.service",
]

CHANGE_HOOKS = [
  "limine-update && limine-snapper-sync",
]

POST_HOOKS = []
CRITICAL = True  # Base system packages are critical for boot
