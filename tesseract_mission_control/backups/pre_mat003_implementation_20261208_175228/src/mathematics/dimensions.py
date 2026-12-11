"""NEXUS MAT-002: typed dimensional quantities and unit conversions."""

from dataclasses import dataclass
import math


DIMENSION_COUNT = 4
MAX_MAGNITUDE = 1e15
MAX_POWER = 8
MAX_DIMENSION_EXPONENT = 64

# Dimension order: length, mass, time, angle.
DIMENSIONLESS = (0, 0, 0, 0)
LENGTH = (1, 0, 0, 0)
MASS = (0, 1, 0, 0)
TIME = (0, 0, 1, 0)
ANGLE = (0, 0, 0, 1)

VELOCITY = (1, 0, -1, 0)
ACCELERATION = (1, 0, -2, 0)
FORCE = (1, 1, -2, 0)
FREQUENCY = (0, 0, -1, 0)


class DimensionError(ValueError):
    """Raised for incompatible or invalid physical dimensions."""


def _number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise DimensionError("A real numeric value is required.")

    try:
        result = float(value)
    except (OverflowError, ValueError):
        raise DimensionError("Numeric value cannot be represented safely.") from None

    if not math.isfinite(result):
        raise DimensionError("Non-finite values are not permitted.")

    if abs(result) > MAX_MAGNITUDE:
        raise DimensionError("Numerical magnitude limit exceeded.")

    return result


def _valid_dimensions(dimensions):
    if not isinstance(dimensions, tuple) or len(dimensions) != DIMENSION_COUNT:
        raise DimensionError("Invalid dimension vector.")

    if any(type(power) is not int for power in dimensions):
        raise DimensionError("Dimension exponents must be integers.")

    if any(abs(power) > MAX_DIMENSION_EXPONENT for power in dimensions):
        raise DimensionError("Dimension exponent limit exceeded.")

    return dimensions


@dataclass(frozen=True)
class UnitDefinition:
    symbol: str
    scale: float
    dimensions: tuple


UNITS = {
    "1": UnitDefinition("1", 1.0, DIMENSIONLESS),

    "m": UnitDefinition("m", 1.0, LENGTH),
    "km": UnitDefinition("km", 1000.0, LENGTH),
    "cm": UnitDefinition("cm", 0.01, LENGTH),
    "mm": UnitDefinition("mm", 0.001, LENGTH),

    "kg": UnitDefinition("kg", 1.0, MASS),
    "g": UnitDefinition("g", 0.001, MASS),

    "s": UnitDefinition("s", 1.0, TIME),
    "ms": UnitDefinition("ms", 0.001, TIME),
    "min": UnitDefinition("min", 60.0, TIME),
    "h": UnitDefinition("h", 3600.0, TIME),

    "rad": UnitDefinition("rad", 1.0, ANGLE),
    "deg": UnitDefinition("deg", math.pi / 180.0, ANGLE),

    "m/s": UnitDefinition("m/s", 1.0, VELOCITY),
    "km/h": UnitDefinition("km/h", 1000.0 / 3600.0, VELOCITY),

    "m/s^2": UnitDefinition("m/s^2", 1.0, ACCELERATION),
    "N": UnitDefinition("N", 1.0, FORCE),
    "Hz": UnitDefinition("Hz", 1.0, FREQUENCY),
}


def get_unit(symbol):
    if not isinstance(symbol, str) or symbol not in UNITS:
        raise DimensionError(f"Unsupported unit: {symbol!r}")
    return UNITS[symbol]


@dataclass(frozen=True)
class Quantity:
    """A normalized SI quantity with optional original input provenance."""

    si_value: float
    dimensions: tuple
    source_value: float | None = None
    source_unit: str | None = None

    def __post_init__(self):
        object.__setattr__(self, "si_value", _number(self.si_value))
        object.__setattr__(
            self, "dimensions", _valid_dimensions(self.dimensions)
        )

        if self.source_value is not None:
            object.__setattr__(
                self, "source_value", _number(self.source_value)
            )

        if self.source_unit is not None:
            get_unit(self.source_unit)

    @classmethod
    def from_value(cls, value, unit):
        definition = get_unit(unit)
        original = _number(value)
        normalized = _number(original * definition.scale)

        return cls(
            si_value=normalized,
            dimensions=definition.dimensions,
            source_value=original,
            source_unit=unit,
        )

    def to(self, unit):
        definition = get_unit(unit)

        if definition.dimensions != self.dimensions:
            raise DimensionError(
                f"Cannot convert dimensions {self.dimensions} to {unit}."
            )

        return _number(self.si_value / definition.scale)

    def _coerce(self, other):
        if isinstance(other, Quantity):
            return other

        if isinstance(other, (int, float)) and not isinstance(other, bool):
            return Quantity(_number(other), DIMENSIONLESS)

        raise DimensionError("Operation requires a quantity or real scalar.")

    def __add__(self, other):
        other = self._coerce(other)

        if self.dimensions != other.dimensions:
            raise DimensionError("Cannot add incompatible dimensions.")

        return Quantity(
            _number(self.si_value + other.si_value),
            self.dimensions,
        )

    def __sub__(self, other):
        other = self._coerce(other)

        if self.dimensions != other.dimensions:
            raise DimensionError("Cannot subtract incompatible dimensions.")

        return Quantity(
            _number(self.si_value - other.si_value),
            self.dimensions,
        )

    def __mul__(self, other):
        other = self._coerce(other)
        dimensions = tuple(
            a + b for a, b in zip(self.dimensions, other.dimensions)
        )

        return Quantity(
            _number(self.si_value * other.si_value),
            dimensions,
        )

    def __rmul__(self, other):
        return self.__mul__(other)

    def __truediv__(self, other):
        other = self._coerce(other)

        if other.si_value == 0:
            raise DimensionError("Division by zero.")

        dimensions = tuple(
            a - b for a, b in zip(self.dimensions, other.dimensions)
        )

        return Quantity(
            _number(self.si_value / other.si_value),
            dimensions,
        )

    def __pow__(self, power):
        if type(power) is not int or abs(power) > MAX_POWER:
            raise DimensionError("Power must be a bounded integer.")

        if self.si_value == 0 and power < 0:
            raise DimensionError("Zero cannot have a negative power.")

        dimensions = tuple(
            exponent * power for exponent in self.dimensions
        )

        try:
            result = self.si_value ** power
        except (OverflowError, ZeroDivisionError):
            raise DimensionError("Invalid power operation.") from None

        return Quantity(_number(result), dimensions)

    def __neg__(self):
        return Quantity(-self.si_value, self.dimensions)

    def compatible_with(self, other):
        return (
            isinstance(other, Quantity)
            and self.dimensions == other.dimensions
        )
