import unittest
from dataclasses import replace
from unittest.mock import patch

from mathematics.dimensional_analysis import analyze_model_dimensions
from mathematics.model_evaluator import (
    ModelEvaluationError,
    evaluate_model,
)
from mathematics.model_schema import validate_model_definition


def make_model(inputs=None, outputs=None):
    return {
        "id": "mat003.test",
        "version": "0.1.0",
        "description": "MAT-003 evaluator test model.",
        "inputs": inputs if inputs is not None else [
            {"id": "distance", "unit": "km", "required": True}
        ],
        "outputs": outputs if outputs is not None else [
            {"id": "distance_m", "expression": "distance", "unit": "m"}
        ],
    }


class ModelEvaluatorTests(unittest.TestCase):

    def test_basic_evaluation(self):
        result = evaluate_model(make_model(), {"distance": 2})
        self.assertEqual(result.outputs[0].si_value, 2000.0)
        self.assertEqual(result.outputs[0].presentation_value, 2000.0)

    def test_input_provenance(self):
        result = evaluate_model(make_model(), {"distance": 2})
        record = result.inputs[0]
        self.assertEqual(record.source_value, 2.0)
        self.assertEqual(record.source_unit, "km")
        self.assertEqual(record.origin, "supplied")

    def test_normalized_input_is_si(self):
        result = evaluate_model(make_model(), {"distance": 2})
        self.assertEqual(dict(result.normalized_inputs)["distance"], 2000.0)

    def test_missing_required_input_rejected(self):
        with self.assertRaises(ModelEvaluationError) as context:
            evaluate_model(make_model(), {})
        self.assertEqual(context.exception.stage, "input_validation")

    def test_unknown_input_rejected(self):
        with self.assertRaises(ModelEvaluationError) as context:
            evaluate_model(make_model(), {"distance": 2, "extra": 1})
        self.assertEqual(context.exception.stage, "input_validation")

    def test_non_object_inputs_rejected(self):
        for invalid in ([], (), "distance", 0):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ModelEvaluationError) as context:
                    evaluate_model(make_model(), invalid)
                self.assertEqual(context.exception.stage, "input_validation")

    def test_none_inputs_means_empty_object(self):
        with self.assertRaises(ModelEvaluationError):
            evaluate_model(make_model(), None)

    def test_optional_default_is_used(self):
        model = make_model(
            inputs=[
                {
                    "id": "distance",
                    "unit": "m",
                    "required": False,
                    "default": 12,
                }
            ],
            outputs=[
                {"id": "result", "expression": "distance", "unit": "m"}
            ],
        )
        result = evaluate_model(model)
        self.assertEqual(result.outputs[0].si_value, 12.0)
        self.assertEqual(result.inputs[0].origin, "default")
        self.assertIsNone(result.inputs[0].supplied_value)

    def test_supplied_value_overrides_default(self):
        model = make_model(
            inputs=[
                {
                    "id": "distance",
                    "unit": "m",
                    "required": False,
                    "default": 12,
                }
            ],
            outputs=[
                {"id": "result", "expression": "distance", "unit": "m"}
            ],
        )
        result = evaluate_model(model, {"distance": 20})
        self.assertEqual(result.outputs[0].si_value, 20.0)
        self.assertEqual(result.inputs[0].origin, "supplied")

    def test_unused_optional_without_default_can_be_omitted(self):
        model = make_model(
            inputs=[
                {"id": "distance", "unit": "m", "required": True},
                {"id": "unused", "unit": "s", "required": False},
            ],
            outputs=[
                {"id": "result", "expression": "distance", "unit": "m"}
            ],
        )
        result = evaluate_model(model, {"distance": 5})
        self.assertEqual(result.outputs[0].si_value, 5.0)
        self.assertEqual(result.inputs[1].origin, "omitted_unused")

    def test_referenced_optional_without_default_rejected(self):
        model = make_model(
            inputs=[
                {"id": "distance", "unit": "m", "required": False}
            ],
            outputs=[
                {"id": "result", "expression": "distance", "unit": "m"}
            ],
        )
        with self.assertRaises(ModelEvaluationError) as context:
            evaluate_model(model)
        self.assertEqual(context.exception.stage, "input_validation")

    def test_minimum_boundary_inclusive(self):
        model = make_model(
            inputs=[
                {
                    "id": "distance",
                    "unit": "m",
                    "required": True,
                    "minimum": 5,
                }
            ],
            outputs=[
                {"id": "result", "expression": "distance", "unit": "m"}
            ],
        )
        result = evaluate_model(model, {"distance": 5})
        self.assertEqual(result.outputs[0].si_value, 5.0)

    def test_value_below_minimum_rejected(self):
        model = make_model(
            inputs=[
                {
                    "id": "distance",
                    "unit": "m",
                    "required": True,
                    "minimum": 5,
                }
            ],
            outputs=[
                {"id": "result", "expression": "distance", "unit": "m"}
            ],
        )
        with self.assertRaises(ModelEvaluationError):
            evaluate_model(model, {"distance": 4})

    def test_maximum_boundary_inclusive(self):
        model = make_model(
            inputs=[
                {
                    "id": "distance",
                    "unit": "m",
                    "required": True,
                    "maximum": 10,
                }
            ],
            outputs=[
                {"id": "result", "expression": "distance", "unit": "m"}
            ],
        )
        result = evaluate_model(model, {"distance": 10})
        self.assertEqual(result.outputs[0].si_value, 10.0)

    def test_value_above_maximum_rejected(self):
        model = make_model(
            inputs=[
                {
                    "id": "distance",
                    "unit": "m",
                    "required": True,
                    "maximum": 10,
                }
            ],
            outputs=[
                {"id": "result", "expression": "distance", "unit": "m"}
            ],
        )
        with self.assertRaises(ModelEvaluationError):
            evaluate_model(model, {"distance": 11})

    def test_dimension_mismatch_rejected_before_execution(self):
        model = make_model(
            outputs=[
                {"id": "result", "expression": "distance + 1", "unit": "m"}
            ]
        )
        with self.assertRaises(ModelEvaluationError) as context:
            evaluate_model(model, {"distance": 2})
        self.assertEqual(context.exception.stage, "dimensional_analysis")

    def test_unsafe_expression_rejected(self):
        model = make_model(
            outputs=[
                {
                    "id": "result",
                    "expression": "__import__('os')",
                    "unit": "m",
                }
            ]
        )
        with self.assertRaises(ModelEvaluationError) as context:
            evaluate_model(model, {"distance": 2})
        self.assertEqual(context.exception.stage, "dimensional_analysis")

    def test_output_unit_conversion(self):
        model = make_model(
            inputs=[
                {"id": "distance", "unit": "km", "required": True}
            ],
            outputs=[
                {"id": "result", "expression": "distance", "unit": "km"}
            ],
        )
        result = evaluate_model(model, {"distance": 2})
        self.assertEqual(result.outputs[0].si_value, 2000.0)
        self.assertEqual(result.outputs[0].presentation_value, 2.0)

    def test_multiple_outputs(self):
        model = make_model(
            inputs=[
                {"id": "distance", "unit": "m", "required": True}
            ],
            outputs=[
                {"id": "first", "expression": "distance", "unit": "m"},
                {"id": "second", "expression": "distance * 2", "unit": "m"},
            ],
        )
        result = evaluate_model(model, {"distance": 5})
        self.assertEqual(len(result.outputs), 2)
        self.assertEqual(result.outputs[0].si_value, 5.0)
        self.assertEqual(result.outputs[1].si_value, 10.0)

    def test_numerical_overflow_rejected(self):
        model = make_model(
            inputs=[
                {"id": "scalar", "unit": "1", "required": True}
            ],
            outputs=[
                {"id": "result", "expression": "scalar ** 8", "unit": "1"}
            ],
        )
        with self.assertRaises(ModelEvaluationError) as context:
            evaluate_model(model, {"scalar": 1000})
        self.assertEqual(context.exception.stage, "numerical_evaluation")

    def test_result_has_provenance(self):
        result = evaluate_model(make_model(), {"distance": 2})
        self.assertEqual(result.validation_status, "passed")
        self.assertEqual(result.evaluation_status, "success")
        self.assertEqual(len(result.definition_sha256), 64)
        self.assertTrue(result.run_id)
        self.assertTrue(result.timestamp_utc)

    def test_repeated_evaluations_have_same_numeric_result(self):
        first = evaluate_model(make_model(), {"distance": 2})
        second = evaluate_model(make_model(), {"distance": 2})
        self.assertEqual(first.outputs, second.outputs)
        self.assertEqual(first.definition_sha256, second.definition_sha256)
        self.assertNotEqual(first.run_id, second.run_id)

    def test_supplied_definition_is_not_mutated(self):
        model = make_model()
        original = repr(model)
        evaluate_model(model, {"distance": 2})
        self.assertEqual(repr(model), original)


    def test_validated_model_definition_is_accepted(self):
        validated = validate_model_definition(make_model())
        result = evaluate_model(validated, {"distance": 2})
        self.assertEqual(result.outputs[0].si_value, 2000.0)

    def test_tampered_model_field_is_rejected(self):
        validated = validate_model_definition(make_model())
        tampered = replace(validated, description="Tampered description.")

        with self.assertRaises(ModelEvaluationError) as context:
            evaluate_model(tampered, {"distance": 2})

        self.assertEqual(context.exception.stage, "schema_validation")

    def test_tampered_digest_is_rejected(self):
        validated = validate_model_definition(make_model())
        tampered = replace(validated, definition_sha256="0" * 64)

        with self.assertRaises(ModelEvaluationError) as context:
            evaluate_model(tampered, {"distance": 2})

        self.assertEqual(context.exception.stage, "schema_validation")

    def test_tampered_canonical_source_is_rejected(self):
        validated = validate_model_definition(make_model())
        altered_source = validated.canonical_definition_json.replace(
            "MAT-003 evaluator test model.",
            "Altered canonical source.",
        )
        tampered = replace(
            validated,
            canonical_definition_json=altered_source,
        )

        with self.assertRaises(ModelEvaluationError) as context:
            evaluate_model(tampered, {"distance": 2})

        self.assertEqual(context.exception.stage, "schema_validation")

    def test_dimensional_analysis_runs_once(self):
        with patch(
            "mathematics.model_evaluator.analyze_model_dimensions",
            wraps=analyze_model_dimensions,
        ) as analysis:
            evaluate_model(make_model(), {"distance": 2})

        analysis.assert_called_once()


if __name__ == "__main__":
    unittest.main()
