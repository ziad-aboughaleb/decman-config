"""Hardware: CPU microcode, GPU drivers, and laptop power tooling.

Unlike the other modules, this one detects hardware at import time and exposes
the same PACKAGES / SYSTEMD_UNITS interface so source.py treats it identically.
Stays importable without decman or root using stdlib only.
"""

import pathlib
import platform

CPUINFO = pathlib.Path("/proc/cpuinfo")
PCI_DEVICES = pathlib.Path("/sys/bus/pci/devices")
POWER_SUPPLY = pathlib.Path("/sys/class/power_supply")
MODULES_DIR = pathlib.Path("/usr/lib/modules")

CPU_PACKAGES: dict[str, str] = {
  "GenuineIntel": "intel-ucode",
  "AuthenticAMD": "amd-ucode",
}

# PCI vendor ID -> core GPU + 32-bit Vulkan/OpenGL packages (for Steam/Proton)
GPU_PACKAGES: dict[str, set[str]] = {
  "0x1002": {
    "lib32-mesa",
    "lib32-vulkan-icd-loader",
    "lib32-vulkan-radeon",
    "mesa",
    "vulkan-radeon",
  },
  "0x10de": {
    "lib32-nvidia-utils",
    "lib32-vulkan-icd-loader",
    "libva-nvidia-driver",
    "nvidia-open-dkms",
    "nvidia-utils",
  },
  "0x8086": {
    "intel-media-driver",
    "lib32-mesa",
    "lib32-vulkan-icd-loader",
    "lib32-vulkan-intel",
    "mesa",
    "vulkan-intel",
  },
}


def _read_text(path: pathlib.Path) -> str:
  try:
    return path.read_text(encoding="utf-8", errors="replace").strip()
  except OSError:
    return ""


def _cpu_vendor() -> str | None:
  for line in _read_text(CPUINFO).splitlines():
    if line.startswith("vendor_id"):
      _, _, vendor = line.partition(":")
      return vendor.strip()
  return None


def _gpu_vendor_ids() -> set[str]:
  ids: set[str] = set()
  for device in PCI_DEVICES.glob("*"):
    if _read_text(device / "class").startswith("0x03"):
      vendor = _read_text(device / "vendor").lower()
      if vendor:
        ids.add(vendor)
  return ids


def _has_battery() -> bool:
  for supply in POWER_SUPPLY.glob("*"):
    if _read_text(supply / "type").lower() == "battery":
      scope = _read_text(supply / "scope").lower()
      if scope in ("", "system"):
        return True
  return False


def _kernel_headers() -> str | None:
  # Arch stores the kernel package name (e.g., "linux", "linux-zen") in pkgbase
  pkgbase = _read_text(MODULES_DIR / platform.release() / "pkgbase")
  return f"{pkgbase}-headers" if pkgbase else None


CPU_VENDOR = _cpu_vendor()
GPU_VENDORS = _gpu_vendor_ids()
IS_LAPTOP = _has_battery()

_packages: set[str] = set()

if CPU_VENDOR in CPU_PACKAGES:
  _packages.add(CPU_PACKAGES[CPU_VENDOR])

for _vendor in GPU_VENDORS:
  _packages |= GPU_PACKAGES.get(_vendor, set())

if "0x10de" in GPU_VENDORS:
  if len(GPU_VENDORS) > 1:
    _packages.add("nvidia-prime")
  if _headers := _kernel_headers():
    _packages.add(_headers)

SYSTEMD_UNITS: list[str] = []
if IS_LAPTOP:
  _packages |= {"brightnessctl", "powertop", "tlp"}
  SYSTEMD_UNITS.append("tlp.service")

PACKAGES = sorted(_packages)
SYSTEMD_USER_UNITS: list[str] = []
CHANGE_HOOKS: list[str] = []
POST_HOOKS: list[str] = []
CRITICAL: bool = True  # Hardware packages are critical for boot

if __name__ == "__main__":
  print("cpu:", CPU_VENDOR)
  print("gpu vendor ids:", sorted(GPU_VENDORS))
  print("laptop:", IS_LAPTOP)
  print("packages:", PACKAGES)
  print("units:", SYSTEMD_UNITS)
