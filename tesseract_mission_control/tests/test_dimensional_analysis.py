import unittest

from src.mathematics.model_schema import validate_model_definition
from src.mathematics.dimensional_analysis import (
    DimensionalAnalysisError,
    analyze_model_dimensions,
)
from src.mathematics.dimensions import (
    DIMENSIONLESS,
    LENGTH,
    TIME,
    VELOCITY,
)


def make_model(inputs, expression, output_unit):
    return validate_model_definition({
        "id": "dimensional_test",
        "version": "1.0",
        "description": "Dimensional analyzer test",
        "inputs": inputs,
        "outputs": [
            {
                "id": "result",
                "expression": expression,
                "unit": output_unit,
            }
        ],
    })


class DimensionalAnalysisTests(unittest.TestCase):

    def setUp(self):
        self.inputs = [
            {"id": "distance", "unit": "m", "required": True},
            {"id": "duration", "unit": "s", "required": True},
            {"id": "speed", "unit": "m/s", "required": True},
            {"id": "angle", "unit": "rad", "required": True},
        ]

    def analyze(self, expression, output_unit, inputs=None):
        model = make_model(
            self.inputs if inputs is None else inputs,
            expression,
            output_unit,
        )
        return analyze_model_dimensions(model)

    def test_distance_output(self):
        result = self.analyze("distance", "m")
        self.assertEqual(result.output_dimensions, (("result", LENGTH),))

    def test_numeric_literal_dimensionless(self):
        result = self.analyze("42", "1")
        self.assertEqual(
            result.output_dimensions,
            (("result", DIMENSIONLESS),),
        )


    def test_mat003_literal_above_mat001_limit_is_accepted(self):
        result = self.analyze("1e13", "1")
        self.assertEqual(
            result.output_dimensions,
            (("result", DIMENSIONLESS),),
        )

    def test_mat003_literal_above_mat002_limit_is_rejected(self):
        with self.assertRaises(DimensionalAnalysisError):
            self.analyze("1e16", "1")

    def test_constants_dimensionless(self):
        self.analyze("pi + e", "1")

    def test_addition_same_dimensions(self):
        self.analyze("distance + distance", "m")

    def test_subtraction_same_dimensions(self):
        self.analyze("distance - distance", "m")

    def test_addition_mismatch_rejected(self):
        with self.assertRaises(DimensionalAnalysisError):
            self.analyze("distance + duration", "m")

    def test_subtraction_mismatch_rejected(self):
        with self.assertRaises(DimensionalAnalysisError):
            self.analyze("distance - speed", "m")

    def test_multiplication(self):
        self.analyze("speed * duration", "m")

    def test_division(self):
        self.analyze("distance / duration", "m/s")

    def test_division_inverse_time(self):
        self.analyze("1 / duration", "Hz")

    def test_power_positive_integer(self):
        self.analyze("distance ** 2 / distance", "m")

    def test_power_negative_integer(self):
        self.analyze("distance ** -1 * distance ** 2", "m")

    def test_power_decimal_integer(self):
        self.analyze("distance ** 2.0 / distance", "m")

    def test_dimensioned_base_variable_exponent_rejected(self):
        with self.assertRaises(DimensionalAnalysisError):
            self.analyze("distance ** duration", "m")

    def test_dimensioned_base_noninteger_exponent_rejected(self):
        with self.assertRaises(DimensionalAnalysisError):
            self.analyze("distance ** 0.5", "m")

    def test_dimensioned_base_exponent_over_limit_rejected(self):
        with self.assertRaises(DimensionalAnalysisError):
            self.analyze("distance ** 9", "m")

    def test_exponent_must_be_dimensionless(self):
        with self.assertRaises(DimensionalAnalysisError):
            self.analyze("distance ** speed", "m")

    def test_dimensionless_base_variable_exponent(self):
        self.analyze("2 ** scalar", "1", inputs=[{"id": "scalar", "unit": "1", "required": True}])

    def test_sqrt_even_dimensions(self):
        self.analyze("sqrt(distance ** 2)", "m")

    def test_sqrt_odd_dimensions_rejected(self):
        with self.assertRaises(DimensionalAnalysisError):
            self.analyze("sqrt(distance)", "m")

    def test_sqrt_inverse_even_dimensions(self):
        self.analyze("sqrt(1 / (duration ** 2))", "Hz")

    def test_trigonometry_angle(self):
        self.analyze("sin(angle)", "1")

    def test_trigonometry_dimensionless(self):
        self.analyze("cos(2)", "1")

    def test_trigonometry_length_rejected(self):
        with self.assertRaises(DimensionalAnalysisError):
            self.analyze("sin(distance)", "1")

    def test_exp_dimensionless(self):
        self.analyze("exp(2)", "1")

    def test_log_dimensionless(self):
        self.analyze("log(2)", "1")

    def test_exp_dimensioned_rejected(self):
        with self.assertRaises(DimensionalAnalysisError):
            self.analyze("exp(distance)", "1")

    def test_log_dimensioned_rejected(self):
        with self.assertRaises(DimensionalAnalysisError):
            self.analyze("log(duration)", "1")

    def test_abs_preserves_dimensions(self):
        self.analyze("abs(distance)", "m")

    def test_min_preserves_dimensions(self):
        self.analyze("min(distance, distance)", "m")

    def test_max_preserves_dimensions(self):
        self.analyze("max(distance, distance)", "m")

    def test_min_mismatched_dimensions_rejected(self):
        with self.assertRaises(DimensionalAnalysisError):
            self.analyze("min(distance, duration)", "m")

    def test_invalid_function_arity_rejected(self):
        with self.assertRaises(DimensionalAnalysisError):
            self.analyze("sin(distance, duration)", "1")

    def test_unknown_function_rejected(self):
        with self.assertRaises(DimensionalAnalysisError):
            self.analyze("unknown(distance)", "m")

    def test_attribute_access_rejected(self):
        with self.assertRaises(DimensionalAnalysisError):
            self.analyze("distance.real", "m")

    def test_undeclared_variable_rejected(self):
        with self.assertRaises(DimensionalAnalysisError):
            self.analyze("unknown_variable", "m")

    def test_output_unit_mismatch_rejected(self):
        with self.assertRaises(DimensionalAnalysisError):
            self.analyze("distance", "s")

    def test_output_expression_is_not_executed(self):
        # The analyzer infers dimensions only; no numerical value is produced.
        result = self.analyze("distance + distance", "m")
        self.assertEqual(
            result.output_dimensions[0][1],
            (1, 0, 0, 0),
        )

    def test_referenced_inputs_recorded(self):
        result = self.analyze("speed * duration", "m")
        self.assertEqual(
            result.referenced_inputs,
            ("duration", "speed"),
        )

    def test_unreferenced_optional_input_allowed(self):
        inputs = [
            {"id": "distance", "unit": "m", "required": True},
            {"id": "unused", "unit": "s", "required": False},
        ]
        result = self.analyze("distance", "m", inputs)
        self.assertEqual(result.referenced_inputs, ("distance",))

    def test_dimension_exponent_limit_rejected(self):
        expression = " * ".join(["distance ** 8"] * 9)
        with self.assertRaises(DimensionalAnalysisError):
            self.analyze(expression, "1")

    def test_expression_length_limit(self):
        from dataclasses import replace

        model = make_model(self.inputs, "1", "1")
        oversized = replace(
            model.outputs[0],
            expression="1" * 513,
        )
        altered_model = replace(
            model,
            outputs=(oversized,),
        )

        with self.assertRaises(DimensionalAnalysisError):
            analyze_model_dimensions(altered_model)

    def test_invalid_syntax_rejected(self):
        with self.assertRaises(DimensionalAnalysisError):
            self.analyze("distance +", "m")

    def test_boolean_constant_rejected(self):
        with self.assertRaises(DimensionalAnalysisError):
            self.analyze("True", "1")

    def test_string_constant_rejected(self):
        with self.assertRaises(DimensionalAnalysisError):
            self.analyze("'text'", "1")

    def test_non_model_input_rejected(self):
        with self.assertRaises(DimensionalAnalysisError):
            analyze_model_dimensions({})

    def test_multiple_outputs(self):
        model = validate_model_definition({
            "id": "multiple_outputs",
            "version": "1",
            "description": "Two output test",
            "inputs": [
                {"id": "distance", "unit": "m", "required": True},
                {"id": "duration", "unit": "s", "required": True},
            ],
            "outputs": [
                {"id": "length", "expression": "distance", "unit": "m"},
                {"id": "rate", "expression": "distance / duration", "unit": "m/s"},
            ],
        })
        result = analyze_model_dimensions(model)
        self.assertEqual(len(result.output_dimensions), 2)
        self.assertEqual(result.aggregate_ast_nodes, 10)


    def _aggregate_test_model(self, output_count):
        def balanced_sum(terms):
            if len(terms) == 1:
                return terms[0]
            midpoint = len(terms) // 2
            left = balanced_sum(terms[:midpoint])
            right = balanced_sum(terms[midpoint:])
            return f"({left} + {right})"

        # 43 leaves produce exactly 128 AST nodes:
        # Expression + 43 Constants + 42 BinOps + 42 Add operators.
        # Balanced construction keeps recursion depth safely below 32.
        expression = balanced_sum(["1"] * 43)

        return validate_model_definition({
            "id": "aggregate_boundary",
            "version": "1",
            "description": "Aggregate AST boundary test",
            "inputs": [],
            "outputs": [
                {
                    "id": f"output_{index}",
                    "expression": expression,
                    "unit": "1",
                }
                for index in range(output_count)
            ],
        })

    def test_aggregate_ast_exact_limit_accepted(self):
        model = self._aggregate_test_model(8)
        result = analyze_model_dimensions(model)
        self.assertEqual(result.aggregate_ast_nodes, 1024)

    def test_aggregate_ast_over_limit_rejected(self):
        model = self._aggregate_test_model(9)
        with self.assertRaises(DimensionalAnalysisError):
            analyze_model_dimensions(model)


if __name__ == "__main__":
    unittest.main()
