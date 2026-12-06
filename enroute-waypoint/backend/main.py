"""Local FastAPI server for NYC Waypoint.

Run from modules/enroute-waypoint:  uvicorn backend.main:app --reload --port 8000
Endpoints are described in docs/api-contracts.md.
"""
import threading
from dataclasses import asdict

from . import agent as waypoint_agent
from .schemas import Candidate, ChatRequest, ChatResponse, ConfirmRequest, LatLng, Preferences, Route, preference_errors
from .state import TripStore

store = TripStore()

_locks_guard = threading.Lock()
_trip_locks = {}


def trip_lock(trip_id):
    """One lock per trip: chat turns and confirmations for the same trip run one at a time."""
    with _locks_guard:
        return _trip_locks.setdefault(trip_id, threading.Lock())


def route_context(trip):
    """The current route and confirmed stops, so the agent answers about the real route."""
    if trip.route is None:
        return {"route": None}
    r = trip.route
    return {"route": {
        "origin": asdict(r.origin),
        "destination": asdict(r.destination),
        "confirmed_stops": [{"place_id": s.place_id, "name": s.name, "detour_seconds": s.detour_seconds}
                            for s in r.stops],
    }}


def candidate_from_place(place):
    """Turn one find_places result (docs/api-contracts.md) into a Candidate."""
    return Candidate(
        place_id=place["place_id"], name=place["name"], location=LatLng(place["lat"], place["lng"]),
        cuisine=place.get("cuisine"), rating=place.get("rating"), detour_seconds=place.get("detour_seconds"),
        inspection_grade=place.get("inspection_grade"), inspection_date=place.get("inspection_date"),
        is_known_chain=place.get("is_known_chain", False),
        municipal_data_available=place.get("municipal_data_available", False),
        source=place.get("source", "simulated"),
    )


def unique_candidates(found):
    """Distinct businesses from the find_places results of one turn, in the order found."""
    seen_ids = set()
    out = []
    for place in found:
        if place["place_id"] not in seen_ids:
            seen_ids.add(place["place_id"])
            out.append(candidate_from_place(place))
    return out


def create_app():
    from fastapi import FastAPI, HTTPException

    app = FastAPI(title="NYC Waypoint", version="0.1.0")
    agents = {}  # trip_id -> (agent, places found during the current turn)

    def get_agent(trip):
        if trip.trip_id not in agents:
            found = []

            def propose_stop(place_id: str, name: str, lat: float, lng: float, detour_seconds: int) -> str:
                """Ask the user to confirm adding this business as a stop. Does not change the route."""
                cand = Candidate(place_id=place_id, name=name, location=LatLng(lat, lng), detour_seconds=detour_seconds)
                p = store.propose_stop(trip, cand)
                return f"proposal {p.proposal_id} sent to the user for confirmation"

            agent = waypoint_agent.build_agent(extra_tools=[propose_stop], on_places=found.extend)
            agents[trip.trip_id] = (agent, found)
        return agents[trip.trip_id]

    @app.get("/health")
    def health():
        return {"ok": True, "bedrock_configured": not waypoint_agent.missing_env()}

    @app.post("/chat")
    def chat(req: ChatRequest) -> ChatResponse:
        trip = store.get_or_create(req.trip_id)
        with trip_lock(trip.trip_id):
            if req.preferences:
                prefs = Preferences(**req.preferences) if isinstance(req.preferences, dict) else req.preferences
                errors = preference_errors(prefs)
                if errors:
                    raise HTTPException(422, errors)
                trip.preferences = prefs
            if req.origin and req.destination and trip.route is None:
                trip.route = Route(origin=req.origin, destination=req.destination)
            if waypoint_agent.missing_env():
                raise HTTPException(503, "Bedrock is not configured; set " + ", ".join(waypoint_agent.missing_env()))
            agent, found = get_agent(trip)
            found.clear()
            context = (f"[trip preferences: {asdict(trip.preferences)}]\n"
                       f"[current trip: {route_context(trip)}]\n{req.message}")
            store.add_message(trip, "user", context)
            before = set(trip.pending)
            reply = waypoint_agent.run_turn(agent, trip.history)
            store.add_message(trip, "assistant", reply)
            new = [trip.pending[k] for k in trip.pending if k not in before]
            return ChatResponse(trip_id=trip.trip_id, reply=reply, candidates=unique_candidates(found),
                                pending=new[-1] if new else None)

    @app.post("/trips/{trip_id}/confirm")
    def confirm(trip_id: str, req: ConfirmRequest):
        trip = store.get(trip_id)
        if trip is None:
            raise HTTPException(404, "unknown trip")
        with trip_lock(trip_id):
            try:
                return asdict(store.confirm(trip, req.proposal_id, req.accept))
            except KeyError:
                raise HTTPException(404, "unknown or already answered proposal")
            except ValueError as problem:
                raise HTTPException(409, str(problem))

    @app.get("/trips/{trip_id}")
    def get_trip(trip_id: str):
        trip = store.get(trip_id)
        if trip is None:
            raise HTTPException(404, "unknown trip")
        return {"trip_id": trip.trip_id, "preferences": asdict(trip.preferences),
                "route": asdict(trip.route) if trip.route else None,
                "pending": [asdict(p) for p in trip.pending.values()]}

    return app


try:
    app = create_app()
except ImportError:  # FastAPI not installed (e.g. repository checks)
    app = None
