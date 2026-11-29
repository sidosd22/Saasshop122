"""
Cold Storage Pricing and Billing Calculation Engine
"""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
import math
from typing import Optional, Union
from frigo_gestion_pro.app.models.storage import PricingUnit


@dataclass(frozen=True)
class StorageFeeResult:
    duration_days: int
    quantity: Decimal
    weight_kg: Decimal
    box_count: int
    unit_price: Decimal
    pricing_unit: str
    subtotal: Decimal

    @property
    def total_fee(self) -> Decimal:
        return self.subtotal

    @property
    def billable_periods(self) -> Decimal:
        if self.pricing_unit in [PricingUnit.PER_KG_MONTH.value, PricingUnit.PER_BOX_MONTH.value, PricingUnit.PER_PALLET_MONTH.value]:
            return Decimal((self.duration_days + 29) // 30)
        if self.pricing_unit in [PricingUnit.FIXED.value, PricingUnit.FIXED_BATCH.value]:
            return Decimal("1")
        return Decimal(self.duration_days)

    def to_dict(self):
        return {
            "duration_days": self.duration_days,
            "quantity": self.quantity,
            "weight_kg": self.weight_kg,
            "box_count": self.box_count,
            "unit_price": self.unit_price,
            "pricing_unit": self.pricing_unit,
            "subtotal": self.subtotal,
            "total_fee": self.subtotal,
            "billable_periods": self.billable_periods,
        }


class PricingCalculator:
    """
    Computes cold storage storage fee based on duration, weight/boxes, and unit pricing models.
    """

    @staticmethod
    def calculate_duration_days(entry_date: Union[date, str], exit_date: Union[date, str]) -> int:
        if isinstance(entry_date, str):
            entry_date = date.fromisoformat(entry_date)
        if isinstance(exit_date, str):
            exit_date = date.fromisoformat(exit_date)

        delta = (exit_date - entry_date).days
        if delta < 0:
            raise ValueError("Exit date cannot be before entry date.")
        # Same-day storage is billed as one day.
        return max(1, delta)

    @classmethod
    def calculate_storage_fee(
        cls,
        pricing_unit: str,
        unit_price: Union[Decimal, float],
        entry_date: Union[date, str],
        exit_date: Union[date, str],
        weight_kg: Union[Decimal, float] = Decimal("0.00"),
        box_count: Union[Decimal, float, int] = 0,
        pallet_count: Union[Decimal, float, int] = 0,
    ) -> Decimal:
        duration_days = cls.calculate_duration_days(entry_date, exit_date)
        def _strict_decimal(value, field_name: str, places: int = 4) -> Decimal:
            try:
                dec = Decimal(str(value))
            except Exception as exc:
                raise ValueError(f"Invalid {field_name}.") from exc
            if not dec.is_finite():
                raise ValueError(f"Invalid {field_name}: non-finite value.")
            quantum = Decimal(1).scaleb(-places)
            return dec.quantize(quantum, rounding=ROUND_HALF_UP)

        p = _strict_decimal(unit_price, "unit_price")
        w = _strict_decimal(weight_kg, "weight_kg")
        b = _strict_decimal(box_count, "box_count", 0)
        pallet = _strict_decimal(pallet_count, "pallet_count", 0)
        d = Decimal(duration_days)
        if p < 0 or w < 0 or b < 0 or pallet < 0:
            raise ValueError("Pricing inputs cannot be negative.")

        aliases = {
            PricingUnit.PER_KG_DAY.value, PricingUnit.PER_KG_MONTH.value,
            PricingUnit.PER_BOX_DAY.value, PricingUnit.PER_BOX_MONTH.value,
            PricingUnit.PER_PALLET_MONTH.value, PricingUnit.FIXED.value,
            PricingUnit.FIXED_BATCH.value,
            "PER_KG_DAY", "PER_KG_MONTH", "PER_BOX_DAY", "PER_BOX_MONTH",
            "PER_PALLET_MONTH", "FIXED", "FIXED_BATCH",
        }
        if pricing_unit not in aliases:
            raise ValueError(f"Unsupported pricing unit: {pricing_unit}")
        if pricing_unit in [PricingUnit.PER_PALLET_MONTH.value, "PER_PALLET_MONTH"] and pallet <= 0:
            raise ValueError("pallet_count must be greater than zero for per-pallet pricing.")

        if pricing_unit in [PricingUnit.PER_KG_DAY.value, "PER_KG_DAY"]:
            fee = w * p * d
        elif pricing_unit in [PricingUnit.PER_BOX_DAY.value, "PER_BOX_DAY"]:
            fee = b * p * d
        elif pricing_unit in [PricingUnit.PER_BOX_MONTH.value, "PER_BOX_MONTH"]:
            # Months counted in 30-day blocks with ceiling
            months = Decimal((duration_days + 29) // 30)
            fee = b * p * months
        elif pricing_unit in [PricingUnit.PER_KG_MONTH.value, "PER_KG_MONTH"]:
            months = Decimal((duration_days + 29) // 30)
            fee = w * p * months
        elif pricing_unit in [PricingUnit.PER_PALLET_MONTH.value, "PER_PALLET_MONTH"]:
            months = Decimal((duration_days + 29) // 30)
            fee = pallet * p * months
        elif pricing_unit in [PricingUnit.FIXED.value, PricingUnit.FIXED_BATCH.value, "FIXED", "FIXED_BATCH"]:
            # Fixed pricing is a single lump sum for the storage batch.
            # Do not multiply by quantity here: the live storage path treats
            # FIXED/FIXED_BATCH as a batch-level fee.
            fee = p
        else:
            raise ValueError(f"Unsupported pricing unit: {pricing_unit}")

        return fee.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    @classmethod
    def calculate_fee(
        cls,
        entry_date: Union[date, str],
        exit_date: Union[date, str],
        weight_kg: float = 0.0,
        box_count: int = 0,
        unit_price: float = 0.0,
        pricing_unit: str = PricingUnit.PER_KG_DAY.value,
        quantity: float = 1.0,
        net_weight_kg: Optional[float] = None,
    ) -> StorageFeeResult:
        actual_weight = net_weight_kg if net_weight_kg is not None else weight_kg

        duration = cls.calculate_duration_days(entry_date, exit_date)

        def _decimal_input(value, field_name: str, places: int = 4) -> Decimal:
            try:
                dec = Decimal(str(value))
            except Exception as exc:
                raise ValueError(f"Invalid {field_name}.") from exc
            if not dec.is_finite():
                raise ValueError(f"Invalid {field_name}: non-finite value.")
            quantum = Decimal(1).scaleb(-places)
            return dec.quantize(quantum, rounding=ROUND_HALF_UP)

        w_dec = _decimal_input(actual_weight, "weight_kg")
        b_dec = _decimal_input(box_count, "box_count", 0)
        p_dec = _decimal_input(unit_price, "unit_price")
        d_dec = Decimal(duration)
        q_dec = _decimal_input(quantity, "quantity")
        if w_dec < 0 or b_dec < 0 or p_dec < 0 or q_dec <= 0:
            raise ValueError("Pricing inputs cannot be negative.")

        supported_units = {u.value for u in PricingUnit}
        if pricing_unit not in supported_units:
            raise ValueError(f"Unsupported pricing unit: {pricing_unit}")

        if pricing_unit == PricingUnit.PER_KG_DAY.value:
            # Fee = weight_kg * unit_price_per_day * days
            subtotal = w_dec * p_dec * d_dec

        elif pricing_unit == PricingUnit.PER_KG_MONTH.value:
            # Monthly billing uses the same 30-day block ceiling as the live exit path.
            months = Decimal((duration + 29) // 30)
            subtotal = w_dec * p_dec * months

        elif pricing_unit == PricingUnit.PER_BOX_DAY.value:
            # Fee = box_count * unit_price_per_day * days
            subtotal = b_dec * p_dec * d_dec

        elif pricing_unit == PricingUnit.PER_BOX_MONTH.value:
            months = Decimal((duration + 29) // 30)
            subtotal = b_dec * p_dec * months

        elif pricing_unit == PricingUnit.PER_PALLET_MONTH.value:
            # Compatibility API has no pallet_count argument; derive nothing implicitly.
            # Callers must use calculate_storage_fee when pricing per pallet.
            raise ValueError("PER_PALLET_MONTH requires pallet_count; use calculate_storage_fee().")

        elif pricing_unit in (PricingUnit.FIXED.value, PricingUnit.FIXED_BATCH.value):
            # Fixed lump sum per lot / batch. Quantity must not multiply a
            # batch-level forfait; this path must match calculate_storage_fee.
            subtotal = p_dec

        else:
            raise ValueError(f"Unsupported pricing unit: {pricing_unit}")

        rounded_subtotal = subtotal.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

        return StorageFeeResult(
            duration_days=duration,
            quantity=q_dec,
            weight_kg=w_dec,
            box_count=int(b_dec),
            unit_price=p_dec,
            pricing_unit=pricing_unit,
            subtotal=rounded_subtotal,
        )
