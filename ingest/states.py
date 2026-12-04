"""
Cleans the `state` tag that the LLM extracts. The LLM sometimes returns a city
("Mumbai"), a variant spelling ("Jammu & Kashmir") or a Hindi name, which would
split the dashboard counts. We map everything onto the official 28 states + 8 UTs.
Run `python -m ingest.states` once to clean the states already in the database.
"""
from ingest.database import get_articles, update_article

INDIAN_STATES = [
    "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh", "Goa",
    "Gujarat", "Haryana", "Himachal Pradesh", "Jharkhand", "Karnataka", "Kerala",
    "Madhya Pradesh", "Maharashtra", "Manipur", "Meghalaya", "Mizoram", "Nagaland",
    "Odisha", "Punjab", "Rajasthan", "Sikkim", "Tamil Nadu", "Telangana", "Tripura",
    "Uttar Pradesh", "Uttarakhand", "West Bengal",
    # Union territories
    "Andaman and Nicobar Islands", "Chandigarh", "Dadra and Nagar Haveli and Daman and Diu",
    "Delhi", "Jammu and Kashmir", "Ladakh", "Lakshadweep", "Puducherry",
]

# Common cities and spellings the LLM returns instead of the state name
STATE_ALIASES = {
    "new delhi": "Delhi", "mumbai": "Maharashtra", "pune": "Maharashtra",
    "bengaluru": "Karnataka", "bangalore": "Karnataka", "chennai": "Tamil Nadu",
    "kolkata": "West Bengal", "hyderabad": "Telangana", "udaipur": "Rajasthan",
    "jaipur": "Rajasthan", "राजस्थान": "Rajasthan", "orissa": "Odisha",
    "jammu & kashmir": "Jammu and Kashmir", "kashmir": "Jammu and Kashmir",
    "j&k": "Jammu and Kashmir", "pondicherry": "Puducherry",
}


def normalize_state(value: str) -> str:
    """Return the official state/UT name, or None if we cannot tell which one."""
    if not value:
        return None
    cleaned = value.strip().lower()
    if cleaned in STATE_ALIASES:
        return STATE_ALIASES[cleaned]
    for state in INDIAN_STATES:
        # also catches districts written with the state, e.g. "North Tripura"
        if state.lower() in cleaned:
            return state
    return None


def clean_existing_states() -> None:
    """One-off: normalize the states already saved in the database."""
    changed = 0
    for article in get_articles():
        if article["state"] in (None, "Unknown"):
            continue  # nothing to clean
        new_state = normalize_state(article["state"]) or "Unknown"
        if new_state != article["state"]:
            update_article(article["id"], {"state": new_state})
            changed += 1
    print(f"Cleaned the state of {changed} articles")


if __name__ == "__main__":
    clean_existing_states()
