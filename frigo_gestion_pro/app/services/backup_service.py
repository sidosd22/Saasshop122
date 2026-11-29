"""
Database Backup, Integrity Verification, and Restoration Service
"""
import hashlib
import os
import shutil
import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path
from typing import List, Optional
from frigo_gestion_pro.app.config.settings import APP_PATHS, get_app_config
from frigo_gestion_pro.app.database.base import utcnow_naive
from frigo_gestion_pro.app.database.connection import DatabaseManager
from frigo_gestion_pro.app.models.audit import AuditLog
from frigo_gestion_pro.app.models.backup import BackupRecord
from frigo_gestion_pro.app.repositories.audit_repository import AuditRepository
from frigo_gestion_pro.app.repositories.backup_repository import BackupRepository
from frigo_gestion_pro.app.repositories.settings_repository import SettingsRepository
from frigo_gestion_pro.app.security.permissions import Permissions, require_permission
from frigo_gestion_pro.app.utils.logger import logger


def calculate_file_sha256(file_path: Path) -> str:
    """Calculates SHA-256 checksum of a file on disk."""
    hasher = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


# Tables that every genuine Frigo Manager database contains. A file that is a
# valid SQLite database but lacks these is not a backup of this application and
# must never be swapped in as the live database.
REQUIRED_FRIGO_TABLES = frozenset({"users", "customers", "storage_batches", "shipments", "invoices", "settings"})


def _assert_is_frigo_database(conn: sqlite3.Connection, candidate: Path) -> None:
    rows = conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall()
    tables = {row[0] for row in rows}
    missing = REQUIRED_FRIGO_TABLES - tables
    if missing:
        raise ValueError(
            f"'{candidate.name}' is not a Frigo Manager database (missing tables: {', '.join(sorted(missing))})."
        )


def _wal_sidecars(db_path: Path) -> List[Path]:
    """Return the SQLite -wal and -shm companion files of ``db_path``."""
    return [db_path.parent / (db_path.name + suffix) for suffix in ("-wal", "-shm")]


class BackupService:
    """Handles automated/manual database backups, checksum verification, and rollbacks."""

    def __init__(self, db_manager: Optional[DatabaseManager] = None):
        self.db = db_manager or DatabaseManager()
        self.backup_repo = BackupRepository()
        self.audit_repo = AuditRepository()
        self.settings_repo = SettingsRepository()
        self.backup_dir = APP_PATHS.backups_dir
        self.backup_dir.mkdir(parents=True, exist_ok=True)

    def get_backup_history(self) -> List[BackupRecord]:
        with self.db.session_scope() as session:
            records = self.backup_repo.get_recent(session)
            for r in records:
                session.expunge(r)
            return records

    @require_permission(Permissions.BACKUP_CREATE)
    def create_backup(
        self,
        custom_destination: Optional[Path] = None,
        operator_username: str = "SYSTEM",
    ) -> BackupRecord:
        """
        Executes a safe SQLite backup, calculates SHA-256 hash, and stores record.
        """
        db_path = get_app_config().database_path
        if not db_path.exists():
            raise FileNotFoundError(f"Database file not found at '{db_path}'.")

        timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        filename = f"frigo_backup_{timestamp_str}.db"
        target_dir = custom_destination or self.backup_dir
        target_dir.mkdir(parents=True, exist_ok=True)
        target_file = target_dir / filename

        # Use SQLite's online backup API instead of copying the live database
        # file. This produces a transactionally consistent snapshot even when
        # WAL contains recent writes.
        source = sqlite3.connect(str(db_path))
        destination = sqlite3.connect(str(target_file))
        try:
            source.backup(destination)
        finally:
            destination.close()
            source.close()

        with sqlite3.connect(str(target_file)) as conn:
            integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
            if str(integrity).lower() != "ok":
                target_file.unlink(missing_ok=True)
                raise ValueError(f"Created backup failed integrity check: {integrity}")

        file_size = target_file.stat().st_size
        checksum = calculate_file_sha256(target_file)

        with self.db.session_scope() as session:
            record = BackupRecord(
                filename=filename,
                filepath=str(target_file.absolute()),
                size_bytes=file_size,
                checksum_sha256=checksum,
                created_at=utcnow_naive(),
                created_by_user_id=None,
                backup_type="MANUAL",
                status="SUCCESS",
            )
            self.backup_repo.add(session, record)

            audit = AuditLog(
                username=operator_username,
                action="CREATE_BACKUP",
                entity="BACKUP",
                entity_id=filename,
                details=f"Backup '{filename}' ({file_size / 1024:.1f} KB, SHA256: {checksum[:8]}...)",
            )
            self.audit_repo.add(session, audit)
            session.expunge(record)
            logger.info(f"Database backup created: {target_file}")
            return record

    @require_permission(Permissions.BACKUP_RESTORE)
    def restore_backup(
        self,
        backup_file_path: Path,
        operator_username: str = "SYSTEM",
    ) -> bool:
        """
        Restores database from backup file after verifying integrity.
        """
        if not backup_file_path.exists():
            raise FileNotFoundError(f"Backup file '{backup_file_path}' does not exist.")

        # Verify the candidate is a readable SQLite database before touching the live DB.
        checksum = calculate_file_sha256(backup_file_path)
        try:
            with closing(sqlite3.connect(str(backup_file_path))) as conn:
                integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
                if str(integrity).lower() != "ok":
                    raise ValueError(f"Backup integrity check failed: {integrity}")
                _assert_is_frigo_database(conn, backup_file_path)
        except sqlite3.DatabaseError as exc:
            raise ValueError(f"Backup is not a valid SQLite database: {exc}") from exc

        # Create emergency pre-restore snapshot only after the candidate has passed validation.
        self.create_backup(operator_username="AUTO_PRE_RESTORE")

        db_path = get_app_config().database_path
        temp_restore = db_path.parent / (db_path.name + ".restore_tmp")
        try:
            shutil.copy2(backup_file_path, temp_restore)
            with closing(sqlite3.connect(str(temp_restore))) as conn:
                integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
                if str(integrity).lower() != "ok":
                    raise ValueError(f"Copied backup integrity check failed: {integrity}")
            # Dispose active connections only once the replacement file is known-good.
            self.db.close()
            # Stale WAL/SHM sidecars belong to the database being replaced. If
            # they survived the swap, SQLite would replay old frames into the
            # restored file and corrupt it.
            for sidecar in _wal_sidecars(db_path):
                sidecar.unlink(missing_ok=True)
            os.replace(temp_restore, db_path)
            self.db.initialize()
        except Exception:
            if temp_restore.exists():
                temp_restore.unlink(missing_ok=True)
            raise

        logger.info(f"Database successfully restored from {backup_file_path} (Checksum: {checksum})")
        return True
