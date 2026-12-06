"""Local FastAPI server for NYC Waypoint.

Run from modules/enroute-waypoint:  uvicorn backend.main:app --reload --port 8000
Endpoints are described in docs/api-contracts.md.
"""
from dataclasses import asdict

from . import agent as waypoint_agent
from .schemas import Candidate, ChatRequest, ChatResponse, ConfirmRequest, LatLng, Preferences, Route, preference_errors
from .state import TripStore

store = TripStore()



def create_app():
    from fastapi import FastAPI, HTTPException

    app = FastAPI(title="NYC Waypoint", version="0.1.0")
    agents = {}

    def get_agent(trip):
        def propose_stop(place_id: str, name: str, lat: float, lng: float, detour_seconds: int) -> str:
            """Ask the user to confirm adding this business as a stop. Does not change the route."""
            cand = Candidate(place_id=place_id, name=name, location=LatLng(lat, lng), detour_seconds=detour_seconds)
            p = store.propose_stop(trip, cand)
            return f"proposal {p.proposal_id} sent to the user for confirmation"

        if trip.trip_id not in agents:
            agents[trip.trip_id] = waypoint_agent.build_agent(extra_tools=[propose_stop])
        return agents[trip.trip_id]

    @app.get("/health")
    def health():
        return {"ok": True, "bedrock_configured": not waypoint_agent.missing_env()}

    @app.post("/chat")
    def chat(req: ChatRequest) -> ChatResponse:
        trip = store.get_or_create(req.trip_id)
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
        context = f"[trip preferences: {asdict(trip.preferences)}]\n{req.message}"
        store.add_message(trip, "user", context)
        before = set(trip.pending)
        reply = waypoint_agent.run_turn(get_agent(trip), trip.history)
        store.add_message(trip, "assistant", reply)
        new = [trip.pending[k] for k in trip.pending if k not in before]
        return ChatResponse(trip_id=trip.trip_id, reply=reply, pending=new[-1] if new else None)

    @app.post("/trips/{trip_id}/confirm")
    def confirm(trip_id: str, req: ConfirmRequest):
        trip = store.get(trip_id)
        if trip is None:
            raise HTTPException(404, "unknown trip")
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
