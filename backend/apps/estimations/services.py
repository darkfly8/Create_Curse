from decimal import Decimal

from rest_framework.exceptions import ValidationError


def calculate_quantity(calculation_type, inputs):
    """Quantity estimation engine — excavation, formwork, rebar."""
    calc = calculation_type.lower()
    if calc == "excavation":
        length = Decimal(str(inputs.get("length", 0)))
        width = Decimal(str(inputs.get("width", 0)))
        depth = Decimal(str(inputs.get("depth", 0)))
        count = Decimal(str(inputs.get("count", 1)))
        quantity = length * width * depth * count
        formula = "length * width * depth * count"
    elif calc == "formwork":
        length = Decimal(str(inputs.get("length", 0)))
        width = Decimal(str(inputs.get("width", 0)))
        count = Decimal(str(inputs.get("count", 1)))
        quantity = length * width * count
        formula = "length * width * count"
    elif calc == "rebar":
        # Simplified weight: length * quantity * factor by diameter (kg/m approx)
        diameter = Decimal(str(inputs.get("diameter", 0)))
        length = Decimal(str(inputs.get("length", 0)))
        qty = Decimal(str(inputs.get("quantity", 1)))
        factor = (diameter ** 2) / Decimal("162")  # common rebar formula kg/m
        quantity = length * qty * factor
        formula = "length * quantity * (diameter^2 / 162)"
    elif calc == "custom":
        quantity = Decimal(str(inputs.get("quantity", 0)))
        formula = "custom quantity"
    else:
        raise ValidationError({"calculation_type": f"Unsupported type: {calculation_type}"})

    return {
        "calculation_type": calc,
        "quantity": float(quantity),
        "unit_id": inputs.get("unit_id"),
        "formula": formula,
    }
