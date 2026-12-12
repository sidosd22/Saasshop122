"""
License Manager: Handles activation, persistence and runtime status
"""
from pathlib import Path
from typing import Optional
from frigo_gestion_pro.app.config.settings import get_app_config
from frigo_gestion_pro.app.licensing.validator import (
    LicenseInfo,
    LicenseValidationError,
    parse_and_validate_license,
)
from frigo_gestion_pro.app.security.hardware import get_machine_id
from frigo_gestion_pro.app.utils.logger import logger


class LicenseManager:
    """Manages license activation, verification, and on-disk caching."""

    def __init__(self, license_path: Optional[Path] = None, public_key_b64: Optional[str] = None):
        self._license_path = license_path or get_app_config().license_file_path
        self._public_key_b64 = public_key_b64

    @property
    def license_path(self) -> Path:
        return self._license_path

    def get_machine_id(self) -> str:
        return get_machine_id()

    def get_current_license(self) -> Optional[LicenseInfo]:
        """Loads and validates the current active license from disk."""
        if not self.license_path.exists():
            return None

        try:
            with open(self.license_path, "r", encoding="utf-8") as f:
                content = f.read().strip()
            return parse_and_validate_license(content, public_key_b64=self._public_key_b64)
        except LicenseValidationError as err:
            logger.warning(f"Installed license is invalid or expired: {err}")
            return LicenseInfo(
                license_id="UNKNOWN",
                customer_name="UNKNOWN",
                company_name="UNKNOWN",
                edition="UNKNOWN",
                issued_at=None,  # type: ignore
                expires_at=None,  # type: ignore
                machine_id=get_machine_id(),
                features=[],
                is_valid=False,
                status="INVALID",
                error_message=str(err),
            )
        except Exception as err:
            logger.error(f"Error reading license file: {err}")
            return None

    def is_license_valid(self) -> bool:
        """Returns True if a valid and active license is currently installed."""
        lic = self.get_current_license()
        return lic is not None and lic.is_valid

    def verify_license_or_raise(self) -> LicenseInfo:
        """
        Ensures a valid license is present, raising LicenseValidationError if missing,
        expired, or tampered.
        """
        lic = self.get_current_license()
        if lic is None:
            raise LicenseValidationError("Aucun fichier de licence installé sur ce système.")
        if not lic.is_valid:
            err = lic.error_message or "Licence invalide ou expirée."
            raise LicenseValidationError(f"Licence invalide: {err}")
        return lic

    def has_feature(self, feature_name: str) -> bool:
        """
        Checks if the currently active license grants access to a specific feature/module.
        Returns False if the license is absent, invalid, or does not include the feature.
        """
        feat_norm = feature_name.strip().upper()
        if feat_norm.startswith("MENU_"):
            feat_norm = feat_norm[5:]

        # License management and viewing is always accessible
        if feat_norm in ("LICENSE", "LICENSING"):
            return True

        lic = self.get_current_license()
        if not lic or not lic.is_valid:
            return False

        features_upper = [f.strip().upper() for f in lic.features]

        # Licensing is explicit and fail-closed. A feature cannot be elevated
        # by wildcard tokens or by merely naming an edition. The issuer must
        # explicitly grant the requested feature in the signed payload.
        wildcard_tokens = {"*", "ALL", "ALL_FEATURES", "ENTERPRISE", "PRO", "FULL"}
        if any(token in wildcard_tokens for token in features_upper):
            logger.error("Rejected license containing wildcard/edition feature token; explicit features are required.")
            return False

        return feat_norm in features_upper

    def activate_license(self, license_key_text: str) -> LicenseInfo:
        """
        Validates and activates a new license string, writing it to disk.
        """
        info = parse_and_validate_license(license_key_text, public_key_b64=self._public_key_b64)
        
        # Save to disk
        self.license_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.license_path, "w", encoding="utf-8") as f:
            f.write(license_key_text.strip())

        logger.info(f"License '{info.license_id}' activated successfully for '{info.company_name}'.")
        return info
