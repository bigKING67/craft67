from __future__ import annotations

import random
import string
import unittest

from review_craft.contract_core import safe_relative
from review_craft.repository import _compile_scope_matcher, safe_remote


def _rand_token(rng: random.Random, length: int = 8) -> str:
    alphabet = string.ascii_letters + string.digits + "-_"
    return "".join(rng.choice(alphabet) for _ in range(length))


class HistoricalBugPropertyTests(unittest.TestCase):
    def test_property_repeated_scope_prefixes_and_slashes_are_equivalent_and_idempotent(
        self,
    ) -> None:
        rng = random.Random(20261017)
        pool = [
            "README.md",
            "src/app.py",
            "src/nested/mod.py",
            "pkg/sub dir/file.py",
            "docs/guide.md",
            "tests/test_a.py",
        ]
        for _ in range(80):
            depth = rng.randint(1, 3)
            parts = [f"d{_rand_token(rng, 4)}" for _ in range(depth)]
            canonical = "/".join(parts)
            target_file = f"{canonical}/item.py"
            sibling_file = f"{canonical}_other/item.py"
            candidates = [*pool, canonical, target_file, sibling_file]

            prefix_count = rng.randint(0, 7)
            slash_count = rng.randint(0, 4)
            spelled = f"{'./' * prefix_count}{canonical}{'/' * slash_count}"

            base_matcher = _compile_scope_matcher([canonical])
            spelled_matcher = _compile_scope_matcher([spelled])
            for candidate in candidates:
                self.assertEqual(
                    spelled_matcher(candidate),
                    base_matcher(candidate),
                    f"mismatch for canonical={canonical!r} spelled={spelled!r} path={candidate!r}",
                )
            self.assertTrue(spelled_matcher(target_file))
            self.assertFalse(spelled_matcher(sibling_file))

        # Any repeated './' spelling of root widens narrower scopes regardless of order.
        for prefix_count in range(1, 7):
            root_alias = "./" * prefix_count
            for scopes in (["src", root_alias], [root_alias, "src"], [f"{root_alias}."]):
                matcher = _compile_scope_matcher(scopes)
                for candidate in pool:
                    self.assertTrue(matcher(candidate), f"root alias {scopes!r} missed {candidate}")

    def test_property_safe_remote_strips_credentials_queries_fragments_and_is_idempotent(
        self,
    ) -> None:
        rng = random.Random(20261208)
        for idx in range(100):
            user = f"usr_{_rand_token(rng, 7)}"
            secret = f"sec_{_rand_token(rng, 10)}"
            qval = f"qtok_{_rand_token(rng, 8)}"
            frag = f"frag_{_rand_token(rng, 8)}"
            host = f"git-{idx}.example.test"
            repo = f"org-{idx}/repo-{idx}.git"

            if idx % 3 == 0:
                raw = f"https://{user}:{secret}@{host}/{repo}?token={qval}#{frag}"
                expected = f"https://{host}/{repo}"
            elif idx % 3 == 1:
                port = 2200 + (idx % 50)
                raw = f"ssh://{user}@{host}:{port}/{repo}?k={qval}"
                expected = f"ssh://{host}:{port}/{repo}"
            else:
                raw = f"{user}@{host}:{repo}?token={qval}#{frag}"
                expected = f"{host}:{repo}"

            cleaned = safe_remote(raw)
            self.assertEqual(cleaned, expected)
            self.assertIsNotNone(cleaned)
            assert cleaned is not None
            for leaked in (user, secret, qval, frag):
                self.assertNotIn(leaked, cleaned)
            self.assertEqual(safe_remote(cleaned), cleaned)

    def test_property_safe_relative_rejects_traversal_and_accepts_clean_posix_paths(self) -> None:
        rng = random.Random(20261209)
        for idx in range(100):
            segs = [f"s{idx}_{_rand_token(rng, 4)}" for _ in range(rng.randint(1, 4))]
            clean = "/".join(segs) + ".py"
            self.assertTrue(safe_relative(clean), f"clean path rejected: {clean}")

            hostile = (
                f"../{clean}",
                f"{segs[0]}/../{clean}",
                f"/{clean}",
                f"{segs[0]}\\{segs[-1]}.py",
                f"{segs[0]}/\x00{segs[-1]}.py",
                f"C:{clean}",
                f"{segs[0]}/bad:name.py",
                " " * (1 + (idx % 4)),
            )
            for candidate in hostile:
                self.assertFalse(safe_relative(candidate), f"hostile path accepted: {candidate!r}")


if __name__ == "__main__":
    unittest.main()
