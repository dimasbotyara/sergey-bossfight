# -*- coding: utf-8 -*-
"""Сбор сведений о железе, ОС и окружении игры для цветного стартового вывода и консоли.

Только стандартная библиотека Python (+ уже существующий в игре `pygame`).
Все обращения к файлам ОС, реестру Windows, `sysctl`/`lspci` обёрнуты в безопасные проверки
и короткие таймауты: если чего-то в системе нет (например, контейнер без `/sys` или Windows без
`lspci`) — функции просто вернут то, что удалось узнать, без единой ошибки.
"""
from __future__ import annotations

import os
import platform
import re
import shutil
import struct
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from game import __version__

# Известные PCI vendor ID производителей видеокарт/чипов:
PCI_VENDORS: dict[int, str] = {
    0x10DE: "NVIDIA",
    0x1002: "AMD / ATI",
    0x1022: "AMD",
    0x8086: "Intel",
    0x106E: "ATI (legacy)",
    0x1AF4: "Red Hat Virtio (виртуальная видеокарта)",
    0x15AD: "VMware SVGA (виртуальная видеокарта)",
    0x1234: "QEMU / Bochs VGA (виртуальная видеокарта)",
    0x1B36: "Red Hat QXL (виртуальная видеокарта)",
    0x1414: "Microsoft (Hyper-V / Basic Render)",
    0x1013: "Cirrus Logic",
    0x1A03: "ASPEED (графический чип сервера)",
    0x102B: "Matrox",
    0x5333: "SiS",
    0x1106: "VIA / S3",
    0x19E5: "Huawei / HiSilicon",
    0x14E4: "Broadcom",
}


def _read_text(path: Path | str, limit: int = 262144) -> str:
    try:
        p = Path(path)
        with open(p, "r", encoding="utf-8", errors="replace") as fh:
            return fh.read(limit)
    except Exception:
        return ""


def _run_cmd(args: list[str], timeout: float = 1.5) -> str:
    try:
        proc = subprocess.run(
            args,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
        )
        return proc.stdout or ""
    except Exception:
        return ""


def _clean_ws(text: str) -> str:
    return " ".join(str(text).split())


def format_bytes(num: int | float, decimals: int = 2) -> str:
    """Человекочитаемый размер в двоичных единицах: `15.62 ГиБ (16.77 ГБ)` или компактно в ГиБ.

    Используем понятный формат `N.NN ГиБ (X.X ГБ)` — одинаково ясно и игроку, и в README.
    """
    n = max(0, int(num))
    gib = n / (1024 ** 3)
    gb = n / (1000 ** 3)
    if n >= 1024 ** 3:
        return f"{gib:.{decimals}f} ГиБ ({gb:.1f} ГБ)"
    if n >= 1024 ** 2:
        return f"{n / (1024 ** 2):.0f} МиБ"
    if n >= 1024:
        return f"{n / 1024:.0f} КиБ"
    return f"{n} Б"


def format_short_mem(num: int | float) -> str:
    """Короткая подпись объёма памяти в ГиБ, например `15.62 ГиБ`."""
    n = max(0.0, float(num))
    if n >= 1024 ** 3:
        return f"{n / (1024 ** 3):.2f} ГиБ"
    if n >= 1024 ** 2:
        return f"{n / (1024 ** 2):.0f} МиБ"
    return f"{n / 1024:.0f} КиБ"


# ---------------------------------------------------------------------------
# Процессор (CPU)
# ---------------------------------------------------------------------------
def _cpu_from_proc() -> dict[str, Any]:
    info: dict[str, Any] = {"model": "", "physical_cores": None}
    raw = _read_text("/proc/cpuinfo")
    if not raw:
        return info
    models: list[str] = []
    cpu_cores_declared: list[int] = []
    physical_ids: set[str] = set()
    physical_core_pairs: set[tuple[str, str]] = set()

    for line in raw.splitlines():
        if ":" not in line:
            continue
        key, val = line.split(":", 1)
        k = key.strip().lower()
        v = val.strip()
        if k in ("model name", "hardware", "cpu model") and v and not models:
            models.append(v)
        elif k == "processor" and v and not models and not v.isdigit():
            models.append(v)
        elif k == "cpu cores":
            try:
                cpu_cores_declared.append(int(v))
            except ValueError:
                pass
        elif k == "physical id":
            physical_ids.add(v)
        elif k == "core id":
            # core id берём от последней записи physical id (обычно 1 сокет — достаточно max).
            physical_core_pairs.add((str(max(physical_ids) if physical_ids else "0"), v))

    if not models:
        for line in raw.splitlines():
            if line.startswith("Hardware"):
                models.append(line.split(":", 1)[1].strip())
                break
    if models:
        info["model"] = _clean_ws(models[0])
    if cpu_cores_declared and physical_ids:
        sockets = max(1, len(physical_ids))
        info["physical_cores"] = max(1, cpu_cores_declared[0]) * sockets
    elif physical_core_pairs:
        info["physical_cores"] = len(physical_core_pairs)
    return info


def _sysctl_int(name: str) -> int | None:
    if sys.platform != "darwin" or not shutil.which("sysctl"):
        return None
    out = _run_cmd(["sysctl", "-n", name], timeout=1.2).strip()
    try:
        return int(out) if out else None
    except ValueError:
        return None


def detect_cpu() -> dict[str, Any]:
    """Возвращает модель CPU, число ядер/потоков, макс. частоту и load average (если есть)."""
    model = ""
    physical_cores: int | None = None
    max_mhz: float | None = None

    if sys.platform.startswith("linux"):
        cinfo = _cpu_from_proc()
        model = str(cinfo.get("model") or "")
        physical_cores = cinfo.get("physical_cores")
        for freq_file in (
            "/sys/devices/system/cpu/cpu0/cpufreq/cpuinfo_max_freq",
            "/sys/devices/system/cpu/cpu0/cpufreq/scaling_max_freq",
        ):
            txt = _read_text(freq_file, 64).strip()
            if txt.isdigit():
                khz = float(int(txt))
                if khz > 1000:
                    max_mhz = round(khz / 1000.0, 1)
                    break
    elif sys.platform == "win32":
        try:
            import winreg

            key_path = r"HARDWARE\DESCRIPTION\System\CentralProcessor\0"
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_path) as k:
                model = _clean_ws(winreg.QueryValueEx(k, "ProcessorNameString")[0])
                try:
                    mhz_val = int(winreg.QueryValueEx(k, "~MHz")[0])
                    if mhz_val > 100:
                        max_mhz = float(mhz_val)
                except Exception:
                    pass
        except Exception:
            pass
        if not model:
            model = _clean_ws(os.environ.get("PROCESSOR_IDENTIFIER", ""))
    elif sys.platform == "darwin":
        out_brand = _run_cmd(["sysctl", "-n", "machdep.cpu.brand_string"], timeout=1.2).strip() if shutil.which("sysctl") else ""
        model = _clean_ws(out_brand) if out_brand else ""
        physical_cores = _sysctl_int("hw.physicalcpu")
        mhz_val = _sysctl_int("hw.cpufrequency_max")
        if mhz_val:
            max_mhz = round(mhz_val / 1_000_000.0, 1)

    if not model:
        model = _clean_ws(platform.processor() or platform.machine() or "Неизвестно")

    logical = int(os.cpu_count() or 1)
    affinity_cores: int | None = None
    try:
        if hasattr(os, "sched_getaffinity"):
            affinity_cores = len(os.sched_getaffinity(0))
    except Exception:
        affinity_cores = None

    loadavg: list[float] | None = None
    if hasattr(os, "getloadavg"):
        try:
            loadavg = [round(x, 2) for x in os.getloadavg()]
        except OSError:
            loadavg = None

    return {
        "model": model,
        "physical_cores": physical_cores,
        "logical_cores": logical,
        "affinity_cores": affinity_cores,
        "max_mhz": max_mhz,
        "loadavg": loadavg,
    }


# ---------------------------------------------------------------------------
# Оперативная память (ОЗУ)
# ---------------------------------------------------------------------------
def _meminfo_kb(raw: str, key: str) -> int | None:
    for line in raw.splitlines():
        if line.startswith(key + ":"):
            parts = line.split()
            if len(parts) >= 2 and parts[1].isdigit():
                return int(parts[1]) * 1024
    return None


def detect_ram() -> dict[str, int]:
    """Возвращает объём ОЗУ в байтах: всего, доступно, занято, своп, RSS процесса (если доступно)."""
    total = 0
    available = 0
    swap_total = 0

    if sys.platform.startswith("linux"):
        raw = _read_text("/proc/meminfo", 32768)
        total = _meminfo_kb(raw, "MemTotal") or 0
        available = _meminfo_kb(raw, "MemAvailable") or 0
        if not available:
            available = _meminfo_kb(raw, "MemFree") or 0
        swap_total = _meminfo_kb(raw, "SwapTotal") or 0
        if not total:
            try:
                pages = int(os.sysconf("SC_PHYS_PAGES"))
                page_sz = int(os.sysconf("SC_PAGE_SIZE"))
                total = pages * page_sz
            except Exception:
                total = 0

    if total == 0 and sys.platform == "win32":
        try:
            import ctypes

            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]

            st = MEMORYSTATUSEX()
            st.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st)):  # type: ignore[attr-defined]
                total = int(st.ullTotalPhys)
                available = int(st.ullAvailPhys)
        except Exception:
            pass

    if total == 0:
        try:
            pages = int(os.sysconf("SC_PHYS_PAGES"))
            page_sz = int(os.sysconf("SC_PAGE_SIZE"))
            total = pages * page_sz
        except Exception:
            total = 0
        if total > 0 and available == 0:
            try:
                avail_pages = int(os.sysconf("SC_AVPHYS_PAGES"))
                available = avail_pages * int(os.sysconf("SC_PAGE_SIZE"))
            except Exception:
                available = total // 2

    rss_bytes = 0
    if sys.platform.startswith("linux"):
        status_raw = _read_text("/proc/self/status", 65536)
        rss_kb = _meminfo_kb(status_raw, "VmRSS")
        if rss_kb:
            rss_bytes = rss_kb

    if available > total:
        available = total
    used = max(0, total - available) if total else 0
    return {
        "total_bytes": int(total),
        "available_bytes": int(available),
        "used_bytes": int(used),
        "swap_total_bytes": int(swap_total),
        "process_rss_bytes": int(rss_bytes),
    }


# ---------------------------------------------------------------------------
# Видеокарта (GPU) и видеорежим
# ---------------------------------------------------------------------------
def _lspci_gpus() -> list[str]:
    """Пробует получить маркетинговые названия видеокарт через системный `lspci` (если утилита есть)."""
    exe = shutil.which("lspci")
    if not exe:
        return []
    raw = _run_cmd([exe, "-nn"], timeout=1.8)
    found: list[str] = []
    for line in raw.splitlines():
        low = line.lower()
        if "vga compatible controller" in low or "3d controller" in low or "display controller" in low:
            # Формат строки `lspci -nn`:
            # `01:00.0 VGA compatible controller [0300]: NVIDIA Corporation ... [10de:2480] (rev a1)`
            desc = line
            for marker in ("VGA compatible controller", "3D controller", "Display controller"):
                idx = line.find(marker)
                if idx != -1:
                    desc = line[idx + len(marker):]
                    break
            desc = desc.lstrip(": ").strip()
            desc = re.sub(r"\s*\((rev|prog-if)\s+[^)]*\)\s*$", "", desc)
            # Убираем хвостовые квадратные скобки `[10de:2480]` для читаемости, но оставляем название чипа.
            desc = re.sub(r"\s*\[[0-9a-fA-F]{4}:[0-9a-fA-F]{4}\]\s*$", "", desc).strip()
            if desc and desc not in found:
                found.append(desc)
    return found


def _linux_gpus() -> tuple[list[str], list[str]]:
    """Ищет GPU на Linux: NVIDIA `/proc`, `lspci`, PCI-класс 0x03 в `/sys/bus/pci/devices` + драйверы DRM."""
    names: list[str] = []
    drivers: list[str] = []

    # 1) Проприетарный драйвер NVIDIA часто пишет точную модель в /proc:
    for info_file in sorted(Path("/proc/driver/nvidia/gpus").glob("*/information")) if Path("/proc/driver/nvidia/gpus").exists() else []:
        txt = _read_text(info_file, 8192)
        for ln in txt.splitlines():
            if ln.startswith("Model:"):
                model = _clean_ws(ln.split(":", 1)[1])
                if model and model not in names:
                    names.append(model)

    # 2) lspci, если установлен в системе (даёт самые точные коммерческие названия):
    for gpu in _lspci_gpus():
        if gpu not in names:
            names.append(gpu)

    # 3) Чистый стандартный интерфейс ядра без внешних утилит — sysfs PCI устройства класса 0x03xxxx:
    pci_dir = Path("/sys/bus/pci/devices")
    if pci_dir.is_dir():
        try:
            dev_dirs = sorted(p for p in pci_dir.iterdir() if p.is_dir() or p.is_symlink())
        except OSError:
            dev_dirs = []
        for dev in dev_dirs:
            cls_txt = _read_text(dev / "class", 64).strip()
            if not cls_txt.startswith("0x"):
                continue
            try:
                cls_val = int(cls_txt, 16)
            except ValueError:
                continue
            if (cls_val >> 16) != 0x03:  # VGA (0x03), 3D controller (0x0302), Display (0x0380)
                continue
            vendor_txt = _read_text(dev / "vendor", 32).strip()
            device_txt = _read_text(dev / "device", 32).strip()
            vendor_id = int(vendor_txt, 16) if vendor_txt.startswith("0x") else -1
            dev_hex = device_txt[2:].upper() if device_txt.startswith("0x") else device_txt.upper()
            vendor_name = PCI_VENDORS.get(vendor_id, f"PCI vendor {vendor_txt or '?'}")
            drv_name = ""
            try:
                link = os.readlink(dev / "driver")
                drv_name = os.path.basename(link.rstrip("/"))
            except OSError:
                pass
            if drv_name and drv_name not in drivers:
                drivers.append(drv_name)
            # Если такой vendor уже найден из lspci или NVIDIA Model — не дублируем грубой строкой PCI ID.
            already = any(vendor_name.split()[0].lower() in n.lower() for n in names if vendor_name != "AMD") or (
                vendor_id in (0x1002, 0x1022) and any(("amd" in n.lower() or "radeon" in n.lower()) for n in names)
            )
            if not already:
                pretty_drv = f", драйвер {drv_name}" if drv_name else ""
                card_id = dev.name  # например 0000:01:00.0
                label = f"{vendor_name} GPU (PCI {dev_hex}{pretty_drv}, {card_id})"
                if label not in names:
                    names.append(label)

    # Драйверы DRM из /sys/class/drm, даже если vendor не попал в список:
    drm_dir = Path("/sys/class/drm")
    if drm_dir.is_dir():
        try:
            cards = sorted(p for p in drm_dir.glob("card*") if (p / "device").exists())
        except OSError:
            cards = []
        for card in cards:
            try:
                link = os.readlink(card / "device" / "driver")
                drv = os.path.basename(link.rstrip("/"))
                if drv and drv not in drivers:
                    drivers.append(drv)
            except OSError:
                pass

    return names, drivers


def _windows_gpus() -> list[str]:
    """Читает названия видеоадаптеров из ветки реестра видеокласса (`DriverDesc`)."""
    if sys.platform != "win32":
        return []
    names: list[str] = []
    try:
        import winreg

        base_path = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, base_path) as base:
            idx = 0
            while True:
                try:
                    sub_name = winreg.EnumKey(base, idx)
                except OSError:
                    break
                idx += 1
                if not (sub_name.isdigit() and len(sub_name) == 4):
                    continue
                try:
                    with winreg.OpenKey(base, sub_name) as sub:
                        desc = _clean_ws(winreg.QueryValueEx(sub, "DriverDesc")[0])
                        if desc and desc not in names:
                            names.append(desc)
                except OSError:
                    continue
    except Exception:
        pass
    return names


def _macos_gpus() -> list[str]:
    if sys.platform != "darwin":
        return []
    if not shutil.which("system_profiler"):
        return []
    out = _run_cmd(["system_profiler", "SPDisplaysDataType", "-detailLevel", "mini"], timeout=3.0)
    found: list[str] = []
    for ln in out.splitlines():
        s = ln.strip()
        if s.startswith("Chipset Model:"):
            model = _clean_ws(s.split(":", 1)[1])
            if model and model not in found:
                found.append(model)
    return found


def detect_gpus(app=None) -> dict[str, Any]:
    """Возвращает список видеокарт (если удалось определить), драйвер SDL2 и параметры окна/экрана."""
    names: list[str] = []
    kernel_drivers: list[str] = []
    try:
        if sys.platform.startswith("linux"):
            names, kernel_drivers = _linux_gpus()
        elif sys.platform == "win32":
            names = _windows_gpus()
        elif sys.platform == "darwin":
            names = _macos_gpus()
    except Exception:
        names = names or []

    sdl_driver = ""
    display_info: dict[str, Any] = {}
    try:
        import pygame

        if pygame.display.get_init():
            try:
                sdl_driver = str(pygame.display.get_driver() or "")
            except pygame.error:
                sdl_driver = ""
            info = pygame.display.Info()
            surf = pygame.display.get_surface()
            win_size = list(surf.get_size()) if surf is not None else [info.current_w, info.current_h]
            desk_sizes: list[list[int]] = []
            try:
                desk_sizes = [list(map(int, s)) for s in pygame.display.get_desktop_sizes()[:4]]
            except Exception:
                pass
            display_info = {
                "window_size": win_size,
                "canvas_size": [1280, 720],
                "desktop_sizes": desk_sizes,
                "bits_per_pixel": int(getattr(info, "bitsize", 0) or 0),
                "hw_surface": bool(getattr(info, "hw", 0)),
                "wm_supported": bool(getattr(info, "wm", 0)),
                "video_mem": int(getattr(info, "video_mem", 0) or 0),
            }
    except Exception:
        pass

    if app is not None:
        try:
            if getattr(app, "screen", None) is not None:
                display_info["window_size"] = list(app.screen.get_size())
            st = getattr(app, "settings", None)
            if st is not None:
                display_info["display_mode"] = st.get("display_mode", "windowed")
        except Exception:
            pass

    return {
        "gpus": names,
        "kernel_drivers": kernel_drivers,
        "sdl_video_driver": sdl_driver,
        "display": display_info,
    }


# ---------------------------------------------------------------------------
# ОС и дистрибутив Linux
# ---------------------------------------------------------------------------
def _parse_os_release(raw: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for ln in raw.splitlines():
        line = ln.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip()
        if len(v) >= 2 and v[0] == v[-1] and v[0] in ('"', "'"):
            v = v[1:-1]
        out[k] = v
    return out


def detect_os_info() -> dict[str, Any]:
    """Возвращает ОС, ядро, архитектуру, разрядность и название дистрибутива (если Linux)."""
    plat = sys.platform
    sys_name = platform.system() or "Неизвестно"
    pretty_sys = "macOS" if plat == "darwin" else ("Windows" if plat.startswith("win") else ("Linux" if sys_name == "Linux" else sys_name))
    release = ""
    try:
        release = platform.release()
    except Exception:
        pass

    distro = ""
    distro_id = ""
    distro_version = ""
    if sys.platform.startswith("linux"):
        fields = _parse_os_release(_read_text("/etc/os-release", 32768))
        if not fields:
            try:
                fields = dict(platform.freedesktop_os_release())  # type: ignore[attr-defined]
            except Exception:
                fields = {}
        distro = _clean_ws(fields.get("PRETTY_NAME") or "")
        if not distro:
            name = _clean_ws(fields.get("NAME") or "")
            ver = _clean_ws(fields.get("VERSION") or fields.get("VERSION_ID") or "")
            distro = f"{name} {ver}".strip()
        distro_id = str(fields.get("ID") or "")
        distro_version = str(fields.get("VERSION_ID") or "")
        if not distro:
            distro = f"Linux ({release})" if release else "Linux"

    try:
        hostname = platform.node() or ""
    except Exception:
        hostname = ""

    bits = struct.calcsize("P") * 8
    arch = platform.machine() or "unknown"
    session_type = os.environ.get("XDG_SESSION_TYPE", "") if sys.platform.startswith("linux") else ""
    desktop = (os.environ.get("XDG_CURRENT_DESKTOP") or os.environ.get("DESKTOP_SESSION") or "") if sys.platform != "win32" else ""

    extra_os = ""
    if sys.platform == "win32":
        try:
            wver = platform.win32_ver()
            extra_os = _clean_ws(" ".join(str(x) for x in wver if x and x != "0"))
        except Exception:
            extra_os = ""
    elif sys.platform == "darwin":
        try:
            mac_ver = platform.mac_ver()[0]
            extra_os = f"macOS {mac_ver}".strip()
        except Exception:
            extra_os = ""

    kernel = f"{sys_name} {release}".strip()
    return {
        "system": pretty_sys,
        "os_label": f"{pretty_sys} {release}".strip(),
        "extra_version": extra_os,
        "kernel": kernel,
        "release": release,
        "arch": arch,
        "bits": bits,
        "distro": distro,
        "distro_id": distro_id,
        "distro_version": distro_version,
        "hostname": hostname,
        "session_type": session_type,
        "desktop": desktop,
        "platform": sys.platform,
    }


# ---------------------------------------------------------------------------
# Полный сбор информации для запуска и команды `sysinfo` в консоли
# ---------------------------------------------------------------------------
def collect_system_info(app=None) -> dict[str, Any]:
    """Собирает словарь со всей системной и отладочной информацией. Никогда не бросает исключений."""
    started = time.perf_counter()
    cpu = detect_cpu()
    ram = detect_ram()
    gpu = detect_gpus(app)
    os_info = detect_os_info()

    py_ver = platform.python_version()
    pg_ver = ""
    engine_name = "pygame"
    sdl_ver = ""
    audio_info = ""
    try:
        import pygame

        # pygame-ce ставится тем же модулем `pygame`, но честно помечает себя IS_CE:
        if getattr(pygame, "IS_CE", False):
            engine_name = "pygame-ce"
        pg_ver = str(pygame.version.ver)
        try:
            sv = pygame.get_sdl_version()
            sdl_ver = ".".join(str(int(x)) for x in sv[:3])
        except Exception:
            sdl_ver = ""
        if pygame.mixer.get_init():
            freq, size, ch = pygame.mixer.get_init()
            audio_info = f"{freq} Гц, {size}-бит, {'стерео' if ch == 2 else (str(ch) + ' кан.')}"  # mixer bits отрицательный = signed
        else:
            audio_info = "не инициализирован (headless или недоступен звук)"
    except Exception:
        audio_info = f"{engine_name} mixer недоступен"

    np_ver = ""
    try:
        import numpy as np

        np_ver = str(np.__version__)
    except Exception:
        pass

    session_info: dict[str, Any] = {}
    try:
        if app is not None:
            prof = getattr(app, "profile", None)
            if prof is not None and isinstance(getattr(prof, "data", None), dict):
                pd = prof.data
                achs = pd.get("achievements") or {}
                unlocked = sum(1 for v in achs.values() if isinstance(v, dict) and v.get("unlocked"))
                session_info = {
                    "data_dir": str(getattr(app, "data_dir", "")),
                    "settings_path": str(getattr(getattr(app, "settings", None), "path", "")),
                    "battles_started": (pd.get("stats") or {}).get("battles_started", 0),
                    "deaths": (pd.get("stats") or {}).get("deaths", 0),
                    "wins_anya": (pd.get("stats") or {}).get("wins_anya", 0),
                    "wins_famsul": (pd.get("stats") or {}).get("wins_famsul", 0),
                    "discovered_attacks": len(pd.get("discovered_attacks") or []),
                    "achievements_unlocked": unlocked,
                    "endings_unlocked": len(pd.get("endings") or {}),
                }
            st = getattr(app, "settings", None)
            if st is not None:
                session_info["difficulty"] = st.get("difficulty", "normal")
                session_info["ui_theme"] = st.get("ui_theme", "bar")
                session_info["font_id"] = st.get("font_id", "pixeloid")
                session_info["fps_limit"] = st.get("fps_limit", 0)
                session_info["dynamic_window_title"] = st.get("dynamic_window_title", True)
            if getattr(app, "fps_real", None) is not None:
                session_info["fps_current"] = round(float(app.fps_real), 1)
    except Exception:
        pass

    probe_ms = round((time.perf_counter() - started) * 1000, 1)
    return {
        "game_version": __version__,
        "cpu": cpu,
        "gpu": gpu,
        "ram": ram,
        "os": os_info,
        "python": py_ver,
        "python_exe": sys.executable,
        "engine": engine_name,
        "pygame": pg_ver,
        "sdl": sdl_ver,
        "numpy": np_ver,
        "audio": audio_info,
        "cwd": os.getcwd(),
        "argv": list(sys.argv),
        "pid": os.getpid(),
        "session": session_info,
        "probe_ms": probe_ms,
    }


def gpu_summary_text(gpu_info: dict[str, Any], os_system: str = "") -> str:
    """Формирует короткую строку про видеокарту(и) с упоминанием SDL-драйвера."""
    gpus = gpu_info.get("gpus") or []
    sdl_drv = gpu_info.get("sdl_video_driver") or ""
    if gpus:
        return "; ".join(gpus)
    if sdl_drv == "dummy" or os_system == "dummy":
        return f"не определена в системе (headless SDL-драйвер: {sdl_drv or 'dummy'})"
    kdrv = gpu_info.get("kernel_drivers") or []
    if kdrv:
        return f"драйвер ядра: {', '.join(kdrv)}" + (f"; SDL видеодрайвер: {sdl_drv}" if sdl_drv else "")
    return f"не определена напрямую (SDL видеодрайвер: {sdl_drv or 'недоступен'})"


def log_startup_report(log, app=None, info: dict[str, Any] | None = None) -> dict[str, Any]:
    """Печатает красивый цветной стартовый отчёт о системе, игре и профиле в логгер `log`."""
    from game.core.logger import Colors

    data = info or collect_system_info(app)
    cpu = data["cpu"]
    ram = data["ram"]
    osi = data["os"]
    gpu = data["gpu"]

    log.rule(f"Сергей Боссфайт v{__version__} • Старт игры", color=Colors.BRIGHT_MAGENTA, width=82)
    log.ok(f"Сергей Боссфайт v{__version__} запускается! Добро пожаловать в босс-раш, димас ботяра.", tag="BOOT")

    # ОС и дистрибутив:
    os_line = osi["os_label"]
    if osi.get("extra_version"):
        os_line += f" ({osi['extra_version']})"
    log.kv("ОС", os_line, tag="OS")
    if osi.get("system") == "Linux" or sys.platform.startswith("linux"):
        dist_txt = osi.get("distro") or "Linux (дистрибутив не определён)"
        extra_id = []
        if osi.get("distro_id"):
            extra_id.append(f"ID={osi['distro_id']}")
        if osi.get("distro_version"):
            extra_id.append(f"версия={osi['distro_version']}")
        if extra_id:
            dist_txt += " [" + ", ".join(extra_id) + "]"
        log.kv("Дистрибутив Linux", dist_txt, tag="DISTRO", value_color=Colors.BRIGHT_GREEN)
        kernel_extra = f"ядро {osi['release']}" if osi.get("release") else ""
        sess_bits = []
        if osi.get("desktop"):
            sess_bits.append(f"окружение {osi['desktop']}")
        if osi.get("session_type"):
            sess_bits.append(f"сессия {osi['session_type']}")
        kb_extra = " • ".join([s for s in [kernel_extra] + sess_bits if s])
        if kb_extra:
            log.kv("Ядро / сессия", kb_extra, tag="KERNEL")
    elif osi.get("system") == "Windows" and osi.get("extra_version"):
        log.kv("Сборка Windows", osi.get("extra_version"), tag="OS")

    log.kv(
        "Архитектура / машина",
        f"{osi['arch']} ({osi['bits']}-бит)" + (f", хост {osi['hostname']}" if osi.get("hostname") else ""),
        tag="ARCH",
    )

    # Процессор:
    log.kv("Процессор (CPU)", cpu["model"], tag="CPU", value_color=Colors.BRIGHT_CYAN)
    pc = cpu.get("physical_cores")
    lc = cpu.get("logical_cores") or 0
    cores_str = f"{pc} физ. ядер / {lc} потоков" if pc else f"{lc} потоков (число физ. ядер не сообщается ОС)"
    if cpu.get("affinity_cores") is not None and cpu["affinity_cores"] != lc:
        cores_str += f", доступно для процесса: {cpu['affinity_cores']}"
    if cpu.get("max_mhz"):
        cores_str += f" • макс. частота ~{cpu['max_mhz']:.0f} МГц"
    if cpu.get("loadavg"):
        cores_str += f" • load avg: {', '.join(str(x) for x in cpu['loadavg'])}"
    log.kv("Ядра и частота", cores_str, tag="CPU")

    # Видеокарта:
    gpus_list = gpu.get("gpus") or []
    if gpus_list:
        for i, gname in enumerate(gpus_list):
            log.kv("Видеокарта (GPU)" if i == 0 else "Доп. видеокарта", gname, tag="GPU", value_color=Colors.BRIGHT_GREEN)
    else:
        log.kv("Видеокарта (GPU)", gpu_summary_text(gpu, "dummy"), tag="GPU", value_color=Colors.BRIGHT_GREEN)
    disp = gpu.get("display") or {}
    wsize = disp.get("window_size") or [1280, 720]
    csize = disp.get("canvas_size") or [1280, 720]
    mode_lbl = disp.get("display_mode", "")
    extra_disp = f"{mode_lbl}, " if mode_lbl else ""
    drv_disp = gpu.get("sdl_video_driver") or "неизвестно"
    bpp = disp.get("bits_per_pixel") or 32
    desk = (disp.get("desktop_sizes") or [None])[0]
    desk_txt = f", рабочий стол {desk[0]}x{desk[1]}" if desk else ""
    log.kv(
        "Видеовывод SDL / окно",
        f"SDL драйвер: {drv_disp}; окно {wsize[0]}x{wsize[1]} ({extra_disp}холст {csize[0]}x{csize[1]}), {bpp} бит{desk_txt}",
        tag="VIDEO",
    )

    # ОЗУ:
    ram_main = f"{format_bytes(ram['total_bytes'])} всего; доступно сейчас {format_short_mem(ram['available_bytes'])}; занято ~{format_short_mem(ram['used_bytes'])}"
    log.kv("Оперативная память (ОЗУ)", ram_main, tag="RAM", value_color=Colors.BRIGHT_GREEN)
    ram_sub = []
    if ram.get("process_rss_bytes"):
        ram_sub.append(f"сейчас использует сама игра (RSS): {format_short_mem(ram['process_rss_bytes'])}")
    if ram.get("swap_total_bytes"):
        ram_sub.append(f"файл подкачки/swap: {format_short_mem(ram['swap_total_bytes'])}")
    if ram_sub:
        log.kv("Память процесса", " • ".join(ram_sub), tag="MEM")

    # Стек игры и звук:
    np_part = f", numpy {data['numpy']}" if data.get("numpy") else ""
    sdl_part = f" (SDL {data['sdl']})" if data.get("sdl") else ""
    log.kv("Платформа игры", f"Python {data['python']}, {data.get('engine') or 'pygame'} {data['pygame']}{sdl_part}{np_part}", tag="ENGINE")
    log.kv("Звук (mixer SDL)", data.get("audio") or "неизвестно", tag="AUDIO")

    if app is not None:
        sess = data.get("session") or {}
        diff_lbl = sess.get("difficulty", "?")
        try:
            from game.core.config import DIFFICULTY_LABELS

            diff_lbl = DIFFICULTY_LABELS.get(sess.get("difficulty"), str(diff_lbl))
        except Exception:
            pass
        theme_lbl = sess.get("ui_theme", "bar")
        log.kv(
            "Настройки запуска",
            f"сложность {diff_lbl}, тема {theme_lbl}, шрифт {sess.get('font_id', '?')}, лимит FPS {sess.get('fps_limit', 0)}, "
            f"динамич. заголовок окна {'вкл' if sess.get('dynamic_window_title', True) else 'выкл'}",
            tag="CONF",
        )
        if sess:
            try:
                from game.data.codex_data import CODEX_LIST
                from game.data.achievements import ACHIEVEMENT_DEFS

                codex_total = len(CODEX_LIST)
                ach_total = len(ACHIEVEMENT_DEFS)
            except Exception:
                codex_total, ach_total = 42, 50
            prof_line = (
                f"боёв начато: {sess.get('battles_started', 0)}, побед Аня/Фам Суль: {sess.get('wins_anya', 0)}/{sess.get('wins_famsul', 0)}, "
                f"смертей: {sess.get('deaths', 0)}; Кодекс: {sess.get('discovered_attacks', 0)}/{codex_total}, "
                f"ачивки: {sess.get('achievements_unlocked', 0)}/{ach_total}, концовки: {sess.get('endings_unlocked', 0)}/6"
            )
            log.kv("Прогресс профиля", prof_line, tag="SAVE")
        if sess.get("data_dir"):
            log.kv("Папка данных / сейвов", sess.get("data_dir"), tag="PATH")
            log.kv("Файл настроек", sess.get("settings_path", ""), tag="PATH")

    log.info(f"Каталог запуска: {data.get('cwd')}; PID {data.get('pid')}; опрос железа занял {data.get('probe_ms')} мс", tag="DEBUG", color=Colors.GRAY)
    log.info(
        "Подсказка: ` / Ё — внутриигровая консоль (Tab автодополнение, Ctrl+R поиск по истории, help <команда> справка); F12 — скриншот.",
        tag="HOTKEY",
        color=Colors.CYAN,
    )
    log.rule("", color=Colors.BRIGHT_MAGENTA, width=82)
    return data
