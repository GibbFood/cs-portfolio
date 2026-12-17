"""Run with python -m unittest -v test_dashboard.py; no database writes required."""

import unittest
from dashboard_logic import (RESCUE_RULES, breed_counts, build_query, coordinates,
                             matches_rule, select_animal, table_records)


class DashboardTests(unittest.TestCase):
    def animal(self, kind="water", age=26):
        rule = RESCUE_RULES[kind]
        return {"animal_type": "Dog", "breed": rule["breeds"][0],
                "sex_upon_outcome": rule["sex"], "age_upon_outcome_in_weeks": age}

    def test_exact_queries(self):
        for kind, rule in RESCUE_RULES.items():
            with self.subTest(kind=kind):
                query = build_query(kind)
                self.assertEqual(query["animal_type"], "Dog")
                self.assertEqual(query["breed"]["$in"], rule["breeds"])
                self.assertEqual(query["sex_upon_outcome"], rule["sex"])
                self.assertEqual(query["age_upon_outcome_in_weeks"],
                                 {"$gte": rule["minimum"], "$lte": rule["maximum"]})

    def test_inclusive_boundaries(self):
        for kind, rule in RESCUE_RULES.items():
            for age, expected in [(rule["minimum"], True), (rule["maximum"], True),
                                  (rule["minimum"] - .01, False),
                                  (rule["maximum"] + .01, False)]:
                with self.subTest(kind=kind, age=age):
                    self.assertEqual(matches_rule(self.animal(kind, age), kind), expected)

    def test_wrong_species_breed_sex_and_age(self):
        for key, value in [("animal_type", "Cat"), ("breed", "Unknown"),
                           ("sex_upon_outcome", "Neutered Male"),
                           ("age_upon_outcome_in_weeks", None)]:
            animal = self.animal()
            animal[key] = value
            self.assertFalse(matches_rule(animal, "water"))

    def test_reset_and_invalid_filter(self):
        self.assertEqual(build_query("all"), {})
        with self.assertRaises(ValueError):
            build_query("unknown")

    def test_query_copy(self):
        query = build_query("water")
        query["breed"]["$in"].clear()
        self.assertEqual(len(build_query("water")["breed"]["$in"]), 3)

    def test_selection_and_view_order(self):
        rows = [{"name": "First"}, {"name": "Second"}]
        self.assertEqual(select_animal(rows, [1])["name"], "Second")
        self.assertEqual(select_animal(rows[::-1], [0])["name"], "Second")
        self.assertEqual(select_animal(rows, [999]), rows[0])
        self.assertEqual(select_animal(rows, []), rows[0])
        self.assertIsNone(select_animal([], [0]))

    def test_coordinates(self):
        self.assertEqual(coordinates({"location_lat": "30", "location_long": "-97"}), [30, -97])
        for latitude in [None, "bad", "nan", 91]:
            self.assertIsNone(coordinates({"location_lat": latitude, "location_long": -97}))
        self.assertIsNone(coordinates({"location_lat": 30, "location_long": 181}))

    def test_serialization_does_not_modify_source(self):
        source = {"_id": "example", "location_lat": "nan", "location_long": "-97"}
        row = table_records([source])[0]
        self.assertNotIn("_id", row)
        self.assertEqual(row["id"], "example")
        self.assertIsNone(row["location_lat"])
        self.assertEqual(source["location_lat"], "nan")

    def test_chart_totals_and_empty_data(self):
        rows = [{"breed": str(i)} for i in range(10)] + [{"breed": "0"}]
        counts = breed_counts(rows)
        self.assertEqual(sum(value for _, value in counts), len(rows))
        self.assertEqual(counts[0], ("0", 2))
        self.assertEqual(counts[-1][0], "Other breeds")
        self.assertEqual(breed_counts([]), [])


if __name__ == "__main__":
    unittest.main()
