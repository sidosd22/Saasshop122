"""
Hardware ID Manager Module
"""
from frigo_gestion_pro.app.security.hardware import get_machine_id, get_raw_machine_identifiers


class HardwareIDManager:
    """Manages unique machine hardware fingerprint identification."""

    @staticmethod
    def get_machine_id() -> str:
        # Returns deterministic 32-char or standard machine identifier
        raw = get_raw_machine_identifiers()
        import hashlib
        return hashlib.sha256(raw.encode("utf-8")).hexdigest().upper()[:32]

    @staticmethod
    def get_formatted_machine_id() -> str:
        return get_machine_id()


get_hardware_id = HardwareIDManager.get_machine_id
