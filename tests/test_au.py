"""Run with python3 -B -m unittest discover -s tests -v from the repository root."""
import copy
import itertools as it
import json
import unittest
from pathlib import Path
from tools.audit import audit, Invalid, read, unique

HERE = Path(__file__).resolve().parent


class Restore(unittest.TestCase):
    def setUp(self):
        self.original = read(HERE / "world.json")
        self.d = copy.deepcopy(self.original)
        self.w = self.d["worlds"][0]
        self.e = self.w["entries"]

    def reject(self):
        with self.assertRaises(Invalid):
            audit(self.d, self.original)

    def test_roundtrip(self):
        restored = json.loads(json.dumps(self.d), object_pairs_hook=unique)
        order = audit(restored, self.original)["W1"]
        self.assertLess(order.index("A1"), order.index("T1"))
        self.assertLess(order.index("D1"), order.index("C1"))

    def test_axiom_drift(self):
        self.w["lock"]["axioms"]["A1"] = "∀x s(x)=x"
        self.reject()

    def test_logic_drift(self):
        self.w["lock"]["logic"] = "改变逻辑"
        self.reject()

    def test_scope_drift(self):
        self.w["lock"]["scope"] = "只看两点模型"
        self.reject()

    def test_fork(self):
        other = copy.deepcopy(self.w)
        other.update(id="W2", parent="W1", change="在第4项后加入 A2")
        other["lock"]["axioms"]["A2"] = "∀x s(x)=x"
        self.d["worlds"].append(other)
        self.assertIn("W2", audit(self.d, self.original))
        self.assertNotIn("A2", self.w["lock"]["axioms"])

    def test_parent_loop(self):
        self.w["parent"] = "W1"
        self.reject()

    def test_missing_parent(self):
        self.w["parent"] = "W8"
        self.reject()

    def test_self_dependency(self):
        self.e[2]["deps"] = ["T1"]
        self.reject()

    def test_indirect_cycle(self):
        self.e.append(dict(self.e[2], id="T2", deps=["T1"]))
        self.e[2]["deps"] = ["T2"]
        self.reject()

    def test_unproved_premise(self):
        self.e[2]["deps"] = ["C1"]
        self.reject()

    def test_unverified_definition(self):
        self.e[0]["status"] = "待核验"
        self.reject()

    def test_missing_dependency(self):
        self.e[2]["deps"] = ["A7"]
        self.reject()

    def test_foreign_world(self):
        self.e[2]["deps"] = ["W2:T1"]
        self.reject()

    def test_no_proof(self):
        self.e[2]["evidence"] = " "
        self.reject()

    def test_wrong_result_kind(self):
        self.e[1].update(status="已否定", result="T1")
        self.reject()

    def test_duplicate_id(self):
        self.e.append(self.e[0])
        self.reject()

    def test_duplicate_key(self):
        with self.assertRaises(Invalid):
            json.loads('{"A1":"P","A1":"Q"}', object_pairs_hook=unique)

    def test_snapshot(self):
        self.d["kind"] = "snapshot"
        self.reject()

    def test_hint_out_of_range(self):
        self.d["hint"] = 5
        self.reject()

    def test_semantics_requires_review(self):
        self.e[2]["evidence"] = "只在一个模型中成立，所以普遍成立"
        self.assertIn("W1", audit(self.d))  # Deliberately beyond a structural audit.


class Models(unittest.TestCase):
    def test_relation(self):
        for x in range(3):
            self.assertTrue(any(x != y for y in range(3)))
            for y in range(3):
                self.assertEqual(x != y, y != x)

    def test_order(self):
        labels = [0, 0, 1]
        r = lambda x, y: labels[x] <= labels[y]
        for x, y, z in it.product(range(3), repeat=3):
            self.assertTrue(r(x, x))
            self.assertTrue(not (r(x, y) and r(y, z)) or r(x, z))
        self.assertTrue(r(0, 1) and r(1, 0) and 0 != 1)

    def test_algebra(self):
        op = lambda x, y: x
        for x, y, z in it.product(range(2), repeat=3):
            self.assertEqual(op(x, x), x)
            self.assertEqual(op(op(x, y), z), op(x, op(y, z)))

    def test_distance(self):
        d = [[0, 1], [2, 0]]
        for x, y, z in it.product(range(2), repeat=3):
            self.assertEqual(d[x][x], 0)
            self.assertGreaterEqual(d[x][y], 0)
            self.assertLessEqual(d[x][z], d[x][y] + d[y][z])

    def test_geometry(self):
        lines = [set(pair) for pair in it.combinations(range(3), 2)]
        self.assertTrue(all(len(line) >= 2 for line in lines))
        for a, b in it.permutations(range(3), 2):
            self.assertEqual(sum({a, b} <= line for line in lines), 1)

    def test_maps(self):
        f, g = [1, 2, 0], [2, 0, 1]
        for x in range(3):
            self.assertEqual(g[f[x]], x)

    def test_logic(self):
        n = [1, 0]
        for x in range(2):
            self.assertEqual(n[n[x]], x)
            self.assertEqual(min(1, x), x)

    def test_hybrid(self):
        p = [0, 1, 1]
        for x, y, z in it.product(range(3), repeat=3):
            self.assertTrue(x <= x and (not (x <= y <= z) or x <= z))
            self.assertEqual(p[p[x]], p[x])
            self.assertTrue(x > y or p[x] <= p[y])


if __name__ == "__main__":
    unittest.main()
