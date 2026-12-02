"""
Cold Chamber Occupancy Calculation Engine
Computes real-time dynamic occupancy and capacity strictly from live active storage batches.
"""
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import List, Optional
from frigo_gestion_pro.app.models.chamber import Chamber, ChamberStatus
from frigo_gestion_pro.app.models.storage import BatchStatus, StorageBatch


@dataclass(frozen=True)
class ChamberOccupancyMetrics:
    chamber_id: int
    chamber_name: str
    chamber_code: str
    capacity_kg: Decimal
    capacity_boxes: int
    current_weight_kg: Decimal
    current_box_count: int
    available_weight_kg: Decimal
    available_boxes: int
    occupancy_weight_pct: Decimal
    occupancy_box_pct: Decimal
    active_batches_count: int
    calculated_status: str

    # Property aliases for UI views
    @property
    def max_weight_capacity_kg(self) -> float:
        return self.capacity_kg

    @property
    def max_box_capacity(self) -> int:
        return self.capacity_boxes

    @property
    def current_stored_weight_kg(self) -> float:
        return self.current_weight_kg

    @property
    def current_stored_boxes(self) -> int:
        return self.current_box_count

    @property
    def occupancy_percentage(self) -> float:
        return self.occupancy_weight_pct

    @property
    def status(self) -> str:
        return self.calculated_status

    def to_dict(self):
        return {
            "chamber_id": self.chamber_id,
            "chamber_name": self.chamber_name,
            "chamber_code": self.chamber_code,
            "capacity_kg": self.capacity_kg,
            "max_weight_capacity_kg": self.capacity_kg,
            "capacity_boxes": self.capacity_boxes,
            "max_box_capacity": self.capacity_boxes,
            "current_weight_kg": self.current_weight_kg,
            "current_stored_weight_kg": self.current_weight_kg,
            "current_box_count": self.current_box_count,
            "current_stored_boxes": self.current_box_count,
            "available_weight_kg": self.available_weight_kg,
            "available_boxes": self.available_boxes,
            "occupancy_weight_pct": self.occupancy_weight_pct,
            "occupancy_percentage": self.occupancy_weight_pct,
            "occupancy_box_pct": self.occupancy_box_pct,
            "active_batches_count": self.active_batches_count,
            "calculated_status": self.calculated_status,
            "status": self.calculated_status,
        }


class OccupancyCalculator:
    """Computes authoritative chamber occupancy metrics."""

    @staticmethod
    def calculate_chamber_occupancy(chamber: Chamber, active_batches: List[StorageBatch]) -> ChamberOccupancyMetrics:
        """Calculate occupancy from either ORM objects or serialized dictionaries."""
        def _get(obj, key, default=None):
            if isinstance(obj, dict):
                return obj.get(key, default)
            return getattr(obj, key, default)

        def _decimal(value, default="0"):
            if value is None:
                return Decimal(default)
            try:
                value = Decimal(str(value))
            except Exception as exc:
                raise ValueError("Invalid numeric occupancy value.") from exc
            if not value.is_finite():
                raise ValueError("Invalid numeric occupancy value.")
            return value

        chamber_id = _get(chamber, "id", _get(chamber, "chamber_id"))
        capacity_kg = _decimal(_get(chamber, "capacity_kg", _get(chamber, "max_weight_capacity_kg", 0)))
        capacity_boxes = int(_get(chamber, "capacity_boxes", _get(chamber, "max_box_capacity", 0)) or 0)
        chamber_status = str(_get(chamber, "status", ChamberStatus.AVAILABLE.value))

        # Sum only active or partially exited batches.
        valid_batches = []
        for batch in (active_batches or []):
            batch_chamber_id = _get(batch, "chamber_id")
            batch_status = str(_get(batch, "status", ""))
            if batch_chamber_id == chamber_id and batch_status in (BatchStatus.ACTIVE.value, BatchStatus.PARTIALLY_EXITED.value, "STORED"):
                valid_batches.append(batch)

        current_weight = sum((_decimal(_get(b, "remaining_weight_kg", 0)) for b in valid_batches), Decimal("0"))
        current_boxes = sum(int(_get(b, "remaining_box_count", 0) or 0) for b in valid_batches)

        avail_weight = max(Decimal("0"), capacity_kg - current_weight)
        avail_boxes = max(0, capacity_boxes - current_boxes) if capacity_boxes > 0 else 0

        # Calculate percentages safely.
        occ_weight_pct = ((current_weight / capacity_kg) * Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) if capacity_kg > 0 else Decimal("0.00")
        occ_box_pct = (Decimal(current_boxes) / Decimal(capacity_boxes) * Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) if capacity_boxes > 0 else Decimal("0.00")

        # Determine calculated status.
        if chamber_status == ChamberStatus.MAINTENANCE.value:
            calc_status = ChamberStatus.MAINTENANCE.value
        elif current_weight <= 0 and (capacity_boxes <= 0 or current_boxes <= 0):
            calc_status = ChamberStatus.AVAILABLE.value
        elif (capacity_kg > 0 and current_weight >= capacity_kg) or (
            capacity_boxes > 0 and current_boxes >= capacity_boxes
        ):
            calc_status = ChamberStatus.FULL.value
        else:
            calc_status = ChamberStatus.PARTIAL.value

        return ChamberOccupancyMetrics(
            chamber_id=chamber_id,
            chamber_name=str(_get(chamber, "name", _get(chamber, "chamber_name", ""))),
            chamber_code=str(_get(chamber, "code", _get(chamber, "chamber_code", ""))),
            capacity_kg=capacity_kg.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
            capacity_boxes=capacity_boxes,
            current_weight_kg=current_weight.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
            current_box_count=current_boxes,
            available_weight_kg=avail_weight.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
            available_boxes=avail_boxes,
            occupancy_weight_pct=occ_weight_pct,
            occupancy_box_pct=occ_box_pct,
            active_batches_count=len(valid_batches),
            calculated_status=calc_status,
        )

    # Compatibility name used by ChamberService and older integrations.
    compute_chamber_occupancy = calculate_chamber_occupancy
