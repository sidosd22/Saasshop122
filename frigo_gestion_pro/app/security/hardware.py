"""
Hardware Machine ID Fingerprinting
Generates stable, unique machine identifier for cryptographic license binding.
"""
import hashlib
import ntpath
import os
import platform
import subprocess
import sys
import uuid


def _run_quiet(*args, **kwargs):
    """Run a host probe without opening a console window.

    The packaged app has no console, so on Windows each WMIC/PowerShell call
    would otherwise flash a black console window to the user.
    """
    if sys.platform == "win32":
        kwargs.setdefault("creationflags", getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000))
    return subprocess.check_output(*args, **kwargs)


def _windows_tool(exe_name: str) -> str:
    """Resolve a Windows system tool to its absolute System32 path.

    The licence binding reads hardware identifiers by spawning WMIC/PowerShell.
    Resolving through the bare executable name lets any writable directory
    earlier on PATH shadow the real tool, so the machine ID (and therefore the
    licence check) could be spoofed. Always use the OS-installed binary.
    """
    system_root = os.environ.get("SystemRoot") or os.environ.get("WINDIR") or r"C:\Windows"
    if exe_name.lower() == "wmic.exe":
        return ntpath.join(system_root, "System32", "wbem", exe_name)
    return ntpath.join(system_root, "System32", "WindowsPowerShell", "v1.0", exe_name)


def _fallback_identifiers() -> list:
    """Weaker identifiers, used only when no hardware identifier can be read.

    Keeping them means a machine that cannot be probed still gets an ID that
    differs from the other machines, instead of one ID shared by all of them.
    """
    components = [f"OS:{platform.system()}-{platform.release()}-{platform.machine()}"]
    try:
        mac_num = uuid.getnode()
        components.append(f"MAC:{mac_num:012x}")
    except Exception:
        components.append("MAC:UNKNOWN")
    components.append(f"NODE:{platform.node()}")
    return components


def get_raw_machine_identifiers() -> str:
    """Collects the hardware identifiers the licence is bound to.

    The computer name, the network card and the Windows version are left out on
    purpose: renaming the PC, adding a VPN or upgrading Windows must not break a
    licence. They are used only when no hardware identifier can be read at all.
    """
    components = []

    # Windows-specific hardware IDs
    if sys.platform == "win32":
        # 3.1 Motherboard UUID (WMIC -> PowerShell fallback)
        uuid_val = None
        try:
            output = _run_quiet(
                [_windows_tool("wmic.exe"), "csproduct", "get", "uuid"],
                stderr=subprocess.DEVNULL,
                timeout=3,
            ).decode().split("\n")
            if len(output) > 1 and output[1].strip():
                uuid_val = output[1].strip()
        except Exception:
            pass

        if not uuid_val:
            try:
                ps_cmd = "(Get-CimInstance Win32_ComputerSystemProduct).UUID"
                output = _run_quiet(
                    [_windows_tool("powershell.exe"), "-NoProfile", "-NonInteractive", "-Command", ps_cmd],
                    stderr=subprocess.DEVNULL,
                    timeout=4,
                ).decode().strip()
                if output and "error" not in output.lower():
                    uuid_val = output.split("\n")[0].strip()
            except Exception:
                pass

        if uuid_val:
            components.append(f"WIN_UUID:{uuid_val}")

        # 3.2 CPU Processor ID (WMIC -> PowerShell fallback)
        cpu_val = None
        try:
            output = _run_quiet(
                [_windows_tool("wmic.exe"), "cpu", "get", "processorid"],
                stderr=subprocess.DEVNULL,
                timeout=3,
            ).decode().split("\n")
            if len(output) > 1 and output[1].strip():
                cpu_val = output[1].strip()
        except Exception:
            pass

        if not cpu_val:
            try:
                ps_cmd = "(Get-CimInstance Win32_Processor).ProcessorId"
                output = _run_quiet(
                    [_windows_tool("powershell.exe"), "-NoProfile", "-NonInteractive", "-Command", ps_cmd],
                    stderr=subprocess.DEVNULL,
                    timeout=4,
                ).decode().strip()
                if output and "error" not in output.lower():
                    cpu_val = output.split("\n")[0].strip()
            except Exception:
                pass

        if cpu_val:
            components.append(f"WIN_CPU:{cpu_val}")

        # 3.3 BIOS Serial (WMIC -> PowerShell fallback)
        bios_val = None
        try:
            output = _run_quiet(
                [_windows_tool("wmic.exe"), "bios", "get", "serialnumber"],
                stderr=subprocess.DEVNULL,
                timeout=3,
            ).decode().split("\n")
            if len(output) > 1 and output[1].strip():
                bios_val = output[1].strip()
        except Exception:
            pass

        if not bios_val:
            try:
                ps_cmd = "(Get-CimInstance Win32_BIOS).SerialNumber"
                output = _run_quiet(
                    [_windows_tool("powershell.exe"), "-NoProfile", "-NonInteractive", "-Command", ps_cmd],
                    stderr=subprocess.DEVNULL,
                    timeout=4,
                ).decode().strip()
                if output and "error" not in output.lower():
                    bios_val = output.split("\n")[0].strip()
            except Exception:
                pass

        if bios_val:
            components.append(f"WIN_BIOS:{bios_val}")

    # Linux specific machine ID
    elif sys.platform.startswith("linux"):
        for path in ["/etc/machine-id", "/var/lib/dbus/machine-id"]:
            if os.path.exists(path):
                try:
                    with open(path, "r") as f:
                        components.append(f"LINUX_MID:{f.read().strip()}")
                        break
                except Exception:
                    pass

    if not components:
        return "|".join(_fallback_identifiers())
    return "|".join(components)


def get_machine_id() -> str:
    """
    Computes a deterministic, formatted machine identifier:
    Example: 'FGP-A8F2-73C1-9B44-E012'
    """
    raw = get_raw_machine_identifiers()
    hashed = hashlib.sha256(raw.encode("utf-8")).hexdigest().upper()
    
    # Format into 4 chunks of 4 hex chars
    part1 = hashed[0:4]
    part2 = hashed[4:8]
    part3 = hashed[8:12]
    part4 = hashed[12:16]

    return f"FGP-{part1}-{part2}-{part3}-{part4}"
