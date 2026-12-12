"""
Document and Sequence Numbering Engine

Every business document (invoice, bon d'entrée/sortie, receipt, expense,
transaction, storage lot) receives a sequential reference that is allocated
inside the caller's database session. Numbers are never guessed:

* a database error is propagated instead of silently replaced by a
  timestamp or random value (tax and accounting documents must be
  sequential and auditable);
* the next number is computed from the numeric suffixes actually stored,
  not from a lexical ``ORDER BY`` (which breaks once a counter overflows
  its zero-padded width);
* a session is mandatory: allocating a number outside a transaction would
  defeat the purpose of the sequence.
"""
from datetime import date
from typing import Any, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session


def _find_session(args: tuple, kwargs: dict) -> Optional[Session]:
    """Return the first SQLAlchemy session among positional or keyword args."""
    session = kwargs.get("session")
    if isinstance(session, Session):
        return session
    for arg in args:
        if isinstance(arg, Session):
            return arg
    return None


def _next_sequence(session: Session, column: Any, prefix: str, width: int) -> str:
    """Allocate the next ``<prefix><NNN>`` number for ``column``.

    The highest numeric suffix currently stored for ``prefix`` is found and
    incremented. Non-numeric suffixes are ignored rather than trusted.
    """
    if session is None:
        raise ValueError("A database session is required to allocate a sequential number.")

    stmt = select(column).where(column.startswith(prefix, autoescape=True))
    highest = 0
    for number in session.execute(stmt).scalars():
        suffix = str(number)[len(prefix):]
        if suffix.isdigit():
            highest = max(highest, int(suffix))
    return f"{prefix}{highest + 1:0{width}d}"


class SequenceGenerator:
    """Generates unique, sequential, formatted document numbers."""

    @staticmethod
    def generate_invoice_number(
        session: Optional[Session] = None,
        year: Optional[int] = None,
        prefix_template: Optional[str] = None,
    ) -> str:
        """Generates e.g. 'FACT-DZ-2026-000001' using the configured template."""
        from frigo_gestion_pro.app.models.invoice import Invoice

        current_year = year or date.today().year
        if prefix_template:
            prefix = (
                prefix_template.replace("{YEAR}", str(current_year))
                .replace("{year}", str(current_year))
                .replace("{YYYY}", str(current_year))
            )
            if not prefix.endswith("-") and not prefix.endswith("/"):
                prefix = f"{prefix}-"
        else:
            prefix = f"FGP-{current_year}-"

        return _next_sequence(session, Invoice.invoice_number, prefix, 6)

    @staticmethod
    def generate_batch_number(*args, **kwargs) -> str:
        """Generates a daily lot number: 'LOT-YYYYMMDD-0001'."""
        from frigo_gestion_pro.app.models.storage import StorageBatch

        session = _find_session(args, kwargs)
        prefix = f"LOT-{date.today().strftime('%Y%m%d')}-"
        return _next_sequence(session, StorageBatch.batch_number, prefix, 4)

    @staticmethod
    def generate_shipment_number(session: Optional[Session] = None, shipment_type: str = "ENTRY") -> str:
        """Generates 'BE-YYYY-00001' (Entry) or 'BS-YYYY-00001' (Exit)."""
        from frigo_gestion_pro.app.models.shipment import Shipment

        type_prefix = "BE" if str(shipment_type).upper() in ("ENTRY", "BE") else "BS"
        prefix = f"{type_prefix}-{date.today().year}-"
        return _next_sequence(session, Shipment.shipment_number, prefix, 5)

    @staticmethod
    def generate_bon_entree_number(session: Optional[Session] = None) -> str:
        return SequenceGenerator.generate_shipment_number(session, "ENTRY")

    @staticmethod
    def generate_bon_sortie_number(session: Optional[Session] = None) -> str:
        return SequenceGenerator.generate_shipment_number(session, "EXIT")

    @staticmethod
    def generate_entry_number(session: Optional[Session] = None) -> str:
        return SequenceGenerator.generate_shipment_number(session, "ENTRY")

    @staticmethod
    def generate_exit_number(session: Optional[Session] = None) -> str:
        return SequenceGenerator.generate_shipment_number(session, "EXIT")

    @staticmethod
    def generate_payment_number(session: Optional[Session] = None) -> str:
        """Generates 'REC-YYYY-00001'."""
        from frigo_gestion_pro.app.models.payment import Payment

        prefix = f"REC-{date.today().year}-"
        return _next_sequence(session, Payment.payment_number, prefix, 5)

    @staticmethod
    def generate_receipt_number(session: Optional[Session] = None) -> str:
        return SequenceGenerator.generate_payment_number(session)

    @staticmethod
    def generate_expense_number(session: Optional[Session] = None) -> str:
        """Generates 'DEP-YYYY-00001'."""
        from frigo_gestion_pro.app.models.expense import Expense

        prefix = f"DEP-{date.today().year}-"
        return _next_sequence(session, Expense.expense_number, prefix, 5)

    @staticmethod
    def generate_transaction_number(session: Optional[Session] = None) -> str:
        """Generates 'TRX-YYYY-00001'."""
        from frigo_gestion_pro.app.models.transaction import Transaction

        prefix = f"TRX-{date.today().year}-"
        return _next_sequence(session, Transaction.transaction_number, prefix, 5)
