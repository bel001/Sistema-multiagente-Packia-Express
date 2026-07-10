from __future__ import annotations

from typing import Any


def calculate_shipping_price(
    *,
    weight_kg: float,
    length_cm: float,
    width_cm: float,
    height_cm: float,
    distance_km: float,
    priority: str,
    content_type: str,
    operation: dict[str, Any],
) -> dict[str, float | str]:
    """Calcula una tarifa reproducible para PackIA Express.

    No representa una tarifa comercial real. Es una política de negocio configurable
    para el proyecto: cargo base + peso facturable + distancia + manejo especial +
    recargo por prioridad.
    """
    volume_cm3 = round(length_cm * width_cm * height_cm, 2)
    volumetric_divisor = float(operation.get("volumetric_divisor", 5000))
    volumetric_weight_kg = round(volume_cm3 / volumetric_divisor, 2)
    billable_weight_kg = round(max(weight_kg, volumetric_weight_kg), 2)

    base_fee_pen = float(operation.get("base_fee_pen", 8.50))
    per_kg_pen = float(operation.get("per_billable_kg_pen", 2.20))
    per_km_pen = float(operation.get("per_km_pen", 0.045))
    weight_charge_pen = round(billable_weight_kg * per_kg_pen, 2)
    distance_charge_pen = round(max(distance_km, 0) * per_km_pen, 2)

    content = (content_type or "").lower()
    special_handling_pen = 0.0
    special_reason = "Sin manejo especial"
    if any(term in content for term in ["frágil", "fragil", "vidrio"]):
        special_handling_pen = float(operation.get("fragile_handling_pen", 8.00))
        special_reason = "Manejo frágil"
    elif any(term in content for term in ["tecnología", "tecnologia", "electrónico", "electronico"]):
        special_handling_pen = float(operation.get("technology_handling_pen", 5.00))
        special_reason = "Manejo de tecnología"

    subtotal_pen = round(base_fee_pen + weight_charge_pen + distance_charge_pen + special_handling_pen, 2)
    urgent_rate = float(operation.get("urgent_surcharge_percent", 35.0)) / 100
    priority_surcharge_pen = round(subtotal_pen * urgent_rate, 2) if priority.lower() == "urgente" else 0.0
    total_pen = round(subtotal_pen + priority_surcharge_pen, 2)

    return {
        "volume_cm3": volume_cm3,
        "volumetric_weight_kg": volumetric_weight_kg,
        "billable_weight_kg": billable_weight_kg,
        "base_fee_pen": round(base_fee_pen, 2),
        "weight_charge_pen": weight_charge_pen,
        "distance_charge_pen": distance_charge_pen,
        "special_handling_pen": round(special_handling_pen, 2),
        "special_handling_reason": special_reason,
        "priority_surcharge_pen": priority_surcharge_pen,
        "subtotal_pen": subtotal_pen,
        "total_pen": total_pen,
        "currency": "PEN",
        "formula": "cargo base + peso facturable + distancia + manejo especial + prioridad",
    }
