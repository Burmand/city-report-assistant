# Merge the detailed categories of the city into 17 categories
# The groups were chosen from the training period only

MERGED_CATEGORIES = {
    "Wilder Müll": ["1.1"],
    "Graffiti": ["1.2"],
    "Altkleider- und Glascontainer": [
        "1.3", "1.3.1", "1.3.2", "1.3.3", "1.3.4", "1.4", "1.4.1", "1.4.2", "1.4.3",
    ],
    "Schrottfahrräder": ["1.5"],
    "Gully verstopft": ["1.6"],
    # A broken traffic light and a badly timed one are different problems
    "Ampel defekt": ["2.1", "2.1.1", "2.1.2", "2.1.3"],
    "Ampelschaltung": ["2.1.4", "2.1.5", "2.1.6", "2.1.7"],
    "Schrott-Kfz": ["2.3"],
    "Defekte Oberfläche": ["2.4", "2.4.3"],
    "Straßenmarkierung": ["2.4.1"],
    "Defekte Verkehrszeichen": ["2.4.2"],
    "Straßenbaustellen": ["2.5"],
    "Straßenbeleuchtung": ["2.6", "2.6.1", "2.6.2", "2.6.3"],
    "Umlaufsperren": ["2.7"],
    "Kölner Grün": ["3.2"],
    "Spiel- und Bolzplätze": ["3.3"],
    # Too rare to learn or to measure: parking ticket machines, fountains, advertising
    # and reports that only have a main group
    "Sonstiges": ["1", "2", "3", "1.7", "1.7.1", "1.7.2", "2.2", "3.1"],
}

CATEGORY_BY_CODE = {
    code: category for category, codes in MERGED_CATEGORIES.items() for code in codes
}


# An unknown code stops the script, so a new category of the city is not lost silently
def merge_category(service_code: str) -> str:
    if service_code not in CATEGORY_BY_CODE:
        raise ValueError(f"Unknown category code: {service_code}")
    return CATEGORY_BY_CODE[service_code]
