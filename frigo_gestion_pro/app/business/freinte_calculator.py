"""
Freinte (Weight Loss / Moisture Shrinkage) Calculation Engine
Transparent and configurable commercial calculations for cold storage.
"""
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import Union


@dataclass(frozen=True)
class FreinteCalculationResult:
    initial_weight_kg: Decimal
    freinte_percentage: Decimal
    freinte_weight_kg: Decimal
    net_weight_kg: Decimal

    def to_dict(self):
        return {
            "initial_weight_kg": self.initial_weight_kg,
            "freinte_percentage": self.freinte_percentage,
            "freinte_weight_kg": self.freinte_weight_kg,
            "net_weight_kg": self.net_weight_kg,
        }


class FreinteCalculator:
    """
    Computes natural moisture evaporation and storage shrinkage (freinte).
    Standard formula:
      freinte_kg = initial_weight_kg * (freinte_percentage / 100)
      net_weight_kg = initial_weight_kg - freinte_kg
    """

    @staticmethod
    def compute_net_and_freinte(gross_weight: Union[Decimal, float], freinte_percentage: Union[Decimal, float]):
        try:
            g = Decimal(str(gross_weight))
            r = Decimal(str(freinte_percentage))
        except Exception as exc:
            raise ValueError("Freinte inputs must be valid numbers.") from exc
        if not g.is_finite() or not r.is_finite():
            raise ValueError("Freinte inputs must be finite numbers.")
        if g < 0:
            raise ValueError("Weight cannot be negative.")
        if r < 0 or r > 100:
            raise ValueError("Freinte percentage must be between 0% and 100%.")
        freinte = (g * r / Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        net = (g - freinte).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        return freinte, net

    @staticmethod
    def calculate(initial_weight_kg: Decimal, freinte_percentage: Decimal) -> FreinteCalculationResult:
        try:
            weight_dec = Decimal(str(initial_weight_kg)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
            pct_dec = Decimal(str(freinte_percentage)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
        except Exception as exc:
            raise ValueError("Freinte inputs must be valid numbers.") from exc
        if not weight_dec.is_finite() or not pct_dec.is_finite():
            raise ValueError("Freinte inputs must be finite numbers.")

        if weight_dec < 0:
            raise ValueError("Weight cannot be negative.")
        if pct_dec < 0 or pct_dec > 100:
            raise ValueError("Freinte percentage must be between 0% and 100%.")

        freinte_dec = (weight_dec * pct_dec / Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        net_dec = (weight_dec - freinte_dec).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

        return FreinteCalculationResult(
            initial_weight_kg=weight_dec,
            freinte_percentage=pct_dec,
            freinte_weight_kg=freinte_dec,
            net_weight_kg=net_dec,
        )

    @staticmethod
    def calculate_from_actual_exit(initial_weight_kg: Decimal, actual_exit_weight_kg: float) -> FreinteCalculationResult:
        # Convert and validate before comparisons. Comparing NaN/Infinity before
        # finiteness validation can silently bypass ordinary range checks.
        try:
            weight_dec = Decimal(str(initial_weight_kg)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
            exit_dec = Decimal(str(actual_exit_weight_kg)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
        except Exception as exc:
            raise ValueError("Weight inputs must be valid numbers.") from exc
        if not weight_dec.is_finite() or not exit_dec.is_finite():
            raise ValueError("Weight inputs must be finite numbers.")
        if weight_dec < 0 or exit_dec < 0:
            raise ValueError("Weight cannot be negative.")
        if exit_dec > weight_dec:
            raise ValueError("Exit weight cannot exceed initial weight.")

        loss_dec = (weight_dec - exit_dec).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        pct_dec = ((loss_dec / weight_dec) * Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) if weight_dec > 0 else Decimal("0.00")

        return FreinteCalculationResult(
            initial_weight_kg=weight_dec,
            freinte_percentage=pct_dec,
            freinte_weight_kg=loss_dec,
            net_weight_kg=exit_dec,
        )
