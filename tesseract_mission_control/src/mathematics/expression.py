"""Restricted, deterministic scalar mathematical expression evaluator.

This module evaluates mathematical expressions only.
It does not execute Python code, access files, or access the network.
"""

import ast
import math
import operator


MAX_EXPRESSION_LENGTH = 512
MAX_AST_NODES = 128
MAX_EVALUATION_DEPTH = 32
MAX_VARIABLES = 32
MAX_MAGNITUDE = 1e12
MAX_EXPONENT_MAGNITUDE = 12

CONSTANTS = {
    "pi": math.pi,
    "e": math.e,
}

BINARY_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
}

UNARY_OPERATORS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}

FUNCTIONS = {
    "sin": (math.sin, 1, 1),
    "cos": (math.cos, 1, 1),
    "tan": (math.tan, 1, 1),
    "sqrt": (math.sqrt, 1, 1),
    "exp": (math.exp, 1, 1),
    "log": (math.log, 1, 1),
    "abs": (abs, 1, 1),
    "min": (min, 2, 8),
    "max": (max, 2, 8),
}


class ExpressionError(ValueError):
    """Raised when an expression is invalid or outside permitted limits."""


def _checked_number(value, max_magnitude=MAX_MAGNITUDE):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ExpressionError("Only real numeric results are permitted.")

    try:
        result = float(value)
    except (OverflowError, ValueError):
        raise ExpressionError("Numeric result cannot be represented.") from None

    if not math.isfinite(result):
        raise ExpressionError("Non-finite numerical result rejected.")

    if abs(result) > max_magnitude:
        raise ExpressionError("Numerical magnitude limit exceeded.")

    return result


def _validate_variables(variables, max_magnitude=MAX_MAGNITUDE):
    if not isinstance(variables, dict):
        raise ExpressionError("Variables must be supplied as a dictionary.")

    if len(variables) > MAX_VARIABLES:
        raise ExpressionError("Variable count limit exceeded.")

    checked = {}

    for name, value in variables.items():
        if (
            not isinstance(name, str)
            or not name.isidentifier()
            or name.startswith("_")
            or name in CONSTANTS
        ):
            raise ExpressionError(f"Invalid variable name: {name!r}")

        checked[name] = _checked_number(value, max_magnitude)

    return checked


def _evaluate(node, variables, depth=0, max_magnitude=MAX_MAGNITUDE):
    if depth > MAX_EVALUATION_DEPTH:
        raise ExpressionError("Expression nesting limit exceeded.")

    if isinstance(node, ast.Constant):
        if isinstance(node.value, bool):
            raise ExpressionError("Boolean constants are not permitted.")
        return _checked_number(node.value, max_magnitude)

    if isinstance(node, ast.Name):
        if node.id in CONSTANTS:
            return CONSTANTS[node.id]
        if node.id not in variables:
            raise ExpressionError(f"Undefined variable: {node.id}")
        return variables[node.id]

    if isinstance(node, ast.BinOp):
        operation = BINARY_OPERATORS.get(type(node.op))
        if operation is None:
            raise ExpressionError("Operator is not permitted.")

        left = _evaluate(node.left, variables, depth + 1, max_magnitude)
        right = _evaluate(node.right, variables, depth + 1, max_magnitude)

        if isinstance(node.op, ast.Pow):
            if abs(right) > MAX_EXPONENT_MAGNITUDE:
                raise ExpressionError("Exponent magnitude limit exceeded.")

        try:
            return _checked_number(operation(left, right), max_magnitude)
        except ZeroDivisionError:
            raise ExpressionError("Division by zero.") from None
        except (OverflowError, ValueError):
            raise ExpressionError("Invalid numerical operation.") from None

    if isinstance(node, ast.UnaryOp):
        operation = UNARY_OPERATORS.get(type(node.op))
        if operation is None:
            raise ExpressionError("Unary operator is not permitted.")
        value = _evaluate(node.operand, variables, depth + 1, max_magnitude)
        return _checked_number(operation(value), max_magnitude)

    if isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name):
            raise ExpressionError("Only named mathematical functions are allowed.")

        if node.keywords:
            raise ExpressionError("Keyword arguments are not permitted.")

        function_name = node.func.id
        specification = FUNCTIONS.get(function_name)

        if specification is None:
            raise ExpressionError(f"Function not permitted: {function_name}")

        function, minimum, maximum = specification

        if not minimum <= len(node.args) <= maximum:
            raise ExpressionError(
                f"Invalid argument count for {function_name}."
            )

        arguments = [
            _evaluate(argument, variables, depth + 1, max_magnitude)
            for argument in node.args
        ]

        if function_name == "sqrt" and arguments[0] < 0:
            raise ExpressionError("Square root requires a non-negative input.")

        if function_name == "log" and arguments[0] <= 0:
            raise ExpressionError("Logarithm requires a positive input.")

        if function_name == "exp" and abs(arguments[0]) > 50:
            raise ExpressionError("Exponential input limit exceeded.")

        try:
            return _checked_number(function(*arguments), max_magnitude)
        except (ValueError, OverflowError, ZeroDivisionError):
            raise ExpressionError(
                f"Invalid mathematical operation: {function_name}"
            ) from None

    raise ExpressionError(
        f"Expression element not permitted: {type(node).__name__}"
    )


def _evaluate_expression_with_limit(
    expression, variables=None, max_magnitude=MAX_MAGNITUDE
):
    if (
        isinstance(max_magnitude, bool)
        or not isinstance(max_magnitude, (int, float))
        or not math.isfinite(max_magnitude)
        or max_magnitude <= 0
    ):
        raise ExpressionError("Invalid numerical magnitude limit.")

    if not isinstance(expression, str):
        raise ExpressionError("Expression must be a string.")

    expression = expression.strip()
    if not expression:
        raise ExpressionError("Expression cannot be empty.")

    if len(expression) > MAX_EXPRESSION_LENGTH:
        raise ExpressionError("Expression length limit exceeded.")

    checked_variables = _validate_variables(
        {} if variables is None else variables,
        max_magnitude,
    )

    try:
        tree = ast.parse(expression, mode="eval")
    except (SyntaxError, ValueError, RecursionError):
        raise ExpressionError("Expression syntax is invalid.") from None

    if sum(1 for _ in ast.walk(tree)) > MAX_AST_NODES:
        raise ExpressionError("Expression complexity limit exceeded.")

    return _evaluate(
        tree.body,
        checked_variables,
        max_magnitude=max_magnitude,
    )


def _evaluate_mat003(expression, variables=None):
    """Internal MAT-003 evaluation using the MAT-002 magnitude ceiling."""
    from .dimensions import MAX_MAGNITUDE as MAT002_MAX_MAGNITUDE

    return _evaluate_expression_with_limit(
        expression,
        variables,
        MAT002_MAX_MAGNITUDE,
    )


def evaluate_expression(expression, variables=None):
    """Evaluate an expression using the original MAT-001 limits."""
    return _evaluate_expression_with_limit(
        expression,
        variables,
        MAX_MAGNITUDE,
    )
