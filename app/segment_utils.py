

SEGMENT_ALIASES = {
    "champions": "Champions",
    "champion": "Champions",
    "champions customers": "Champions",
    "champions segment": "Champions",
    "loyal": "Loyal",
    "loyal customers": "Loyal",
    "loyal segment": "Loyal",
    "at risk": "At Risk",
    "at risk customers": "At Risk",
    "at risk segment": "At Risk",
    "new customers": "New Customers",
    "new customer": "New Customers",
    "new customers segment": "New Customers",
}


def canonicalise_segment(segment):
    if not isinstance(segment, str):
        return None

    return SEGMENT_ALIASES.get(
        segment.strip().lower()
    )
