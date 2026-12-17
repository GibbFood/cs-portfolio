"""Pure query and presentation helpers for the Grazioso Salvare dashboard."""

import math
from collections import Counter
from collections.abc import Mapping


RESCUE_RULES = {
    "water": {
        "label": "Water Rescue",
        "breeds": ["Labrador Retriever Mix", "Chesapeake Bay Retriever", "Newfoundland"],
        "sex": "Intact Female", "minimum": 26, "maximum": 156,
    },
    "mountain": {
        "label": "Mountain or Wilderness Rescue",
        "breeds": ["German Shepherd", "Alaskan Malamute", "Old English Sheepdog",
                   "Siberian Husky", "Rottweiler"],
        "sex": "Intact Male", "minimum": 26, "maximum": 156,
    },
    "disaster": {
        "label": "Disaster or Individual Tracking",
        "breeds": ["Doberman Pinscher", "German Shepherd", "Golden Retriever",
                   "Bloodhound", "Rottweiler"],
        "sex": "Intact Male", "minimum": 20, "maximum": 300,
    },
}


def build_query(rescue_type):
    """Build a fresh MongoDB filter with both inclusive bounds in one age field."""
    if rescue_type == "all":
        return {}
    if rescue_type not in RESCUE_RULES:
        raise ValueError("Unknown rescue type")
    rule = RESCUE_RULES[rescue_type]
    return {
        "animal_type": "Dog",
        "breed": {"$in": list(rule["breeds"])},
        "sex_upon_outcome": rule["sex"],
        "age_upon_outcome_in_weeks": {
            "$gte": rule["minimum"], "$lte": rule["maximum"],
        },
    }


def matches_rule(animal, rescue_type):
    """Independent rule check for test assertions, including numeric CSV ages."""
    if rescue_type == "all":
        return True
    rule = RESCUE_RULES[rescue_type]
    try:
        age = float(animal.get("age_upon_outcome_in_weeks"))
    except (TypeError, ValueError):
        return False
    return (animal.get("animal_type") == "Dog"
            and animal.get("breed") in rule["breeds"]
            and animal.get("sex_upon_outcome") == rule["sex"]
            and rule["minimum"] <= age <= rule["maximum"])


def table_records(documents):
    """Expose stable row IDs and JSON-safe dataset fields, not BSON ObjectIds."""
    fields = ("animal_id", "name", "animal_type", "breed", "sex_upon_outcome",
              "age_upon_outcome_in_weeks", "outcome_type", "location_lat", "location_long")
    result = []
    for index, document in enumerate(documents):
        record = {key: document.get(key) for key in fields}
        for key in ("age_upon_outcome_in_weeks", "location_lat", "location_long"):
            try:
                value = float(record[key])
                record[key] = value if math.isfinite(value) else None
            except (TypeError, ValueError):
                record[key] = None
        record["id"] = str(document.get("_id", index))
        result.append(record)
    return result


def select_animal(rows, selected_rows):
    """Resolve selection within the current sorted/filtered table view."""
    if not rows:
        return None
    index = selected_rows[0] if selected_rows else 0
    if not isinstance(index, int) or not 0 <= index < len(rows):
        index = 0
    return rows[index]


def coordinates(animal):
    if not isinstance(animal, Mapping):
        return None
    try:
        latitude = float(animal.get("location_lat"))
        longitude = float(animal.get("location_long"))
        if (math.isfinite(latitude) and math.isfinite(longitude)
                and -90 <= latitude <= 90 and -180 <= longitude <= 180):
            return [latitude, longitude]
    except (TypeError, ValueError):
        pass
    return None


def breed_counts(rows, limit=7):
    """Keep a readable chart while retaining every record in its total."""
    counts = Counter(row.get("breed") or "Unknown breed" for row in rows)
    ordered = sorted(counts.items(), key=lambda pair: (-pair[1], pair[0]))
    visible = ordered[:limit]
    other = sum(count for _, count in ordered[limit:])
    if other:
        visible.append(("Other breeds", other))
    return visible
