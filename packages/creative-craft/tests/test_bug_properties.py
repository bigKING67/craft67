"""Seeded property and counterexample regression tests for Creative Craft."""

from __future__ import annotations

import copy
import random
import tempfile
import unittest
from pathlib import Path
from typing import Any

from support import cc, write_json

SEEDS = tuple(range(100))

_COLLISION_ATOMS: tuple[Any, ...] = (
    None,
    False,
    True,
    0,
    0.0,
    -0.0,
    1,
    1.0,
    -1,
    -1.0,
    2,
    2.0,
    "",
    "0",
    "1",
    "a",
)


def _gen_json(rng: random.Random, depth: int = 0) -> Any:
    if depth >= 4:
        return rng.choice(_COLLISION_ATOMS)
    choice = rng.randrange(10)
    if choice < 6:
        return rng.choice(_COLLISION_ATOMS)
    if choice < 8:
        return [_gen_json(rng, depth + 1) for _ in range(rng.randint(0, 3))]
    keys = rng.sample(["a", "b", "c", "k0", "k1"], k=rng.randint(0, 3))
    return {key: _gen_json(rng, depth + 1) for key in keys}


def _equivalent_variant(value: Any, rng: random.Random) -> Any:
    if isinstance(value, bool) or value is None or isinstance(value, str):
        return value
    if isinstance(value, (int, float)):
        if value == 0:
            return rng.choice([0, 0.0, -0.0])
        if value == 1:
            return rng.choice([1, 1.0])
        if value == -1:
            return rng.choice([-1, -1.0])
        if value == 2:
            return rng.choice([2, 2.0])
        return value
    if isinstance(value, list):
        return [_equivalent_variant(item, rng) for item in value]
    if isinstance(value, dict):
        keys = list(value.keys())
        rng.shuffle(keys)
        return {key: _equivalent_variant(value[key], rng) for key in keys}
    return value


def _brute_force_first_duplicate(items: list[Any]) -> tuple[int, int] | None:
    for right in range(len(items)):
        for left in range(right):
            if cc.contracts._json_values_equal(items[left], items[right]):
                return left, right
    return None


class CreativeCraftBugPropertyTests(unittest.TestCase):
    def test_seeded_json_duplicate_and_equality_key_differential_oracle(self) -> None:
        # Targeted bool/number/key-order boundary cases
        self.assertIsNone(cc.contracts._first_json_duplicate([0, False, 1, True]))
        self.assertEqual(
            (0, 1), cc.contracts._first_json_duplicate([0, 0.0])
        )
        self.assertEqual(
            (0, 1), cc.contracts._first_json_duplicate([0, -0.0])
        )
        self.assertEqual(
            (0, 1), cc.contracts._first_json_duplicate([1, 1.0])
        )
        self.assertIsNone(
            cc.contracts._first_json_duplicate(
                [{"a": 0, "b": False}, {"b": 0.0, "a": False}]
            )
        )
        self.assertEqual(
            (0, 1),
            cc.contracts._first_json_duplicate(
                [{"a": 0, "b": 1, "c": [True, False]}, {"c": [True, False], "b": 1.0, "a": -0.0}]
            ),
        )

        for seed in SEEDS:
            rng = random.Random(seed + 42_000)
            items = [_gen_json(rng, 0) for _ in range(rng.randint(2, 12))]
            if rng.random() < 0.6:
                target_idx = rng.randrange(len(items))
                dup = _equivalent_variant(copy.deepcopy(items[target_idx]), rng)
                insert_at = rng.randint(target_idx + 1, len(items))
                items.insert(insert_at, dup)

            expected = _brute_force_first_duplicate(items)
            actual = cc.contracts._first_json_duplicate(items)
            self.assertEqual(expected, actual, f"seed={seed} items={items!r}")

            # Key compatibility invariant: equal JSON values MUST share equality key & hash.
            keys = [cc.contracts._json_equality_key(item) for item in items]
            for i in range(len(items)):
                for j in range(i + 1, len(items)):
                    if cc.contracts._json_values_equal(items[i], items[j]):
                        self.assertEqual(
                            keys[i],
                            keys[j],
                            f"seed={seed} equal values have different keys: {items[i]!r} vs {items[j]!r}",
                        )
                        self.assertEqual(hash(keys[i]), hash(keys[j]))

    def test_seeded_pattern_trailing_newline_cannot_bypass_dollar_anchor(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            schema_path = Path(directory) / "pattern.schema.json"
            write_json(
                schema_path,
                {
                    "type": "object",
                    "properties": {
                        "slug": {"type": "string", "pattern": "^[a-z0-9]+$"},
                        "literal_dollar": {"type": "string", "pattern": r"^a\$b$"},
                        "class_dollar": {"type": "string", "pattern": r"^[$a-z]+$"},
                    },
                    "additionalProperties": False,
                },
            )
            alphabet = "abcdefghijklmnopqrstuvwxyz0123456789"
            for seed in SEEDS[:60]:
                rng = random.Random(seed + 1000)
                token = "".join(rng.choices(alphabet, k=rng.randint(1, 10)))
                self.assertTrue(
                    cc.validate_against_schema({"slug": token}, schema_path).ok,
                    f"seed={seed} token={token!r}",
                )
                for bad_suffix in ("\n", "\n\n", "\n" + token):
                    res = cc.validate_against_schema(
                        {"slug": token + bad_suffix}, schema_path
                    )
                    self.assertFalse(res.ok, f"seed={seed} bypassed with {bad_suffix!r}")

            self.assertTrue(
                cc.validate_against_schema({"literal_dollar": "a$b"}, schema_path).ok
            )
            self.assertFalse(
                cc.validate_against_schema({"literal_dollar": "a$b\n"}, schema_path).ok
            )
            self.assertTrue(
                cc.validate_against_schema({"class_dollar": "$abc"}, schema_path).ok
            )
            self.assertFalse(
                cc.validate_against_schema({"class_dollar": "$abc\n"}, schema_path).ok
            )

    def test_cyclic_ref_detection_and_ref_sibling_keywords(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)

            # 1) Direct and mutual cyclic $ref chains must fail cleanly (no RecursionError).
            for cycle_len in (1, 2, 3):
                defs: dict[str, Any] = {}
                for idx in range(cycle_len):
                    nxt = (idx + 1) % cycle_len
                    defs[f"n{idx}"] = {"$ref": f"#/$defs/n{nxt}"}
                cycle_schema = root / f"cycle-{cycle_len}.schema.json"
                write_json(
                    cycle_schema,
                    {"$defs": defs, "$ref": "#/$defs/n0"},
                )
                result = cc.validate_against_schema({"any": 1}, cycle_schema)
                self.assertFalse(result.ok)
                self.assertTrue(
                    any("cyclic" in err for err in result.errors), result.errors
                )

            # 2) Sibling keywords alongside $ref MUST be enforced (never discarded).
            sibling_schema = root / "sibling.schema.json"
            write_json(
                sibling_schema,
                {
                    "$defs": {
                        "base_str": {"type": "string", "minLength": 2},
                        "base_num": {"type": "number", "minimum": 0},
                    },
                    "type": "object",
                    "properties": {
                        "code": {
                            "$ref": "#/$defs/base_str",
                            "minLength": 5,
                            "pattern": "^[a-z]+$",
                        },
                        "ratio": {
                            "$ref": "#/$defs/base_num",
                            "maximum": 10,
                        },
                    },
                },
            )
            for seed in SEEDS[:40]:
                rng = random.Random(seed + 2000)
                good_str = "".join(rng.choices("abcdefghij", k=rng.randint(5, 9)))
                short_str = "".join(rng.choices("abcdefghij", k=rng.randint(2, 4)))
                self.assertTrue(
                    cc.validate_against_schema(
                        {"code": good_str, "ratio": rng.randint(0, 10)},
                        sibling_schema,
                    ).ok
                )
                self.assertFalse(
                    cc.validate_against_schema({"code": short_str}, sibling_schema).ok
                )
                self.assertFalse(
                    cc.validate_against_schema(
                        {"code": good_str + "1"}, sibling_schema
                    ).ok
                )
                self.assertFalse(
                    cc.validate_against_schema(
                        {"ratio": rng.randint(11, 50)}, sibling_schema
                    ).ok
                )

            # 3) Legitimate recursive tree schema (advancing path) still validates cleanly.
            tree_schema = root / "tree.schema.json"
            write_json(
                tree_schema,
                {
                    "$defs": {
                        "node": {
                            "type": "object",
                            "properties": {
                                "name": {"type": "string", "minLength": 1},
                                "child": {"$ref": "#/$defs/node"},
                            },
                            "required": ["name"],
                            "additionalProperties": False,
                        }
                    },
                    "$ref": "#/$defs/node",
                },
            )
            tree: dict[str, Any] = {"name": "leaf"}
            for level in range(4):
                tree = {"name": f"n{level}", "child": tree}
            self.assertTrue(cc.validate_against_schema(tree, tree_schema).ok)

    def test_seeded_dict_additional_properties_enforced(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            schema_with_props = root / "addl-with-props.schema.json"
            write_json(
                schema_with_props,
                {
                    "type": "object",
                    "properties": {"fixed": {"type": "string"}},
                    "additionalProperties": {"type": "integer", "minimum": 0},
                },
            )
            schema_map_only = root / "addl-map-only.schema.json"
            write_json(
                schema_map_only,
                {
                    "type": "object",
                    "additionalProperties": {"type": "string", "pattern": "^[a-z]+$"},
                },
            )
            for seed in SEEDS[:50]:
                rng = random.Random(seed + 3000)
                k = f"extra_{seed}"
                good_payload = {"fixed": "ok", k: rng.randint(0, 100)}
                self.assertTrue(
                    cc.validate_against_schema(good_payload, schema_with_props).ok
                )
                bad_val = rng.choice(["not-int", -1, True, 1.5, None, []])
                bad_payload = {"fixed": "ok", k: bad_val}
                self.assertFalse(
                    cc.validate_against_schema(bad_payload, schema_with_props).ok,
                    f"seed={seed} bad_val={bad_val!r}",
                )
                self.assertTrue(
                    cc.validate_against_schema({k: "abc"}, schema_map_only).ok
                )
                self.assertFalse(
                    cc.validate_against_schema({k: "abc\n"}, schema_map_only).ok
                )

    def test_bool_rejected_for_numeric_schema_bounds(self) -> None:
        cases: list[tuple[dict[str, Any], dict[str, Any]]] = [
            ({"type": "object", "properties": {"x": {"type": "array", "minItems": True}}}, {"x": [1, 2]}),
            ({"type": "object", "properties": {"x": {"type": "array", "minItems": False}}}, {"x": []}),
            ({"type": "object", "properties": {"x": {"type": "array", "maxItems": True}}}, {"x": []}),
            ({"type": "object", "properties": {"x": {"type": "array", "maxItems": False}}}, {"x": []}),
            ({"type": "object", "properties": {"x": {"type": "string", "minLength": True}}}, {"x": "abc"}),
            ({"type": "object", "properties": {"x": {"type": "string", "minLength": False}}}, {"x": ""}),
            ({"type": "object", "properties": {"x": {"type": "number", "minimum": True}}}, {"x": 5}),
            ({"type": "object", "properties": {"x": {"type": "number", "maximum": False}}}, {"x": -5}),
            ({"type": "object", "properties": {"x": {"type": "number", "exclusiveMinimum": False}}}, {"x": 1}),
            ({"type": "object", "properties": {"x": {"type": "number", "exclusiveMaximum": True}}}, {"x": 0}),
        ]
        with tempfile.TemporaryDirectory() as directory:
            for idx, (schema, payload) in enumerate(cases):
                schema_path = Path(directory) / f"bool-bound-{idx}.schema.json"
                write_json(schema_path, schema)
                res = cc.validate_against_schema(payload, schema_path)
                self.assertFalse(res.ok, f"case {idx} unexpectedly passed: {schema}")

    def test_write_atomic_rejects_ancestor_symlinks_at_any_depth(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            outside = base / "outside"
            outside.mkdir()
            (outside / "existing_sub").mkdir()
            sentinel = outside / "existing_sub" / "keep.txt"
            sentinel.write_text("do-not-touch\n", encoding="utf-8")

            workspace = base / "workspace"
            workspace.mkdir()
            sym = workspace / "link_dir"
            sym.symlink_to(outside, target_is_directory=True)

            # Symlink at parent, grandparent (existing & missing), and great-grandparent
            targets = [
                sym / "direct.txt",
                sym / "existing_sub" / "keep.txt",
                sym / "new_a" / "nested.txt",
                sym / "new_a" / "new_b" / "deep.txt",
            ]
            for target in targets:
                with self.assertRaisesRegex(ValueError, "must not be a symlink"):
                    cc.write_atomic(target, "malicious\n")
                with self.assertRaisesRegex(ValueError, "must not be a symlink"):
                    cc.write_atomic(target, "malicious\n", root=workspace)

            self.assertEqual("do-not-touch\n", sentinel.read_text(encoding="utf-8"))
            self.assertFalse((outside / "direct.txt").exists())
            self.assertFalse((outside / "new_a").exists())

            # Normal nested write without symlinks succeeds cleanly.
            clean = workspace / "real_a" / "real_b" / "ok.txt"
            cc.write_atomic(clean, "clean\n", root=workspace)
            self.assertEqual("clean\n", clean.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
