"""MAT-003 static dimensional analysis.

Inspects the restricted MAT-001 expression language without executing it.
"""

import ast
import math
from dataclasses import dataclass

from .dimensions import (
    ANGLE,
    DIMENSIONLESS,
    MAX_DIMENSION_EXPONENT,
    MAX_MAGNITUDE,
    MAX_POWER,
    get_unit,
)
from .expression import (
    CONSTANTS,
    FUNCTIONS,
    MAX_AST_NODES,
    MAX_EVALUATION_DEPTH,
    MAX_EXPRESSION_LENGTH,
)
from .model_schema import ModelDefinition


MAX_AGGREGATE_AST_NODES = 1024


class DimensionalAnalysisError(ValueError):
    """Raised when an expression fails static dimensional analysis."""


@dataclass(frozen=True)
class DimensionalAnalysisResult:
    model_id: str
    model_version: str
    output_dimensions: tuple
    referenced_inputs: tuple
    aggregate_ast_nodes: int


def _checked_literal(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise DimensionalAnalysisError(
            "Only real numeric constants are permitted."
        )

    try:
        number = float(value)
    except (OverflowError, ValueError):
        raise DimensionalAnalysisError(
            "Numeric constant cannot be represented safely."
        ) from None

    if not math.isfinite(number) or abs(number) > MAX_MAGNITUDE:
        raise DimensionalAnalysisError(
            "Numeric constant exceeds MAT-003 magnitude limits."
        )

    return number


def _integer_constant(node):
    """Return a statically identifiable signed integer literal."""
    if isinstance(node, ast.Constant):
        value = _checked_literal(node.value)
    elif isinstance(node, ast.UnaryOp) and type(node.op) in (
        ast.UAdd,
        ast.USub,
    ):
        value = _integer_constant(node.operand)
        if isinstance(node.op, ast.USub):
            value = -value
    else:
        raise DimensionalAnalysisError(
            "A dimensioned base requires a literal integer exponent."
        )

    if not float(value).is_integer():
        raise DimensionalAnalysisError(
            "A dimensioned base requires an integer exponent."
        )

    integer = int(value)

    if abs(integer) > MAX_POWER:
        raise DimensionalAnalysisError(
            "Integer exponent exceeds the MAT-002 power limit."
        )

    return integer


def _checked_dimensions(dimensions):
    if any(
        type(power) is not int
        or abs(power) > MAX_DIMENSION_EXPONENT
        for power in dimensions
    ):
        raise DimensionalAnalysisError(
            "MAT-002 dimension exponent limit exceeded."
        )

    return tuple(dimensions)


def _parse_expression(expression):
    if not isinstance(expression, str):
        raise DimensionalAnalysisError("Expression must be a string.")

    expression = expression.strip()

    if not expression:
        raise DimensionalAnalysisError("Expression cannot be empty.")

    if len(expression) > MAX_EXPRESSION_LENGTH:
        raise DimensionalAnalysisError(
            "MAT-001 expression length limit exceeded."
        )

    try:
        tree = ast.parse(expression, mode="eval")
    except (SyntaxError, ValueError, RecursionError):
        raise DimensionalAnalysisError(
            "Expression syntax is invalid."
        ) from None

    node_count = sum(1 for _ in ast.walk(tree))

    if node_count > MAX_AST_NODES:
        raise DimensionalAnalysisError(
            "MAT-001 expression complexity limit exceeded."
        )

    return tree, node_count


def _analyze_node(node, variables, referenced, depth=0):
    if depth > MAX_EVALUATION_DEPTH:
        raise DimensionalAnalysisError(
            "Expression nesting limit exceeded."
        )

    if isinstance(node, ast.Constant):
        _checked_literal(node.value)
        return DIMENSIONLESS

    if isinstance(node, ast.Name):
        if node.id in CONSTANTS:
            return DIMENSIONLESS

        if node.id not in variables:
            raise DimensionalAnalysisError(
                f"Undeclared or unsupported variable: {node.id}"
            )

        referenced.add(node.id)
        return variables[node.id]

    if isinstance(node, ast.BinOp):
        left = _analyze_node(
            node.left, variables, referenced, depth + 1
        )
        right = _analyze_node(
            node.right, variables, referenced, depth + 1
        )

        if isinstance(node.op, (ast.Add, ast.Sub)):
            if left != right:
                raise DimensionalAnalysisError(
                    "Addition and subtraction require identical dimensions."
                )
            return left

        if isinstance(node.op, ast.Mult):
            return _checked_dimensions(
                tuple(a + b for a, b in zip(left, right))
            )

        if isinstance(node.op, ast.Div):
            return _checked_dimensions(
                tuple(a - b for a, b in zip(left, right))
            )

        if isinstance(node.op, ast.Pow):
            if right != DIMENSIONLESS:
                raise DimensionalAnalysisError(
                    "Exponent expressions must be dimensionless."
                )

            if left == DIMENSIONLESS:
                # MAT-001 enforces numerical exponent limits at runtime.
                return DIMENSIONLESS

            exponent = _integer_constant(node.right)

            return _checked_dimensions(
                tuple(power * exponent for power in left)
            )

        raise DimensionalAnalysisError("Operator is not permitted.")

    if isinstance(node, ast.UnaryOp):
        if not isinstance(node.op, (ast.UAdd, ast.USub)):
            raise DimensionalAnalysisError(
                "Unary operator is not permitted."
            )

        return _analyze_node(
            node.operand, variables, referenced, depth + 1
        )

    if isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name):
            raise DimensionalAnalysisError(
                "Only named mathematical functions are permitted."
            )

        if node.keywords:
            raise DimensionalAnalysisError(
                "Keyword arguments are not permitted."
            )

        function_name = node.func.id
        specification = FUNCTIONS.get(function_name)

        if specification is None:
            raise DimensionalAnalysisError(
                f"Function not permitted: {function_name}"
            )

        _, minimum, maximum = specification

        if not minimum <= len(node.args) <= maximum:
            raise DimensionalAnalysisError(
                f"Invalid argument count for {function_name}."
            )

        argument_dimensions = [
            _analyze_node(argument, variables, referenced, depth + 1)
            for argument in node.args
        ]

        if function_name in ("sin", "cos", "tan"):
            if argument_dimensions[0] not in (
                DIMENSIONLESS,
                ANGLE,
            ):
                raise DimensionalAnalysisError(
                    f"{function_name} requires dimensionless or angle input."
                )
            return DIMENSIONLESS

        if function_name in ("exp", "log"):
            if argument_dimensions[0] != DIMENSIONLESS:
                raise DimensionalAnalysisError(
                    f"{function_name} requires dimensionless input."
                )
            return DIMENSIONLESS

        if function_name == "sqrt":
            dimensions = argument_dimensions[0]

            if any(power % 2 != 0 for power in dimensions):
                raise DimensionalAnalysisError(
                    "Square root requires even dimension exponents."
                )

            return tuple(power // 2 for power in dimensions)

        if function_name == "abs":
            return argument_dimensions[0]

        if function_name in ("min", "max"):
            first = argument_dimensions[0]

            if any(dimensions != first for dimensions in argument_dimensions):
                raise DimensionalAnalysisError(
                    f"{function_name} requires identical argument dimensions."
                )

            return first

        raise DimensionalAnalysisError(
            f"Unsupported function: {function_name}"
        )

    raise DimensionalAnalysisError(
        f"Expression element not permitted: {type(node).__name__}"
    )


def analyze_model_dimensions(model):
    """Analyze all outputs of a validated MAT-003 model.

    Returns inferred output dimensions and referenced input identifiers.
    Does not evaluate expressions or modify the model.
    """

    if not isinstance(model, ModelDefinition):
        raise DimensionalAnalysisError(
            "A validated ModelDefinition is required."
        )

    variables = {}

    for item in model.inputs:
        variables[item.identifier] = get_unit(item.unit).dimensions

    referenced = set()
    output_dimensions = []
    aggregate_nodes = 0

    for output in model.outputs:
        tree, node_count = _parse_expression(output.expression)
        aggregate_nodes += node_count

        if aggregate_nodes > MAX_AGGREGATE_AST_NODES:
            raise DimensionalAnalysisError(
                "Aggregate expression node limit exceeded."
            )

        inferred = _analyze_node(
            tree.body, variables, referenced
        )

        declared = get_unit(output.unit).dimensions

        if inferred != declared:
            raise DimensionalAnalysisError(
                f"Output {output.identifier!r} dimension mismatch: "
                f"inferred {inferred}, declared {declared}."
            )

        output_dimensions.append((output.identifier, inferred))

    return DimensionalAnalysisResult(
        model_id=model.model_id,
        model_version=model.version,
        output_dimensions=tuple(output_dimensions),
        referenced_inputs=tuple(sorted(referenced)),
        aggregate_ast_nodes=aggregate_nodes,
    )
