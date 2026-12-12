"""
Database Connection and Session Lifecycle Management
"""
from contextlib import contextmanager
from typing import Generator, Optional
from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker, scoped_session

from frigo_gestion_pro.app.config.settings import get_app_config
from frigo_gestion_pro.app.database.base import Base
from frigo_gestion_pro.app.utils.logger import logger


@event.listens_for(Engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    """
    Enforces SQLite foreign keys, WAL mode, and busy timeout for high reliability.
    """
    try:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON;")
        cursor.execute("PRAGMA journal_mode=WAL;")
        cursor.execute("PRAGMA synchronous=FULL;")
        cursor.execute("PRAGMA busy_timeout=5000;")
        cursor.close()
    except Exception:
        pass


class DatabaseManager:
    """Singleton database manager managing SQLAlchemy Engine and Session factories."""

    def __init__(self, db_url: Optional[str] = None, database_url: Optional[str] = None):
        self._db_url = db_url or database_url or get_app_config().database_url
        self._engine = create_engine(
            self._db_url,
            echo=False,
            future=True,
            connect_args={"check_same_thread": False},
        )
        self._session_factory = sessionmaker(
            bind=self._engine,
            autoflush=False,
            autocommit=False,
            expire_on_commit=False,
        )
        self._scoped_session = scoped_session(self._session_factory)

    @property
    def engine(self) -> Engine:
        return self._engine

    def get_session(self) -> Session:
        """Returns a new session."""
        return self._session_factory()

    @contextmanager
    def session_scope(self) -> Generator[Session, None, None]:
        """Provide a transactional scope around a series of operations."""
        session = self.get_session()
        try:
            yield session
            session.commit()
        except Exception as err:
            session.rollback()
            logger.error(f"Transaction rollback due to error: {err}", exc_info=True)
            raise
        finally:
            session.close()

    def create_all_tables(self) -> None:
        """Creates all registered SQLAlchemy tables in the database."""
        logger.info("Initializing database schema...")
        import frigo_gestion_pro.app.models  # Registers all models in Base.metadata
        Base.metadata.create_all(bind=self._engine)
        self._upgrade_legacy_schema()
        logger.info("Database schema initialized successfully.")

    def _upgrade_legacy_schema(self) -> None:
        """Adds columns introduced by payroll support to existing SQLite databases."""
        if self._engine.dialect.name != "sqlite":
            return
        inspector = inspect(self._engine)
        tables = set(inspector.get_table_names())
        if "licenses" in tables:
            license_columns = {column["name"] for column in inspector.get_columns("licenses")}
            if "max_chambers" not in license_columns:
                with self._engine.begin() as connection:
                    connection.execute(text("ALTER TABLE licenses ADD COLUMN max_chambers INTEGER NOT NULL DEFAULT 20"))
                logger.info("Legacy license schema upgraded with max_chambers.")

        if "users" in tables:
            user_columns = {column["name"] for column in inspector.get_columns("users")}
            user_additions = []
            if "failed_login_attempts" not in user_columns:
                user_additions.append(
                    "ALTER TABLE users ADD COLUMN failed_login_attempts INTEGER NOT NULL DEFAULT 0"
                )
            if "locked_until" not in user_columns:
                user_additions.append(
                    "ALTER TABLE users ADD COLUMN locked_until DATETIME"
                )
            if "last_login_at" not in user_columns:
                user_additions.append(
                    "ALTER TABLE users ADD COLUMN last_login_at DATETIME"
                )
            if user_additions:
                with self._engine.begin() as connection:
                    for statement in user_additions:
                        connection.execute(text(statement))
                logger.info("Legacy user schema upgraded with login lockout tracking.")

        if "invoices" in tables:
            invoice_columns = {column["name"] for column in inspector.get_columns("invoices")}
            if "source_shipment_id" not in invoice_columns:
                with self._engine.begin() as connection:
                    connection.execute(text(
                        "ALTER TABLE invoices ADD COLUMN source_shipment_id INTEGER REFERENCES shipments(id) ON DELETE SET NULL"
                    ))
            # Match the model's unique nullable key; multiple manual invoices
            # remain valid because SQLite permits multiple NULL index values.
            with self._engine.begin() as connection:
                connection.exec_driver_sql(
                    "CREATE UNIQUE INDEX IF NOT EXISTS ix_invoices_source_shipment_id "
                    "ON invoices(source_shipment_id)"
                )

        # Pallet accounting was added after the initial schema. SQLite cannot
        # ALTER a column type safely, but adding explicit counters is backward
        # compatible and prevents heuristic pallet billing.
        if "storage_batches" in tables:
            storage_columns = {column["name"] for column in inspector.get_columns("storage_batches")}
            additions = []
            if "initial_pallet_count" not in storage_columns:
                additions.append("ALTER TABLE storage_batches ADD COLUMN initial_pallet_count INTEGER NOT NULL DEFAULT 0")
            if "remaining_pallet_count" not in storage_columns:
                additions.append("ALTER TABLE storage_batches ADD COLUMN remaining_pallet_count INTEGER NOT NULL DEFAULT 0")
            if additions:
                with self._engine.begin() as connection:
                    for statement in additions:
                        connection.execute(text(statement))
                logger.info("Legacy storage schema upgraded with explicit pallet counters.")

        if "shipments" in tables:
            shipment_columns = {column["name"] for column in inspector.get_columns("shipments")}
            if "total_pallet_count" not in shipment_columns:
                with self._engine.begin() as connection:
                    connection.execute(text("ALTER TABLE shipments ADD COLUMN total_pallet_count INTEGER NOT NULL DEFAULT 0"))
                logger.info("Legacy shipment schema upgraded with pallet totals.")

        if "shipment_items" in tables:
            shipment_item_columns = {column["name"] for column in inspector.get_columns("shipment_items")}
            if "pallet_count" not in shipment_item_columns:
                with self._engine.begin() as connection:
                    connection.execute(text("ALTER TABLE shipment_items ADD COLUMN pallet_count INTEGER NOT NULL DEFAULT 0"))
                logger.info("Legacy shipment item schema upgraded with pallet count.")

        if "employees" not in tables:
            return
        columns = {column["name"] for column in inspector.get_columns("employees")}
        additions = []
        if "payment_frequency" not in columns:
            additions.append(
                "ALTER TABLE employees ADD COLUMN payment_frequency VARCHAR(30) NOT NULL DEFAULT 'MENSUEL'"
            )
        if "worker_debt" not in columns:
            additions.append(
                "ALTER TABLE employees ADD COLUMN worker_debt NUMERIC(15,2) NOT NULL DEFAULT 0.0"
            )
        if additions:
            with self._engine.begin() as connection:
                for statement in additions:
                    connection.execute(text(statement))
            logger.info("Legacy employee schema upgraded for payroll support.")

    def checkpoint(self) -> None:
        """Flushes the SQLite WAL before a file-level backup."""
        if self._engine.dialect.name == "sqlite":
            with self._engine.begin() as connection:
                connection.exec_driver_sql("PRAGMA wal_checkpoint(TRUNCATE)")

    def initialize(self) -> None:
        """Re-initializes the schema after a restore operation."""
        self.create_all_tables()

    def drop_all_tables(self) -> None:
        """Drops all tables (used primarily in test environments)."""
        logger.warning("Dropping all database tables...")
        import frigo_gestion_pro.app.models
        Base.metadata.drop_all(bind=self._engine)

    def close(self) -> None:
        """Closes all pooled connections."""
        self._scoped_session.remove()
        self._engine.dispose()


_global_db_manager: Optional[DatabaseManager] = None


def get_db_manager(db_url: Optional[str] = None) -> DatabaseManager:
    global _global_db_manager
    if _global_db_manager is None or db_url is not None:
        _global_db_manager = DatabaseManager(db_url)
    return _global_db_manager


def init_db(db_url: Optional[str] = None) -> DatabaseManager:
    """Initializes the database schema."""
    manager = get_db_manager(db_url)
    manager.create_all_tables()
    return manager
