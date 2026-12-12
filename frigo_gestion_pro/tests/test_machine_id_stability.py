"""The machine ID must not change when the PC is renamed or its network card changes."""
import io
import platform
import uuid
from types import SimpleNamespace

from frigo_gestion_pro.app.security import hardware


def _linux_pc_with_machine_id(monkeypatch):
    """Make the probes read a Linux machine-id file, whatever OS runs the tests."""
    monkeypatch.setattr(hardware, "sys", SimpleNamespace(platform="linux"))
    monkeypatch.setattr(hardware.os.path, "exists", lambda path: path == "/etc/machine-id")
    monkeypatch.setattr(
        hardware, "open", lambda *args, **kwargs: io.StringIO("machine-42\n"), raising=False
    )


def test_renaming_the_computer_or_changing_its_network_card_keeps_the_machine_id(monkeypatch):
    _linux_pc_with_machine_id(monkeypatch)

    monkeypatch.setattr(platform, "node", lambda: "OLD-PC")
    monkeypatch.setattr(uuid, "getnode", lambda: 0x001122334455)
    raw_before = hardware.get_raw_machine_identifiers()
    id_before = hardware.get_machine_id()

    monkeypatch.setattr(platform, "node", lambda: "NEW-PC")
    monkeypatch.setattr(uuid, "getnode", lambda: 0x00AABBCCDDEE)
    raw_after = hardware.get_raw_machine_identifiers()
    id_after = hardware.get_machine_id()

    assert raw_before == raw_after
    assert id_before == id_after
    for weak_part in ("NODE:", "MAC:", "OS:"):
        assert weak_part not in raw_after


def test_windows_pc_is_identified_by_its_hardware_only(monkeypatch):
    monkeypatch.setattr(hardware, "sys", SimpleNamespace(platform="win32"))

    def fake_probe(args, **kwargs):
        text = " ".join(args).lower()
        if "csproduct" in text:
            return b"UUID\nABC-123\n"
        if "processorid" in text:
            return b"ProcessorId\nCPU-9\n"
        if "serialnumber" in text:
            return b"SerialNumber\nBIOS-7\n"
        raise OSError("unexpected probe")

    monkeypatch.setattr(hardware, "_run_quiet", fake_probe)
    monkeypatch.setattr(platform, "node", lambda: "ANY-NAME")
    monkeypatch.setattr(uuid, "getnode", lambda: 0x1)

    assert hardware.get_raw_machine_identifiers() == "WIN_UUID:ABC-123|WIN_CPU:CPU-9|WIN_BIOS:BIOS-7"


def test_without_any_hardware_identifier_machines_still_tell_apart(monkeypatch):
    monkeypatch.setattr(hardware, "sys", SimpleNamespace(platform="linux"))
    monkeypatch.setattr(hardware.os.path, "exists", lambda path: False)
    monkeypatch.setattr(uuid, "getnode", lambda: 0x1)

    monkeypatch.setattr(platform, "node", lambda: "PC-A")
    raw_a = hardware.get_raw_machine_identifiers()
    monkeypatch.setattr(platform, "node", lambda: "PC-B")
    raw_b = hardware.get_raw_machine_identifiers()

    assert "NODE:PC-A" in raw_a
    assert raw_a != raw_b
