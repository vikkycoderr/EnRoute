"""Shared contracts between the frontend, the agent and the navigation/intelligence tools.

Plain dataclasses so tests run without pydantic. FastAPI accepts these as request bodies.
Field names follow the development plan; see docs/api-contracts.md.
"""
from dataclasses import asdict, dataclass, field
from typing import List, Optional

DEFAULT_MAX_DETOUR_SECONDS = 300  # five minutes
MAX_DETOUR_CEILING_SECONDS = 1800


@dataclass
class LatLng:
    lat: float
    lng: float


@dataclass
class Preferences:
    category: Optional[str] = None          # "restaurant", "cafe", "store"
    cuisine: Optional[str] = None           # "thai", "pizza"
    max_detour_seconds: int = DEFAULT_MAX_DETOUR_SECONDS
    exclude_chains: bool = True
    min_inspection_grade: Optional[str] = None  # "A", "B" or "C"
    discover_opt_in: bool = False


@dataclass
class Candidate:
    place_id: str
    name: str
    location: LatLng
    cuisine: Optional[str] = None
    rating: Optional[float] = None
    detour_seconds: Optional[int] = None
    inspection_grade: Optional[str] = None
    inspection_date: Optional[str] = None   # ISO date; shown, never treated as a guarantee
    is_known_chain: bool = False
    municipal_data_available: bool = False
    source: str = "simulated"               # "nyc-dohmh+google-places", "google-places", "simulated"


@dataclass
class Route:
    origin: LatLng
    destination: LatLng
    stops: List[Candidate] = field(default_factory=list)
    duration_seconds: Optional[int] = None
    distance_meters: Optional[int] = None
    polyline: Optional[str] = None
    steps: List[str] = field(default_factory=list)
    source: str = "simulated"


@dataclass
class ChatRequest:
    message: str
    trip_id: Optional[str] = None
    origin: Optional[LatLng] = None
    destination: Optional[LatLng] = None
    preferences: Optional[Preferences] = None


@dataclass
class Proposal:
    proposal_id: str
    candidate: Candidate


@dataclass
class ChatResponse:
    trip_id: str
    reply: str
    candidates: List[Candidate] = field(default_factory=list)
    pending: Optional[Proposal] = None       # a stop waiting for the user's confirmation


@dataclass
class ConfirmRequest:
    proposal_id: str
    accept: bool


def preference_errors(p: Preferences) -> List[str]:
    """Return problems with a Preferences object; empty list means valid."""
    errors = []
    if not isinstance(p.max_detour_seconds, int) or not 0 < p.max_detour_seconds <= MAX_DETOUR_CEILING_SECONDS:
        errors.append(f"max_detour_seconds must be between 1 and {MAX_DETOUR_CEILING_SECONDS}")
    if p.min_inspection_grade not in (None, "A", "B", "C"):
        errors.append("min_inspection_grade must be A, B or C")
    return errors


def to_dict(obj):
    return asdict(obj)
