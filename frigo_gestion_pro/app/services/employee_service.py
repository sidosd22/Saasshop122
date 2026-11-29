"""
Employee Directory and Payroll Management Service
"""
from datetime import date
from decimal import Decimal

from sqlalchemy import select
from typing import Any, Dict, List, Optional
from frigo_gestion_pro.app.database.connection import DatabaseManager
from frigo_gestion_pro.app.models.audit import AuditLog
from frigo_gestion_pro.app.models.employee import Employee
from frigo_gestion_pro.app.models.expense import Expense
from frigo_gestion_pro.app.models.hr import SalaryPayment
from frigo_gestion_pro.app.repositories.audit_repository import AuditRepository
from frigo_gestion_pro.app.repositories.settings_repository import SettingsRepository
from frigo_gestion_pro.app.repositories.employee_repository import EmployeeRepository
from frigo_gestion_pro.app.repositories.expense_repository import ExpenseRepository
from frigo_gestion_pro.app.security.permissions import Permissions, require_permission
from frigo_gestion_pro.app.security.validator import (
    ValidationError,
    validate_phone,
    validate_positive_number,
    validate_required_string,
)
from frigo_gestion_pro.app.utils.logger import logger


class EmployeeService:
    """Handles workforce administration, salaries, wage advances, and staff records."""

    def __init__(self, db_manager: Optional[DatabaseManager] = None):
        self.db = db_manager or DatabaseManager()
        self.employee_repo = EmployeeRepository()
        self.expense_repo = ExpenseRepository()
        self.audit_repo = AuditRepository()
        self.settings_repo = SettingsRepository()

    def get_all_employees(self) -> List[Employee]:
        with self.db.session_scope() as session:
            employees = self.employee_repo.get_all_ordered(session)
            for e in employees:
                session.expunge(e)
            return employees

    def get_active_employees(self) -> List[Employee]:
        with self.db.session_scope() as session:
            employees = self.employee_repo.get_active(session)
            for e in employees:
                session.expunge(e)
            return employees

    def get_employee_by_id(self, employee_id: int) -> Optional[Employee]:
        with self.db.session_scope() as session:
            e = self.employee_repo.get_by_id(session, employee_id)
            if e:
                session.expunge(e)
            return e

    @require_permission(Permissions.EMPLOYEES_MANAGE)
    def create_employee(
        self,
        first_name: str,
        last_name: str,
        position: str,
        phone: Optional[str] = None,
        base_salary: float = 0.0,
        payment_frequency: str = "MENSUEL",
        hire_date: Optional[date] = None,
        notes: Optional[str] = None,
        operator_username: str = "SYSTEM",
    ) -> Employee:
        """Registers a new warehouse employee or technician."""
        fn = validate_required_string(first_name, "first_name", min_len=2)
        ln = validate_required_string(last_name, "last_name", min_len=2)
        pos = validate_required_string(position, "position", min_len=2)
        sal = Decimal(str(validate_positive_number(base_salary, "base_salary", allow_zero=True)))
        h_date = hire_date or date.today()

        with self.db.session_scope() as session:
            employee = Employee(
                first_name=fn,
                last_name=ln,
                position=pos,
                phone=validate_phone(phone),
                base_salary=sal,
                payment_frequency=payment_frequency.upper(),
                hire_date=h_date,
                notes=notes.strip() if notes else None,
                is_active=True,
                worker_debt=Decimal("0.0"),
            )
            self.employee_repo.add(session, employee)

            audit = AuditLog(
                username=operator_username,
                action="CREATE_EMPLOYEE",
                entity="EMPLOYEE",
                entity_id=str(employee.id),
                details=f"Employee '{fn} {ln}' ({pos}) added.",
            )
            self.audit_repo.add(session, audit)
            session.expunge(employee)
            logger.info(f"Employee '{fn} {ln}' created.")
            return employee

    @require_permission(Permissions.EMPLOYEES_MANAGE)
    def update_employee(
        self,
        employee_id: int,
        first_name: str,
        last_name: str,
        position: str,
        phone: Optional[str] = None,
        base_salary: float = 0.0,
        payment_frequency: str = "MENSUEL",
        is_active: bool = True,
        notes: Optional[str] = None,
        operator_username: str = "SYSTEM",
    ) -> Employee:
        fn = validate_required_string(first_name, "first_name", min_len=2)
        ln = validate_required_string(last_name, "last_name", min_len=2)
        pos = validate_required_string(position, "position", min_len=2)
        sal = Decimal(str(validate_positive_number(base_salary, "base_salary", allow_zero=True)))

        with self.db.session_scope() as session:
            employee = self.employee_repo.get_by_id(session, employee_id)
            if not employee:
                raise ValidationError("employee", "Employee not found.")

            employee.first_name = fn
            employee.last_name = ln
            employee.position = pos
            employee.phone = validate_phone(phone)
            employee.base_salary = sal
            employee.payment_frequency = payment_frequency.upper()
            employee.is_active = is_active
            employee.notes = notes.strip() if notes else None

            audit = AuditLog(
                username=operator_username,
                action="UPDATE_EMPLOYEE",
                entity="EMPLOYEE",
                entity_id=str(employee.id),
                details=f"Employee '{fn} {ln}' updated.",
            )
            self.audit_repo.add(session, audit)
            session.expunge(employee)
            return employee

    @require_permission(Permissions.EMPLOYEES_MANAGE)
    def record_salary_or_advance(
        self,
        employee_id: int,
        amount: float,
        is_advance: bool = False,
        payment_date: Optional[date] = None,
        payment_method: str = "ESPECES",
        notes: Optional[str] = None,
        operator_username: str = "SYSTEM",
    ) -> Dict[str, Any]:
        """
        Records wage disbursement or salary advance, updating worker balance and logging expense.
        """
        amt = Decimal(str(validate_positive_number(amount, "amount")))
        p_date = payment_date or date.today()

        with self.db.session_scope() as session:
            employee = self.employee_repo.get_by_id(session, employee_id)
            if not employee:
                raise ValidationError("employee", "Employee not found.")

            if is_advance:
                # Keep monetary debt as Decimal all the way into the Numeric column.
                current_debt = Decimal(str(employee.worker_debt or Decimal("0.00")))
                employee.worker_debt = (current_debt + amt).quantize(Decimal("0.01"))
                category = "SALAIRES"
                desc = f"Avance sur salaire - {employee.first_name} {employee.last_name} ({notes or ''})".strip()
            else:
                # Outstanding advances are recovered from the salary before cash
                # leaves the till. The advance was already booked as a cost when
                # it was given, so only the net amount is booked here; the total
                # salary cost therefore equals the amount due, never more.
                current_debt = Decimal(str(employee.worker_debt or Decimal("0.00")))
                recovered = min(current_debt, amt).quantize(Decimal("0.01"))
                employee.worker_debt = (current_debt - recovered).quantize(Decimal("0.01"))
                net_cash = (amt - recovered).quantize(Decimal("0.01"))
                category = "SALAIRES"
                desc = f"Paiement salaire - {employee.first_name} {employee.last_name} ({notes or ''})".strip()
                if recovered > 0:
                    desc += f" [avance recouvrée: {recovered}]"
                amt = net_cash
            recovered_amount = recovered if not is_advance else Decimal("0.00")

            from frigo_gestion_pro.app.business.sequence import SequenceGenerator
            exp_num = None
            if amt > 0:
                exp_num = SequenceGenerator.generate_expense_number(session)

            if exp_num is not None:
                expense = Expense(
                    expense_number=exp_num,
                    category=category,
                    amount=amt,
                    expense_date=p_date,
                    description=desc,
                    recipient=f"{employee.first_name} {employee.last_name}",
                    payment_method=payment_method.upper(),
                    created_by_user_id=None,
                )
                session.add(expense)

            # Keep a dedicated payroll record for employee-level reporting.
            # The corresponding SALAIRES expense remains the single accounting cost;
            # report aggregation must exclude that category when adding this record.
            if exp_num is not None:
                salary_payment = SalaryPayment(
                    payment_number=exp_num,
                    employee_id=employee.id,
                    amount=amt,
                    payment_date=p_date,
                    payment_method=payment_method.upper(),
                    is_advance=is_advance,
                    period_label=p_date.strftime("%m/%Y"),
                    notes=notes.strip() if notes else None,
                    created_by=None,
                )
                session.add(salary_payment)

            currency_code = self.settings_repo.get_value(session, "currency_code", "DZD") or "DZD"
            audit = AuditLog(
                username=operator_username,
                action="SALARY_PAYMENT",
                entity="EMPLOYEE",
                entity_id=str(employee.id),
                details=f"{'Advance' if is_advance else 'Salary'} {amt} {currency_code} paid to {employee.first_name} {employee.last_name}",
            )
            self.audit_repo.add(session, audit)

            result = {
                "employee_id": employee.id,
                "worker_name": f"{employee.first_name} {employee.last_name}",
                "worker_role": employee.position,
                "amount": float(amt),
                "is_advance": is_advance,
                "remaining_debt": float(employee.worker_debt),
                "payment_date": str(p_date),
                "payment_frequency": employee.payment_frequency,
                "base_salary": float(employee.base_salary),
                "expense_number": exp_num,
                "advance_recovered": float(recovered_amount),
            }
            return result

    @require_permission(Permissions.EMPLOYEES_MANAGE)
    def delete_employee(self, employee_id: int, operator_username: str = "SYSTEM") -> bool:
        with self.db.session_scope() as session:
            employee = self.employee_repo.get_by_id(session, employee_id)
            if not employee:
                return False

            # Deleting an employee cascades to the payroll history, which would
            # silently change past salary totals and profit. Deactivate instead.
            has_payroll = session.execute(
                select(SalaryPayment.id).where(SalaryPayment.employee_id == employee.id).limit(1)
            ).first() is not None
            if has_payroll:
                raise ValidationError(
                    "employee",
                    "This employee has payroll history and cannot be deleted. Deactivate the employee instead.",
                )
            self.employee_repo.delete(session, employee)
            audit = AuditLog(
                username=operator_username,
                action="DELETE_EMPLOYEE",
                entity="EMPLOYEE",
                entity_id=str(employee_id),
                details=f"Employee ID {employee_id} deleted.",
            )
            self.audit_repo.add(session, audit)
            return True
