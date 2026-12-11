import math
import unittest

from src.mathematics import ExpressionError, evaluate_expression


class ExpressionTests(unittest.TestCase):

    def test_basic_arithmetic(self):
        self.assertEqual(evaluate_expression("2 + 3 * 4"), 14.0)

    def test_parentheses(self):
        self.assertEqual(evaluate_expression("(2 + 3) * 4"), 20.0)

    def test_variables(self):
        self.assertEqual(
            evaluate_expression("2*x + y", {"x": 4, "y": 3}),
            11.0
        )

    def test_constants(self):
        self.assertAlmostEqual(
            evaluate_expression("pi"),
            math.pi
        )

    def test_trigonometry(self):
        self.assertAlmostEqual(
            evaluate_expression("sin(pi / 2)"),
            1.0
        )

    def test_square_root(self):
        self.assertEqual(evaluate_expression("sqrt(81)"), 9.0)

    def test_exponential(self):
        self.assertAlmostEqual(
            evaluate_expression("log(exp(2))"),
            2.0
        )

    def test_min_max(self):
        self.assertEqual(evaluate_expression("max(2, 5, 3)"), 5.0)
        self.assertEqual(evaluate_expression("min(2, 5, 3)"), 2.0)

    def test_unary_operators(self):
        self.assertEqual(evaluate_expression("-(-5)"), 5.0)

    def test_division_by_zero_rejected(self):
        with self.assertRaises(ExpressionError):
            evaluate_expression("1 / 0")

    def test_unknown_variable_rejected(self):
        with self.assertRaises(ExpressionError):
            evaluate_expression("x + 1")

    def test_import_rejected(self):
        with self.assertRaises(ExpressionError):
            evaluate_expression("__import__('os')")

    def test_attribute_access_rejected(self):
        with self.assertRaises(ExpressionError):
            evaluate_expression("math.sqrt(4)")

    def test_arbitrary_execution_rejected(self):
        with self.assertRaises(ExpressionError):
            evaluate_expression("open('/tmp/test', 'w')")

    def test_comprehension_rejected(self):
        with self.assertRaises(ExpressionError):
            evaluate_expression("[x for x in range(10)]")

    def test_boolean_rejected(self):
        with self.assertRaises(ExpressionError):
            evaluate_expression("True")

    def test_negative_square_root_rejected(self):
        with self.assertRaises(ExpressionError):
            evaluate_expression("sqrt(-1)")

    def test_invalid_logarithm_rejected(self):
        with self.assertRaises(ExpressionError):
            evaluate_expression("log(0)")

    def test_excessive_exponent_rejected(self):
        with self.assertRaises(ExpressionError):
            evaluate_expression("2 ** 100")

    def test_non_finite_result_rejected(self):
        with self.assertRaises(ExpressionError):
            evaluate_expression("1e309")

    def test_magnitude_limit(self):
        with self.assertRaises(ExpressionError):
            evaluate_expression("1000000000001")

    def test_invalid_variable_name(self):
        with self.assertRaises(ExpressionError):
            evaluate_expression("x + 1", {"__import__": 2})

    def test_non_numeric_variable(self):
        with self.assertRaises(ExpressionError):
            evaluate_expression("x + 1", {"x": True})

    def test_invalid_syntax(self):
        with self.assertRaises(ExpressionError):
            evaluate_expression("2 + * 3")

    def test_empty_expression(self):
        with self.assertRaises(ExpressionError):
            evaluate_expression("")


    def test_none_variables_allowed(self):
        self.assertEqual(evaluate_expression("2 + 3", None), 5.0)

    def test_empty_dictionary_allowed(self):
        self.assertEqual(evaluate_expression("pi", {}), math.pi)

    def test_empty_list_variables_rejected(self):
        with self.assertRaises(ExpressionError):
            evaluate_expression("2 + 3", [])

    def test_string_variables_rejected(self):
        with self.assertRaises(ExpressionError):
            evaluate_expression("2 + 3", "")

    def test_complex_variable_rejected(self):
        with self.assertRaises(ExpressionError):
            evaluate_expression("x + 1", {"x": 2j})

    def test_keyword_arguments_rejected(self):
        with self.assertRaises(ExpressionError):
            evaluate_expression("sqrt(x=4)")

    def test_invalid_function_argument_count(self):
        with self.assertRaises(ExpressionError):
            evaluate_expression("sin(1, 2)")

    def test_excessive_expression_rejected(self):
        with self.assertRaises(ExpressionError):
            evaluate_expression("1+" * 260 + "1")


if __name__ == "__main__":
    unittest.main()
