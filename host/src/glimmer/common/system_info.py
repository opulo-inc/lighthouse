# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Provides information about the system that's helpful for error reports or
debugging."""

import functools
import platform
import subprocess
import sysconfig
from pathlib import Path
from typing import Any

import pydantic


class PythonInfo(pydantic.BaseModel):
    platform: str
    install_scheme: str
    site_packages: str
    prefix: str
    configure_args: str
    cc: str
    cxx: str
    cflags: str


class SystemInfo(pydantic.BaseModel):
    hostname: str
    platform: str
    python_version: str
    os_name: str
    os_version: str
    model: str
    kernel_name: str
    kernel_version: str
    cpu_name: str
    cpu_cores: int
    cpu_freq: float
    cpu_arch: str
    memory: float
    python_info: PythonInfo


@functools.cache
def python_info():
    return PythonInfo(
        platform=sysconfig.get_platform(),
        install_scheme=sysconfig.get_default_scheme(),
        site_packages=sysconfig.get_path("platlib"),
        prefix=sysconfig.get_config_var("prefix"),
        configure_args=sysconfig.get_config_var(name="CONFIG_ARGS"),
        cc=sysconfig.get_config_var("CC"),
        cflags=sysconfig.get_config_var("CFLAGS"),
        cxx=sysconfig.get_config_var("CXX"),
    )


@functools.cache
def system_info():
    info: dict[str, Any] = dict(
        hostname=platform.node(),
        platform=platform.platform(),
        python_version=platform.python_version(),
        kernel_name=platform.system(),
        kernel_version=platform.release(),
        cpu_arch=platform.machine(),
        python_info=python_info(),
        model="unknown",
    )

    if is_macos():
        info.update(_mac_info())
    elif is_linux():
        info.update(_linux_info())
    else:
        msg = f"Platform {platform.platform()} not supported"
        raise RuntimeError(msg)

    return SystemInfo(**info)


def _mac_info():
    os_version, _, _ = platform.mac_ver()
    model = subprocess.getoutput("sysctl -n hw.model")
    cpu = subprocess.getoutput("sysctl -n machdep.cpu.brand_string")
    cores = int(subprocess.getoutput("sysctl -n hw.logicalcpu_max"))
    ram = int(subprocess.getoutput("sysctl -n hw.memsize")) / 1024 / 1024 / 1024

    return dict(
        os_name="macOS",
        os_version=os_version,
        model=model,
        cpu_name=cpu,
        cpu_cores=cores,
        cpu_freq=0,  # No easy way to determine this for post M1 CPUs
        memory=ram,
    )


def _linux_info():
    info = platform.freedesktop_os_release()
    os_name = info["NAME"]
    os_version = info.get("VERSION", info.get("VERSION_CODENAME", "Unknown"))

    try:
        model = Path("/sys/firmware/devicetree/base/model").read_text()
    except FileNotFoundError:
        model = "unknown"

    cpu = "unknown"
    cores = 1
    cpu_speed = 0

    cpuinfo = Path("/proc/cpuinfo").read_text()
    for line in cpuinfo.splitlines():
        if line.startswith("processor"):
            _, v = line.split(":", 1)
            cores = int(v.strip())
        if line.startswith("Hardware"):
            _, v = line.split(":", 1)
            cpu = v.strip()
        if line.startswith("cpu MHz"):
            _, v = line.split(":", 1)
            cpu_speed = float(v)

    if cpu_speed == 0:
        cpu_speed = float(Path("/sys/devices/system/cpu/cpu0/cpufreq/scaling_max_freq").read_text()) / 10_000_000

    ram = 0
    meminfo = Path("/proc/meminfo").read_text()
    for line in meminfo.splitlines():
        if line.startswith("MemTotal"):
            v = line.split(" ")[-2]
            ram = round(float(v) / 1024 / 1024)
            break

    return dict(
        os_name=os_name,
        os_version=os_version,
        model=model,
        cpu_name=cpu,
        cpu_cores=cores,
        cpu_freq=cpu_speed,
        memory=ram,
    )


def is_linux():
    return platform.system() == "Linux"


def is_macos():
    return platform.system() == "Darwin"


if __name__ == "__main__":
    from rich import print

    print(system_info())
