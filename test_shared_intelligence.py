import unittest
from shared_intelligence import Intent, Contribution, Kind, SharedContext

class SharedTests(unittest.TestCase):
    def setUp(self):
        self.ctx = SharedContext(Intent("film", "Improve story", ("creator control",), ("review evidence",)), {"writer", "critic", "creator"}, {"creator"})
    def test_exchange_and_dissent(self):
        self.ctx.publish("writer", Contribution("p", "writer", Kind.PROPOSAL, "scene", "Revise scene"))
        self.ctx.publish("critic", Contribution("c", "critic", Kind.CRITIQUE, "scene", "Risk of stereotype", parents=("p",)))
        self.assertEqual(len(self.ctx.snapshot("writer")), 2)
        with self.assertRaises(PermissionError):
            self.ctx.decide("writer", "scene", "p", "approve")
        d = self.ctx.decide("creator", "scene", "p", "Revise with safeguards")
        self.assertEqual(d.considered, ("p", "c"))
    def test_isolation_and_provenance(self):
        with self.assertRaises(PermissionError):
            self.ctx.snapshot("outsider")
        with self.assertRaises(ValueError):
            self.ctx.publish("writer", Contribution("e", "writer", Kind.EVIDENCE, "scene", "Claim"))
    def test_no_overwrite(self):
        p = Contribution("p", "writer", Kind.PROPOSAL, "scene", "Revise")
        self.ctx.publish("writer", p)
        with self.assertRaises(ValueError):
            self.ctx.publish("writer", p)
