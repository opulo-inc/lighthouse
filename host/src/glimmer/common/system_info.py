# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Provides information about the system that's helpful for error reports or
debugging."""

import json
import os
import platform
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass(slots=True, frozen=True, kw_only=True)
class SystemInfo:
    hostname: str
    os_name: str
    os_version: str

    kernel_name: str
    kernel_version: str
    cpu_name: str
    cpu_cores: int
    cpu_arch: str

    id: str | None = None
    """Unique host id, typically /etc/machine-id or similar. May be None if not available."""

    model: str | None = None

    uptime: float | None = None
    """Uptime in seconds"""

    mem_total: int | None = None
    """In bytes"""
    mem_used: int | None = None
    mem_used_percent: float | None = None

    swap_total: int | None = None
    swap_used: int | None = None
    swap_used_percent: float | None = None

    load_avg_1min: float | None = None
    load_avg_5min: float | None = None
    load_avg_15min: float | None = None

    disk_total: int | None = None
    disk_used: int | None = None
    disk_used_percent: float | None = None

    python_version: str


def system_info() -> SystemInfo:
    if is_macos():
        return _mac_info()
    if is_linux():
        return _linux_info()

    msg = f"Platform {platform.platform()} not supported"
    raise RuntimeError(msg)


def _mac_info():
    match = re.search(r'"IOPlatformUUID" = "(.+)"', subprocess.getoutput("ioreg -rd1 -c IOPlatformExpertDevice"))

    if match:
        host_id = match.group(1)
    else:
        host_id = None

    os_version, _, _ = platform.mac_ver()
    model = subprocess.getoutput("sysctl -n hw.model")
    cpu = subprocess.getoutput("sysctl -n machdep.cpu.brand_string")
    cores = int(subprocess.getoutput("sysctl -n hw.logicalcpu_max"))
    mem_total = int(subprocess.getoutput("sysctl -n hw.memsize"))
    mem_used_percent = float(subprocess.getoutput("sysctl -n kern.memorystatus_level"))

    # NOTE: TODO: Some parts not implemented at the moment, since our target platform is linux.

    return SystemInfo(
        id=host_id,
        hostname=platform.node(),
        os_name="macOS",
        os_version=os_version,
        kernel_name=platform.platform(),
        kernel_version=platform.release(),
        cpu_arch=platform.machine(),
        model=model,
        cpu_name=cpu,
        cpu_cores=cores,
        mem_total=mem_total,
        mem_used_percent=mem_used_percent,
        uptime=0,
        python_version=platform.python_version(),
    )


def _linux_info():
    machine_id = Path("/etc/machine-id").read_text()

    info = platform.freedesktop_os_release()
    os_name = info["NAME"]
    os_version = info.get(
        "VERSION",
        info.get(
            "VERSION_CODENAME",
            info.get(
                "VERSION_ID",
                "Unknown",
            ),
        ),
    )

    try:
        # This should be available on Raspberry Pi
        model = Path("/sys/firmware/devicetree/base/model").read_text()
    except FileNotFoundError:
        model = None

    cores = int(subprocess.getoutput("nproc"))

    try:
        lscpu = json.loads(subprocess.getoutput("lscpu --json --hierarchic=never"))
        fields = {entry["field"]: entry["data"] for entry in lscpu["lscpu"]}
        cpu_name = fields.get("Model name:", "unknown")
    except:  # noqa: E722
        cpu_name = "Unknown"

    meminfo = {}
    for line in Path("/proc/meminfo").read_text().splitlines():
        k, v = line.split(":", 1)
        v = v.strip().removesuffix(" kB")
        meminfo[k] = int(v)

    mem_total = meminfo.get("MemTotal", 0) * 1024
    mem_used = meminfo.get("MemTotal", 0) - meminfo.get("MemAvailable", 0)
    mem_used_percent = mem_used / mem_total * 100 if mem_total > 0 else None

    swap_total = meminfo.get("SwapTotal", 0) * 1024
    swap_used = swap_total - meminfo.get("SwapFree", 0) * 1024
    swap_used_percent = swap_used / swap_total * 100 if swap_total > 0 else None

    try:
        findmnt = json.loads(subprocess.getoutput("findmnt --df --bytes --json /"))["filesystems"][0]
        disk_total = int(findmnt["size"])
        disk_used = int(findmnt["used"])
        disk_used_percent = float(findmnt["use%"].strip("%"))
    except:  # noqa: E722
        disk_total = None
        disk_used = None
        disk_used_percent = None

    uptime = float(Path("/proc/uptime").read_text().split()[0])

    load_1, load_5, load_15 = os.getloadavg()

    return SystemInfo(
        id=machine_id,
        hostname=platform.node(),
        uptime=uptime,
        os_name=os_name,
        os_version=os_version,
        kernel_name=platform.platform(),
        kernel_version=platform.release(),
        cpu_arch=platform.machine(),
        model=model,
        cpu_name=cpu_name,
        cpu_cores=cores,
        mem_total=mem_total,
        mem_used=mem_used,
        mem_used_percent=mem_used_percent,
        swap_total=swap_total,
        swap_used=swap_used,
        swap_used_percent=swap_used_percent,
        disk_total=disk_total,
        disk_used=disk_used,
        disk_used_percent=disk_used_percent,
        load_avg_1min=load_1,
        load_avg_5min=load_5,
        load_avg_15min=load_15,
        python_version=platform.python_version(),
    )


def is_linux():
    return platform.system() == "Linux"


def is_macos():
    return platform.system() == "Darwin"


if __name__ == "__main__":
    from rich import print

    print(system_info())
