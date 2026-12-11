import copy
import hashlib
import json
import unittest

from src.mathematics.model_schema import (
    ModelDefinitionError,
    validate_model_definition,
)


def valid_model():
    return {
        "id": "constant_velocity",
        "version": "1.0.0",
        "description": "Calculate distance from velocity and time",
        "inputs": [
            {
                "id": "velocity",
                "unit": "m/s",
                "required": True,
                "minimum": 0,
                "maximum": 1000,
            },
            {
                "id": "duration",
                "unit": "s",
                "required": True,
                "minimum": 0,
                "maximum": 86400,
            },
        ],
        "outputs": [
            {
                "id": "distance",
                "expression": "velocity * duration",
                "unit": "m",
            }
        ],
    }


class ModelSchemaTests(unittest.TestCase):

    def test_valid_definition(self):
        model = validate_model_definition(valid_model())
        self.assertEqual(model.model_id, "constant_velocity")
        self.assertEqual(len(model.inputs), 2)
        self.assertEqual(len(model.outputs), 1)

    def test_digest_matches_canonical_json(self):
        definition = valid_model()
        expected = hashlib.sha256(
            json.dumps(
                definition,
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=False,
                allow_nan=False,
            ).encode("utf-8")
        ).hexdigest()
        self.assertEqual(
            validate_model_definition(definition).definition_sha256,
            expected,
        )

    def test_input_definition_is_immutable(self):
        definition = valid_model()
        original = copy.deepcopy(definition)
        validate_model_definition(definition)
        self.assertEqual(definition, original)

    def test_unknown_top_level_field_rejected(self):
        model = valid_model()
        model["execute"] = True
        with self.assertRaises(ModelDefinitionError):
            validate_model_definition(model)

    def test_missing_top_level_field_rejected(self):
        model = valid_model()
        del model["version"]
        with self.assertRaises(ModelDefinitionError):
            validate_model_definition(model)

    def test_non_object_rejected(self):
        with self.assertRaises(ModelDefinitionError):
            validate_model_definition([])

    def test_invalid_model_id_rejected(self):
        model = valid_model()
        model["id"] = "../unsafe"
        with self.assertRaises(ModelDefinitionError):
            validate_model_definition(model)

    def test_invalid_version_rejected(self):
        model = valid_model()
        model["version"] = ""
        with self.assertRaises(ModelDefinitionError):
            validate_model_definition(model)

    def test_invalid_description_rejected(self):
        model = valid_model()
        model["description"] = "x" * 513
        with self.assertRaises(ModelDefinitionError):
            validate_model_definition(model)

    def test_unknown_input_field_rejected(self):
        model = valid_model()
        model["inputs"][0]["shell"] = "no"
        with self.assertRaises(ModelDefinitionError):
            validate_model_definition(model)

    def test_missing_input_field_rejected(self):
        model = valid_model()
        del model["inputs"][0]["required"]
        with self.assertRaises(ModelDefinitionError):
            validate_model_definition(model)

    def test_invalid_input_identifier_rejected(self):
        for name in ("_private", "pi", "sin", "class", "bad-name"):
            model = valid_model()
            model["inputs"][0]["id"] = name
            with self.subTest(name=name):
                with self.assertRaises(ModelDefinitionError):
                    validate_model_definition(model)

    def test_duplicate_input_identifier_rejected(self):
        model = valid_model()
        model["inputs"][1]["id"] = model["inputs"][0]["id"]
        with self.assertRaises(ModelDefinitionError):
            validate_model_definition(model)

    def test_input_output_collision_rejected(self):
        model = valid_model()
        model["outputs"][0]["id"] = "velocity"
        with self.assertRaises(ModelDefinitionError):
            validate_model_definition(model)

    def test_required_must_be_boolean(self):
        model = valid_model()
        model["inputs"][0]["required"] = 1
        with self.assertRaises(ModelDefinitionError):
            validate_model_definition(model)

    def test_unknown_unit_rejected(self):
        model = valid_model()
        model["inputs"][0]["unit"] = "parsec"
        with self.assertRaises(ModelDefinitionError):
            validate_model_definition(model)

    def test_boolean_minimum_rejected(self):
        model = valid_model()
        model["inputs"][0]["minimum"] = True
        with self.assertRaises(ModelDefinitionError):
            validate_model_definition(model)

    def test_non_finite_maximum_rejected(self):
        model = valid_model()
        model["inputs"][0]["maximum"] = float("inf")
        with self.assertRaises(ModelDefinitionError):
            validate_model_definition(model)

    def test_minimum_greater_than_maximum_rejected(self):
        model = valid_model()
        model["inputs"][0]["minimum"] = 10
        model["inputs"][0]["maximum"] = 5
        with self.assertRaises(ModelDefinitionError):
            validate_model_definition(model)

    def test_required_input_default_rejected(self):
        model = valid_model()
        model["inputs"][0]["default"] = 2
        with self.assertRaises(ModelDefinitionError):
            validate_model_definition(model)

    def test_optional_default_accepted(self):
        model = valid_model()
        model["inputs"][0]["required"] = False
        model["inputs"][0]["default"] = 2
        result = validate_model_definition(model)
        self.assertEqual(result.inputs[0].default, 2.0)

    def test_default_below_minimum_rejected(self):
        model = valid_model()
        model["inputs"][0]["required"] = False
        model["inputs"][0]["minimum"] = 5
        model["inputs"][0]["default"] = 2
        with self.assertRaises(ModelDefinitionError):
            validate_model_definition(model)

    def test_default_above_maximum_rejected(self):
        model = valid_model()
        model["inputs"][0]["required"] = False
        model["inputs"][0]["maximum"] = 5
        model["inputs"][0]["default"] = 6
        with self.assertRaises(ModelDefinitionError):
            validate_model_definition(model)

    def test_unknown_output_field_rejected(self):
        model = valid_model()
        model["outputs"][0]["extra"] = 1
        with self.assertRaises(ModelDefinitionError):
            validate_model_definition(model)

    def test_invalid_output_expression_type_rejected(self):
        model = valid_model()
        model["outputs"][0]["expression"] = 123
        with self.assertRaises(ModelDefinitionError):
            validate_model_definition(model)

    def test_empty_output_expression_rejected(self):
        model = valid_model()
        model["outputs"][0]["expression"] = "   "
        with self.assertRaises(ModelDefinitionError):
            validate_model_definition(model)

    def test_output_expression_length_rejected(self):
        model = valid_model()
        model["outputs"][0]["expression"] = "x" * 513
        with self.assertRaises(ModelDefinitionError):
            validate_model_definition(model)

    def test_output_unit_rejected(self):
        model = valid_model()
        model["outputs"][0]["unit"] = "lightyear"
        with self.assertRaises(ModelDefinitionError):
            validate_model_definition(model)

    def test_empty_outputs_rejected(self):
        model = valid_model()
        model["outputs"] = []
        with self.assertRaises(ModelDefinitionError):
            validate_model_definition(model)

    def test_metadata_scalar_values_accepted(self):
        model = valid_model()
        model["metadata"] = {
            "source": "manual",
            "verified": False,
            "revision": 2,
            "note": None,
        }
        self.assertEqual(
            len(validate_model_definition(model).metadata), 4
        )

    def test_nested_metadata_rejected(self):
        model = valid_model()
        model["metadata"] = {"nested": {"x": 1}}
        with self.assertRaises(ModelDefinitionError):
            validate_model_definition(model)

    def test_metadata_entry_limit(self):
        model = valid_model()
        model["metadata"] = {f"k{i}": i for i in range(17)}
        with self.assertRaises(ModelDefinitionError):
            validate_model_definition(model)

    def test_metadata_string_limit(self):
        model = valid_model()
        model["metadata"] = {"note": "x" * 257}
        with self.assertRaises(ModelDefinitionError):
            validate_model_definition(model)

    def test_nan_rejected(self):
        model = valid_model()
        model["metadata"] = {"value": float("nan")}
        with self.assertRaises(ModelDefinitionError):
            validate_model_definition(model)

    def test_definition_size_limit(self):
        model = valid_model()
        model["metadata"] = {"x" * 65537: "value"}
        with self.assertRaises(ModelDefinitionError):
            validate_model_definition(model)

    def test_unit_normalized_input_bounds_enforced(self):
        for field in ("minimum", "maximum", "default"):
            model = valid_model()
            model["inputs"][0]["unit"] = "km"
            model["inputs"][0]["required"] = False

            # The source value is below 1e15, but its SI value
            # exceeds MAT-002's 1e15 magnitude limit.
            model["inputs"][0][field] = 2e12

            with self.subTest(field=field):
                with self.assertRaises(ModelDefinitionError):
                    validate_model_definition(model)

    def test_unit_normalized_input_bound_accepted(self):
        model = valid_model()
        model["inputs"][0]["unit"] = "km"
        model["inputs"][0]["required"] = False
        model["inputs"][0]["minimum"] = 1e9
        model["inputs"][0]["maximum"] = 1e9
        model["inputs"][0]["default"] = 1e9

        result = validate_model_definition(model)
        self.assertEqual(result.inputs[0].default, 1e9)


if __name__ == "__main__":
    unittest.main()
