# hardware.py (no imports needed)

CPU_PACKAGES = {
  "intel": "intel-ucode",
  "amd": "amd-ucode",
}

GPU_PACKAGES = {
  "amd": {"lib32-mesa", "lib32-vulkan-icd-loader", "lib32-vulkan-radeon", "mesa", "vulkan-radeon"},
  "nvidia": {
    "lib32-nvidia-utils",
    "lib32-vulkan-icd-loader",
    "libva-nvidia-driver",
    "nvidia-open-dkms",
    "nvidia-utils",
  },
  "intel": {
    "intel-media-driver",
    "lib32-mesa",
    "lib32-vulkan-icd-loader",
    "lib32-vulkan-intel",
    "mesa",
    "vulkan-intel",
  },
}

_packages = set()

if __cpu_vendor__ in CPU_PACKAGES:
  _packages.add(CPU_PACKAGES[__cpu_vendor__])

for _vendor in __gpu_vendors__:
  _packages |= GPU_PACKAGES.get(_vendor, set())

if "nvidia" in __gpu_vendors__ and len(__gpu_vendors__) > 1:
  _packages.add("nvidia-prime")

SYSTEM_UNITS = []
if __is_laptop__:
  _packages |= {"brightnessctl", "powertop", "tlp"}
  SYSTEM_UNITS.append("tlp.service")

PACKAGES = sorted(_packages)
USER_UNITS = []
CHANGE_HOOKS = {}
POST_HOOKS = []
