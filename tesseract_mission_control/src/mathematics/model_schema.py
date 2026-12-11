"""MAT-003 model-definition schema validation.

This module validates declarative model definitions only.
It never evaluates mathematical expressions or executes user code.
"""

from dataclasses import dataclass
import hashlib
import json
import keyword
import math
import re

from .dimensions import DimensionError, MAX_MAGNITUDE, Quantity, get_unit
from .expression import CONSTANTS, FUNCTIONS, MAX_EXPRESSION_LENGTH


MAX_DEFINITION_BYTES = 65_536
MAX_INPUTS = 32
MAX_OUTPUTS = 16
MAX_METADATA_ENTRIES = 16

_MODEL_ID = re.compile(r"[A-Za-z][A-Za-z0-9._-]*\Z")
_VARIABLE_ID = re.compile(r"[A-Za-z][A-Za-z0-9_]*\Z")

_TOP_FIELDS = {"id", "version", "description", "inputs", "outputs", "metadata"}
_INPUT_REQUIRED = {"id", "unit", "required"}
_INPUT_OPTIONAL = {"minimum", "maximum", "default"}
_OUTPUT_FIELDS = {"id", "expression", "unit"}


class ModelDefinitionError(ValueError):
    """Raised when a MAT-003 model definition is invalid."""


@dataclass(frozen=True)
class InputDefinition:
    identifier: str
    unit: str
    required: bool
    minimum: float | None = None
    maximum: float | None = None
    default: float | None = None


@dataclass(frozen=True)
class OutputDefinition:
    identifier: str
    expression: str
    unit: str


@dataclass(frozen=True)
class ModelDefinition:
    model_id: str
    version: str
    description: str
    inputs: tuple
    outputs: tuple
    metadata: tuple
    definition_sha256: str
    canonical_definition_json: str = ""


def _finite_number(value, field):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ModelDefinitionError(f"{field} must be a real number.")

    try:
        number = float(value)
    except (OverflowError, ValueError):
        raise ModelDefinitionError(
            f"{field} cannot be represented safely."
        ) from None

    if not math.isfinite(number):
        raise ModelDefinitionError(f"{field} must be finite.")

    if abs(number) > MAX_MAGNITUDE:
        raise ModelDefinitionError(
            f"{field} exceeds the MAT-002 magnitude limit."
        )

    return number



def _validate_unit_value(value, unit, field):
    """Check both source and SI-normalized magnitude using MAT-002."""
    try:
        Quantity.from_value(value, unit)
    except DimensionError as exc:
        raise ModelDefinitionError(
            f"{field} is invalid after unit normalization: {exc}"
        ) from None


def _validate_variable_id(value, field):
    if (
        not isinstance(value, str)
        or len(value) > 64
        or not _VARIABLE_ID.fullmatch(value)
        or keyword.iskeyword(value)
        or value in CONSTANTS
        or value in FUNCTIONS
    ):
        raise ModelDefinitionError(f"Invalid {field}: {value!r}")

    return value


def _validate_model_id(value):
    if (
        not isinstance(value, str)
        or len(value) > 128
        or not _MODEL_ID.fullmatch(value)
    ):
        raise ModelDefinitionError("Invalid model id.")

    return value


def _validate_metadata(metadata):
    if not isinstance(metadata, dict):
        raise ModelDefinitionError("Metadata must be an object.")

    if len(metadata) > MAX_METADATA_ENTRIES:
        raise ModelDefinitionError("Metadata entry limit exceeded.")

    checked = []

    for key, value in metadata.items():
        if not isinstance(key, str) or not key or len(key) > 64:
            raise ModelDefinitionError("Invalid metadata key.")

        if isinstance(value, str):
            if len(value) > 256:
                raise ModelDefinitionError(
                    f"Metadata string too long: {key}"
                )
        elif value is None or isinstance(value, bool):
            pass
        elif isinstance(value, (int, float)):
            _finite_number(value, f"metadata[{key!r}]")
        else:
            raise ModelDefinitionError(
                f"Metadata value for {key!r} must be a JSON scalar."
            )

        checked.append((key, value))

    return tuple(sorted(checked))


def validate_model_definition(definition):
    """Validate and normalize a JSON-compatible model definition.

    Returns an immutable ModelDefinition.
    Does not mutate the supplied object or evaluate expressions.
    """

    if not isinstance(definition, dict):
        raise ModelDefinitionError("Model definition must be an object.")

    unknown = set(definition) - _TOP_FIELDS
    missing = {"id", "version", "description", "inputs", "outputs"} - set(
        definition
    )

    if unknown:
        raise ModelDefinitionError(
            f"Unknown top-level fields: {sorted(map(str, unknown))}"
        )

    if missing:
        raise ModelDefinitionError(
            f"Missing top-level fields: {sorted(missing)}"
        )

    try:
        canonical = json.dumps(
            definition,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        )
        encoded = canonical.encode("utf-8")
    except (TypeError, ValueError, UnicodeError, RecursionError):
        raise ModelDefinitionError(
            "Definition is not valid canonical JSON."
        ) from None

    if len(encoded) > MAX_DEFINITION_BYTES:
        raise ModelDefinitionError("Model definition size limit exceeded.")

    model_id = _validate_model_id(definition["id"])

    version = definition["version"]
    if not isinstance(version, str) or not version or len(version) > 32:
        raise ModelDefinitionError("Invalid model version.")

    description = definition["description"]
    if not isinstance(description, str) or len(description) > 512:
        raise ModelDefinitionError("Invalid model description.")

    raw_inputs = definition["inputs"]
    if not isinstance(raw_inputs, list) or len(raw_inputs) > MAX_INPUTS:
        raise ModelDefinitionError("Invalid input collection or input limit.")

    raw_outputs = definition["outputs"]
    if (
        not isinstance(raw_outputs, list)
        or not 1 <= len(raw_outputs) <= MAX_OUTPUTS
    ):
        raise ModelDefinitionError(
            "Output collection must contain between 1 and 16 outputs."
        )

    inputs = []
    input_ids = set()

    for index, item in enumerate(raw_inputs):
        field = f"inputs[{index}]"

        if not isinstance(item, dict):
            raise ModelDefinitionError(f"{field} must be an object.")

        unknown_fields = set(item) - (_INPUT_REQUIRED | _INPUT_OPTIONAL)
        missing_fields = _INPUT_REQUIRED - set(item)

        if unknown_fields:
            raise ModelDefinitionError(
                f"Unknown fields in {field}: {sorted(map(str, unknown_fields))}"
            )
        if missing_fields:
            raise ModelDefinitionError(
                f"Missing fields in {field}: {sorted(missing_fields)}"
            )

        identifier = _validate_variable_id(item["id"], f"{field}.id")

        if identifier in input_ids:
            raise ModelDefinitionError(
                f"Duplicate input identifier: {identifier}"
            )
        input_ids.add(identifier)

        required = item["required"]
        if type(required) is not bool:
            raise ModelDefinitionError(
                f"{field}.required must be a Boolean."
            )

        unit = item["unit"]
        try:
            get_unit(unit)
        except DimensionError:
            raise ModelDefinitionError(
                f"Unsupported unit in {field}: {unit!r}"
            ) from None

        minimum = (
            _finite_number(item["minimum"], f"{field}.minimum")
            if "minimum" in item else None
        )
        maximum = (
            _finite_number(item["maximum"], f"{field}.maximum")
            if "maximum" in item else None
        )
        default = (
            _finite_number(item["default"], f"{field}.default")
            if "default" in item else None
        )

        for field_name, field_value in (
            ("minimum", minimum),
            ("maximum", maximum),
            ("default", default),
        ):
            if field_value is not None:
                _validate_unit_value(
                    field_value, unit, f"{field}.{field_name}"
                )

        if minimum is not None and maximum is not None:
            if minimum > maximum:
                raise ModelDefinitionError(
                    f"{field}.minimum exceeds maximum."
                )

        if required and "default" in item:
            raise ModelDefinitionError(
                f"{field}: required inputs cannot declare defaults."
            )

        if default is not None:
            if minimum is not None and default < minimum:
                raise ModelDefinitionError(
                    f"{field}.default is below minimum."
                )
            if maximum is not None and default > maximum:
                raise ModelDefinitionError(
                    f"{field}.default is above maximum."
                )

        inputs.append(
            InputDefinition(
                identifier=identifier,
                unit=unit,
                required=required,
                minimum=minimum,
                maximum=maximum,
                default=default,
            )
        )

    outputs = []
    output_ids = set()

    for index, item in enumerate(raw_outputs):
        field = f"outputs[{index}]"

        if not isinstance(item, dict):
            raise ModelDefinitionError(f"{field} must be an object.")

        unknown_fields = set(item) - _OUTPUT_FIELDS
        missing_fields = _OUTPUT_FIELDS - set(item)

        if unknown_fields:
            raise ModelDefinitionError(
                f"Unknown fields in {field}: {sorted(map(str, unknown_fields))}"
            )
        if missing_fields:
            raise ModelDefinitionError(
                f"Missing fields in {field}: {sorted(missing_fields)}"
            )

        identifier = _validate_variable_id(item["id"], f"{field}.id")

        if identifier in output_ids:
            raise ModelDefinitionError(
                f"Duplicate output identifier: {identifier}"
            )
        output_ids.add(identifier)

        expression = item["expression"]
        if (
            not isinstance(expression, str)
            or not expression.strip()
            or len(expression) > MAX_EXPRESSION_LENGTH
        ):
            raise ModelDefinitionError(
                f"Invalid expression in {field}."
            )

        unit = item["unit"]
        try:
            get_unit(unit)
        except DimensionError:
            raise ModelDefinitionError(
                f"Unsupported unit in {field}: {unit!r}"
            ) from None

        outputs.append(
            OutputDefinition(
                identifier=identifier,
                expression=expression,
                unit=unit,
            )
        )

    collisions = input_ids & output_ids
    if collisions:
        raise ModelDefinitionError(
            f"Input/output identifier collision: {sorted(collisions)}"
        )

    metadata = _validate_metadata(definition.get("metadata", {}))

    digest = hashlib.sha256(encoded).hexdigest()

    return ModelDefinition(
        model_id=model_id,
        version=version,
        description=description,
        inputs=tuple(inputs),
        outputs=tuple(outputs),
        metadata=metadata,
        definition_sha256=digest,
        canonical_definition_json=canonical,
    )


def revalidate_model_definition(model):
    """Verify a ModelDefinition against its retained canonical source."""
    if not isinstance(model, ModelDefinition):
        raise ModelDefinitionError("Expected a ModelDefinition.")

    source = model.canonical_definition_json
    if not isinstance(source, str) or not source:
        raise ModelDefinitionError(
            "ModelDefinition is missing its canonical source."
        )

    try:
        raw = json.loads(source)
        validated = validate_model_definition(raw)
    except ModelDefinitionError:
        raise
    except (TypeError, ValueError, RecursionError):
        raise ModelDefinitionError(
            "ModelDefinition canonical source is invalid."
        ) from None

    if validated != model:
        raise ModelDefinitionError(
            "ModelDefinition does not match its canonical source."
        )

    return validated
