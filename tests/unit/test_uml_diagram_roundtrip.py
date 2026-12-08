"""ClassDiagram.from_dict() must read back everything to_dict() writes."""

import json
import random
import string
import unittest

from eostudio.core.uml.diagrams import ClassDiagram, UMLClass, UMLRelation

RELATION_TYPES = ["association", "aggregation", "composition", "inheritance", "implementation", "dependency"]
MULTIPLICITIES = ["", "1", "0..1", "*", "0..*", "1..*", "2..5"]


def _sample() -> ClassDiagram:
    d = ClassDiagram(name="Shop")
    d.classes.append(UMLClass(name="Order", attributes=["id"], methods=["total()"], x=10.0, y=20.0))
    d.classes.append(UMLClass(name="Item", attributes=["sku"], stereotype="entity", x=200.0, y=20.0))
    d.relations.append(
        UMLRelation(
            source="Order",
            target="Item",
            relation_type="composition",
            label="contains",
            source_multiplicity="1",
            target_multiplicity="1..*",
        )
    )
    return d


class TestClassDiagramRoundTrip(unittest.TestCase):
    def test_relation_multiplicities_survive(self) -> None:
        loaded = ClassDiagram.from_dict(_sample().to_dict())
        rel = loaded.relations[0]
        self.assertEqual(rel.source_multiplicity, "1")
        self.assertEqual(rel.target_multiplicity, "1..*")

    def test_to_dict_after_from_dict_is_unchanged(self) -> None:
        data = _sample().to_dict()
        self.assertEqual(ClassDiagram.from_dict(data).to_dict(), data)

    def test_through_json(self) -> None:
        data = json.loads(json.dumps(_sample().to_dict()))
        self.assertEqual(ClassDiagram.from_dict(data).to_dict(), data)

    def test_old_files_without_multiplicities_still_load(self) -> None:
        data = {"name": "Old", "relations": [{"source": "A", "target": "B"}]}
        rel = ClassDiagram.from_dict(data).relations[0]
        self.assertEqual((rel.source_multiplicity, rel.target_multiplicity), ("", ""))
        self.assertEqual(rel.relation_type, "association")

    def test_random_diagrams_round_trip(self) -> None:
        for seed in range(200):
            rng = random.Random(seed)
            d = ClassDiagram(name="".join(rng.choices(string.ascii_letters, k=6)))
            names = [f"C{i}" for i in range(rng.randint(1, 6))]
            for n in names:
                d.classes.append(UMLClass(name=n, x=rng.uniform(0, 500), y=rng.uniform(0, 500)))
            for _ in range(rng.randint(0, 8)):
                d.relations.append(
                    UMLRelation(
                        source=rng.choice(names),
                        target=rng.choice(names),
                        relation_type=rng.choice(RELATION_TYPES),
                        label=rng.choice(["", "has", "uses"]),
                        source_multiplicity=rng.choice(MULTIPLICITIES),
                        target_multiplicity=rng.choice(MULTIPLICITIES),
                    )
                )
            data = d.to_dict()
            self.assertEqual(ClassDiagram.from_dict(data).to_dict(), data, f"seed {seed}")


if __name__ == "__main__":
    unittest.main()
