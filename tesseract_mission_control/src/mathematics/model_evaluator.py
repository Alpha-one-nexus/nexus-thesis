"""MAT-003 deterministic mathematical model evaluator.

Coordinates schema validation, input normalization, static dimensional
analysis, bounded numerical evaluation, and output provenance.

No arbitrary code, filesystem, network, shell, or external execution.
"""

from dataclasses import dataclass
from datetime import datetime, timezone
import uuid

from .dimensions import DimensionError, Quantity, get_unit
from .dimensional_analysis import (
    DimensionalAnalysisError,
    analyze_model_dimensions,
)
from .expression import ExpressionError, _evaluate_mat003
from .model_schema import (
    ModelDefinition,
    ModelDefinitionError,
    revalidate_model_definition,
    validate_model_definition,
)


MAT003_IMPLEMENTATION_VERSION = "0.1.0"


class ModelEvaluationError(ValueError):
    """A failed evaluation with an identifiable processing stage."""

    def __init__(self, stage, reason):
        self.stage = stage
        self.reason = str(reason)
        super().__init__(f"{stage}: {self.reason}")


@dataclass(frozen=True)
class InputRecord:
    identifier: str
    supplied_value: float | None
    source_value: float | None
    source_unit: str
    normalized_si_value: float | None
    origin: str


@dataclass(frozen=True)
class OutputRecord:
    identifier: str
    expression: str
    si_value: float
    dimensions: tuple
    presentation_unit: str
    presentation_value: float


@dataclass(frozen=True)
class ModelEvaluationResult:
    model_id: str
    model_version: str
    definition_sha256: str
    inputs: tuple
    normalized_inputs: tuple
    inferred_dimensions: tuple
    outputs: tuple
    validation_status: str
    evaluation_status: str
    schema_version: str
    expression_engine_version: str
    dimensions_engine_version: str
    evaluator_version: str
    timestamp_utc: str
    run_id: str


def _resolve_inputs(model, supplied, analysis):
    if not isinstance(supplied, dict):
        raise ModelEvaluationError(
            "input_validation",
            "Inputs must be supplied as an object.",
        )

    declared = {item.identifier for item in model.inputs}
    unknown = set(supplied) - declared

    if unknown:
        raise ModelEvaluationError(
            "input_validation",
            f"Undeclared inputs supplied: {sorted(map(str, unknown))}",
        )

    referenced = set(analysis.referenced_inputs)

    records = []
    normalized = {}

    for definition in model.inputs:
        identifier = definition.identifier

        if identifier in supplied:
            original = supplied[identifier]
            origin = "supplied"
        elif definition.required:
            raise ModelEvaluationError(
                "input_validation",
                f"Required input omitted: {identifier}",
            )
        elif definition.default is not None:
            original = definition.default
            origin = "default"
        else:
            if identifier in referenced:
                raise ModelEvaluationError(
                    "input_validation",
                    f"Referenced optional input omitted: {identifier}",
                )

            records.append(
                InputRecord(
                    identifier=identifier,
                    supplied_value=None,
                    source_value=None,
                    source_unit=definition.unit,
                    normalized_si_value=None,
                    origin="omitted_unused",
                )
            )
            continue

        try:
            quantity = Quantity.from_value(
                original,
                definition.unit,
            )
        except (DimensionError, TypeError, ValueError, OverflowError) as exc:
            raise ModelEvaluationError(
                "input_validation",
                f"Invalid input {identifier}: {exc}",
            ) from None

        if (
            definition.minimum is not None
            and quantity.source_value < definition.minimum
        ):
            raise ModelEvaluationError(
                "input_validation",
                f"Input {identifier} is below its minimum.",
            )

        if (
            definition.maximum is not None
            and quantity.source_value > definition.maximum
        ):
            raise ModelEvaluationError(
                "input_validation",
                f"Input {identifier} exceeds its maximum.",
            )

        normalized[identifier] = quantity.si_value

        records.append(
            InputRecord(
                identifier=identifier,
                supplied_value=(
                    quantity.source_value if origin == "supplied" else None
                ),
                source_value=quantity.source_value,
                source_unit=definition.unit,
                normalized_si_value=quantity.si_value,
                origin=origin,
            )
        )

    return tuple(records), normalized


def evaluate_model(definition, inputs=None):
    """Validate and evaluate one declarative MAT-003 model.

    Each output expression is evaluated once. No partial result is
    returned as a successful evaluation.
    """

    # Stage 1: schema validation.
    try:
        if isinstance(definition, ModelDefinition):
            model = revalidate_model_definition(definition)
        else:
            model = validate_model_definition(definition)
    except ModelDefinitionError as exc:
        raise ModelEvaluationError(
            "schema_validation",
            exc,
        ) from None

    # Stage 2: static dimensional analysis.
    try:
        analysis = analyze_model_dimensions(model)
    except DimensionalAnalysisError as exc:
        raise ModelEvaluationError(
            "dimensional_analysis",
            exc,
        ) from None

    # Stage 3: input validation and unit normalization.
    input_records, normalized = _resolve_inputs(
        model,
        {} if inputs is None else inputs,
        analysis,
    )

    # Stage 4: bounded numerical evaluation and output construction.
    output_records = []

    dimensions_by_output = dict(analysis.output_dimensions)

    for output in model.outputs:
        try:
            value = _evaluate_mat003(
                output.expression,
                normalized,
            )

            dimensions = dimensions_by_output[output.identifier]

            quantity = Quantity(
                si_value=value,
                dimensions=dimensions,
            )

            presentation_value = quantity.to(output.unit)

            output_records.append(
                OutputRecord(
                    identifier=output.identifier,
                    expression=output.expression,
                    si_value=quantity.si_value,
                    dimensions=quantity.dimensions,
                    presentation_unit=output.unit,
                    presentation_value=presentation_value,
                )
            )

        except (ExpressionError, DimensionError, ArithmeticError,
                TypeError, ValueError, OverflowError) as exc:
            raise ModelEvaluationError(
                "numerical_evaluation",
                f"Output {output.identifier}: {exc}",
            ) from None

    # Stage 5: successful provenance record.
    return ModelEvaluationResult(
        model_id=model.model_id,
        model_version=model.version,
        definition_sha256=model.definition_sha256,
        inputs=input_records,
        normalized_inputs=tuple(sorted(normalized.items())),
        inferred_dimensions=analysis.output_dimensions,
        outputs=tuple(output_records),
        validation_status="passed",
        evaluation_status="success",
        schema_version="0.1.0",
        expression_engine_version="MAT-001",
        dimensions_engine_version="MAT-002",
        evaluator_version=MAT003_IMPLEMENTATION_VERSION,
        timestamp_utc=datetime.now(timezone.utc).isoformat(),
        run_id=str(uuid.uuid4()),
    )
