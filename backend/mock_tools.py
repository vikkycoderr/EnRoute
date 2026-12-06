"""Mock agent tools with the final names and signatures, so the agent and frontend work
before Person 2 (navigation/) and Person 3 (intelligence/) land the real ones.

Every result is labelled source="simulated". Swap each function for the real import when ready;
keep the name, arguments and return shape (docs/api-contracts.md).
"""
from typing import List, Optional

KNOWN_CHAINS = {"starbucks", "mcdonald's", "subway", "dunkin'", "chipotle", "domino's", "sweetgreen"}

_FIXTURE_PLACES = [
    {"place_id": "sim-1", "name": "Sim Thai Kitchen", "cuisine": "thai", "lat": 40.7411, "lng": -73.9897,
     "rating": 4.6, "inspection_grade": "A", "inspection_date": "2026-09-14"},
    {"place_id": "sim-2", "name": "Sim Slice Shop", "cuisine": "pizza", "lat": 40.7392, "lng": -73.9921,
     "rating": 4.4, "inspection_grade": "A", "inspection_date": "2026-07-02"},
    {"place_id": "sim-3", "name": "Starbucks", "cuisine": "coffee", "lat": 40.7400, "lng": -73.9900,
     "rating": 4.0, "inspection_grade": "A", "inspection_date": "2026-08-20"},
    {"place_id": "sim-4", "name": "Sim Corner Cafe", "cuisine": "coffee", "lat": 40.7420, "lng": -73.9880,
     "rating": 4.7, "inspection_grade": "B", "inspection_date": "2026-05-30"},
]
_FIXTURE_DETOURS = {"sim-1": 180, "sim-2": 240, "sim-3": 60, "sim-4": 420}


def calculate_detour(direct_seconds: int, first_leg_seconds: int, second_leg_seconds: int) -> int:
    """Extra walking time for a stop: (origin->stop + stop->destination) - (origin->destination)."""
    return first_leg_seconds + second_leg_seconds - direct_seconds


def is_known_chain(name: str) -> bool:
    return name.strip().lower() in KNOWN_CHAINS


def get_route(origin_lat: float, origin_lng: float, dest_lat: float, dest_lng: float) -> dict:
    """Walking route from origin to destination: duration, distance and step-by-step directions."""
    return {"duration_seconds": 900, "distance_meters": 1150, "source": "simulated",
            "steps": ["Head north on 5th Ave", "Turn right on E 23rd St", "Arrive at destination"]}


def find_places(query: str, cuisine: Optional[str] = None, max_detour_seconds: int = 300,
                exclude_chains: bool = True) -> List[dict]:
    """Businesses along the active route matching the request, with walking detour in seconds.
    Returns at most three qualifying options, independent businesses first."""
    out = []
    for p in _FIXTURE_PLACES:
        chain = is_known_chain(p["name"])
        detour = _FIXTURE_DETOURS[p["place_id"]]
        if cuisine and p["cuisine"] != cuisine.lower():
            continue
        if (exclude_chains and chain) or detour > max_detour_seconds:
            continue
        out.append({**p, "detour_seconds": detour, "is_known_chain": chain,
                    "municipal_data_available": True, "source": "simulated"})
    return sorted(out, key=lambda c: c["detour_seconds"])[:3]


def get_municipal_data(place_name: str) -> dict:
    """NYC DOHMH inspection record (grade and inspection date) for a business, if one exists."""
    for p in _FIXTURE_PLACES:
        if p["name"].lower() == place_name.lower():
            return {"inspection_grade": p["inspection_grade"], "inspection_date": p["inspection_date"],
                    "municipal_data_available": True, "source": "simulated"}
    return {"municipal_data_available": False, "source": "simulated"}


def analyze_photo(photo_id: str, next_instruction: str) -> dict:
    """Describe what a street photo shows and whether it supports the next verified instruction."""
    return {"street_names": [], "landmarks": [], "supports_guidance": False,
            "guidance": "Photo evidence is unclear; follow the map: " + next_instruction, "source": "simulated"}


def find_similar_places(reference_name: str) -> List[dict]:
    """Independent businesses related to a reference place (e.g. a chain cafe -> local cafes)."""
    return [p for p in find_places("", cuisine="coffee", max_detour_seconds=600)
            if p["name"].lower() != reference_name.lower()]


ALL_TOOLS = [get_route, find_places, get_municipal_data, analyze_photo, find_similar_places]
