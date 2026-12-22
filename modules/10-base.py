"""Base system: kernel, boot, networking, audio, core daemons.

Everything here is machine-independent. Hardware-conditional packages live in
00-hardware.py; per-user applications live in desktop.py, dev.py, apps.py, and gaming.py.
"""

PACKAGES = [
  # aur / meta & package management
  "aur:decman",
  "aur:trued",
  "devtools",
  "pacman-contrib",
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
  "openbsd-netcat",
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

SYSTEM_UNITS = [
  "NetworkManager-dispatcher.service",
  "NetworkManager-wait-online.service",
  "NetworkManager.service",
  "autovt@tty1.service",
  "bluetooth.service",
  "cachyos-rate-mirrors.timer",
  "fstrim.timer",
  "getty@.service",
  "limine-snapper-sync.service",
  "snapper-cleanup.timer",
  "snapper-timeline.timer",
  "sshd.service",
  "systemd-timesyncd.service",
  "tlp.service",
  "ufw.service",
]

USER_UNITS = [
  "pipewire-pulse.socket",
  "pipewire.socket",
  "wireplumber.service",
]

CHANGE_HOOKS = {
  "/etc/mkinitcpio.conf": ["mkinitcpio -P"],
  "/etc/mkinitcpio.d/": ["mkinitcpio -P"],
  "/boot/limine.conf": ["limine-install"],
  "/etc/snapper/configs/root": ["snapper-pacman-grub"],
  "/etc/systemd/system.conf": ["systemctl daemon-reload"],
  "/etc/dbus-1/system.d/": ["systemctl daemon-reload"],
}
POST_HOOKS = [
  "limine-snapper-sync",
]
