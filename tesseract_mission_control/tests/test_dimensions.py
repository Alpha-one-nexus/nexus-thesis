import math
import unittest

from src.mathematics import DimensionError, Quantity
from src.mathematics.dimensions import (
    LENGTH,
    MASS,
    TIME,
    ANGLE,
    VELOCITY,
    ACCELERATION,
    FORCE,
    FREQUENCY,
    MAX_DIMENSION_EXPONENT,
)


class DimensionalTests(unittest.TestCase):

    def test_metre_to_kilometre(self):
        q = Quantity.from_value(2500, "m")
        self.assertAlmostEqual(q.to("km"), 2.5)

    def test_kilometre_to_metre(self):
        q = Quantity.from_value(2.5, "km")
        self.assertAlmostEqual(q.to("m"), 2500)

    def test_centimetre_conversion(self):
        q = Quantity.from_value(100, "cm")
        self.assertAlmostEqual(q.to("m"), 1)

    def test_millimetre_conversion(self):
        q = Quantity.from_value(1000, "mm")
        self.assertAlmostEqual(q.to("m"), 1)

    def test_minutes_to_seconds(self):
        q = Quantity.from_value(2, "min")
        self.assertAlmostEqual(q.to("s"), 120)

    def test_hours_to_seconds(self):
        q = Quantity.from_value(1, "h")
        self.assertAlmostEqual(q.to("s"), 3600)

    def test_grams_to_kilograms(self):
        q = Quantity.from_value(500, "g")
        self.assertAlmostEqual(q.to("kg"), 0.5)

    def test_degrees_to_radians(self):
        q = Quantity.from_value(180, "deg")
        self.assertAlmostEqual(q.to("rad"), math.pi)

    def test_velocity_conversion(self):
        q = Quantity.from_value(36, "km/h")
        self.assertAlmostEqual(q.to("m/s"), 10)

    def test_acceleration_dimension(self):
        q = Quantity.from_value(9.81, "m/s^2")
        self.assertEqual(q.dimensions, ACCELERATION)

    def test_force_dimension(self):
        q = Quantity.from_value(10, "N")
        self.assertEqual(q.dimensions, FORCE)

    def test_frequency_dimension(self):
        q = Quantity.from_value(60, "Hz")
        self.assertEqual(q.dimensions, FREQUENCY)

    def test_add_compatible_quantities(self):
        a = Quantity.from_value(2, "m")
        b = Quantity.from_value(300, "cm")
        self.assertAlmostEqual((a + b).to("m"), 5)

    def test_subtract_compatible_quantities(self):
        a = Quantity.from_value(5, "m")
        b = Quantity.from_value(200, "cm")
        self.assertAlmostEqual((a - b).to("m"), 3)

    def test_reject_length_plus_time(self):
        a = Quantity.from_value(5, "m")
        b = Quantity.from_value(3, "s")
        with self.assertRaises(DimensionError):
            _ = a + b

    def test_reject_mass_minus_length(self):
        a = Quantity.from_value(5, "kg")
        b = Quantity.from_value(3, "m")
        with self.assertRaises(DimensionError):
            _ = a - b

    def test_multiply_derives_velocity(self):
        distance = Quantity.from_value(100, "m")
        duration = Quantity.from_value(10, "s")
        result = distance / duration
        self.assertEqual(result.dimensions, VELOCITY)
        self.assertAlmostEqual(result.si_value, 10)

    def test_velocity_times_time_derives_length(self):
        velocity = Quantity.from_value(10, "m/s")
        duration = Quantity.from_value(5, "s")
        result = velocity * duration
        self.assertEqual(result.dimensions, LENGTH)
        self.assertAlmostEqual(result.si_value, 50)

    def test_force_from_mass_and_acceleration(self):
        mass = Quantity.from_value(2, "kg")
        acceleration = Quantity.from_value(3, "m/s^2")
        result = mass * acceleration
        self.assertEqual(result.dimensions, FORCE)
        self.assertAlmostEqual(result.to("N"), 6)

    def test_integer_power(self):
        length = Quantity.from_value(3, "m")
        area = length ** 2
        self.assertEqual(area.dimensions, (2, 0, 0, 0))
        self.assertAlmostEqual(area.si_value, 9)

    def test_scalar_multiplication(self):
        length = Quantity.from_value(3, "m")
        result = 4 * length
        self.assertEqual(result.dimensions, LENGTH)
        self.assertAlmostEqual(result.to("m"), 12)

    def test_division_by_zero_rejected(self):
        length = Quantity.from_value(3, "m")
        zero = Quantity.from_value(0, "s")
        with self.assertRaises(DimensionError):
            _ = length / zero

    def test_incompatible_conversion_rejected(self):
        length = Quantity.from_value(3, "m")
        with self.assertRaises(DimensionError):
            length.to("s")

    def test_unknown_unit_rejected(self):
        with self.assertRaises(DimensionError):
            Quantity.from_value(3, "parsec")

    def test_boolean_value_rejected(self):
        with self.assertRaises(DimensionError):
            Quantity.from_value(True, "m")

    def test_complex_value_rejected(self):
        with self.assertRaises(DimensionError):
            Quantity.from_value(2j, "m")

    def test_non_finite_value_rejected(self):
        with self.assertRaises(DimensionError):
            Quantity.from_value(float("inf"), "m")

    def test_invalid_power_rejected(self):
        length = Quantity.from_value(3, "m")
        with self.assertRaises(DimensionError):
            length ** 1.5

    def test_original_input_provenance_preserved(self):
        q = Quantity.from_value(2.5, "km")
        self.assertEqual(q.source_value, 2.5)
        self.assertEqual(q.source_unit, "km")
        self.assertAlmostEqual(q.si_value, 2500)

    def test_dimension_constants(self):
        self.assertEqual(LENGTH, (1, 0, 0, 0))
        self.assertEqual(MASS, (0, 1, 0, 0))
        self.assertEqual(TIME, (0, 0, 1, 0))
        self.assertEqual(ANGLE, (0, 0, 0, 1))


    def test_oversized_integer_rejected_consistently(self):
        with self.assertRaises(DimensionError):
            Quantity.from_value(10 ** 10000, "m")

    def test_dimension_exponent_at_limit_accepted(self):
        q = Quantity(1.0, (MAX_DIMENSION_EXPONENT, 0, 0, 0))
        self.assertEqual(q.dimensions[0], MAX_DIMENSION_EXPONENT)

    def test_dimension_exponent_above_limit_rejected(self):
        with self.assertRaises(DimensionError):
            Quantity(1.0, (MAX_DIMENSION_EXPONENT + 1, 0, 0, 0))

    def test_boolean_dimension_exponent_rejected(self):
        with self.assertRaises(DimensionError):
            Quantity(1.0, (True, 0, 0, 0))

    def test_arithmetic_cannot_exceed_dimension_exponent_limit(self):
        q = Quantity(1.0, (MAX_DIMENSION_EXPONENT, 0, 0, 0))
        other = Quantity(1.0, (1, 0, 0, 0))
        with self.assertRaises(DimensionError):
            _ = q * other


if __name__ == "__main__":
    unittest.main()
