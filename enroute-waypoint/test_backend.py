"""Dependency-free tests for the backend (no keys, no third-party packages)."""
import unittest

from backend import agent, mock_tools
from backend.schemas import Candidate, LatLng, Preferences, Route, preference_errors
from backend.state import MAX_HISTORY, TripStore


def _trip_with_route(store, max_detour=300):
    trip = store.get_or_create()
    trip.preferences = Preferences(max_detour_seconds=max_detour)
    trip.route = Route(origin=LatLng(40.74, -73.99), destination=LatLng(40.75, -73.98))
    return trip


class Detour(unittest.TestCase):
    def test_valid_detour(self):
        self.assertEqual(mock_tools.calculate_detour(600, 300, 480), 180)

    def test_exceeds_limit(self):
        self.assertGreater(mock_tools.calculate_detour(600, 400, 600), 300)


class Preferences_(unittest.TestCase):
    def test_defaults_are_valid(self):
        self.assertEqual(preference_errors(Preferences()), [])

    def test_bad_values_rejected(self):
        self.assertTrue(preference_errors(Preferences(max_detour_seconds=0)))
        self.assertTrue(preference_errors(Preferences(min_inspection_grade="Z")))


class MockTools(unittest.TestCase):
    def test_chains_excluded_and_detour_enforced(self):
        names = [p["name"] for p in mock_tools.find_places("coffee", cuisine="coffee", max_detour_seconds=300)]
        self.assertNotIn("Starbucks", names)
        self.assertNotIn("Sim Corner Cafe", names)  # 420 s detour

    def test_at_most_three_and_labelled_simulated(self):
        found = mock_tools.find_places("", max_detour_seconds=1800, exclude_chains=False)
        self.assertLessEqual(len(found), 3)
        self.assertTrue(all(p["source"] == "simulated" for p in found))

    def test_every_tool_has_a_docstring(self):
        for tool in mock_tools.ALL_TOOLS:
            self.assertTrue(tool.__doc__, tool.__name__)


class RouteConfirmation(unittest.TestCase):
    def test_route_unchanged_until_confirmed(self):
        store = TripStore()
        trip = _trip_with_route(store)
        p = store.propose_stop(trip, Candidate("sim-1", "Sim Thai", LatLng(40.741, -73.989), detour_seconds=180))
        self.assertEqual(trip.route.stops, [])
        route = store.confirm(trip, p.proposal_id, accept=True)
        self.assertEqual([s.name for s in route.stops], ["Sim Thai"])
        self.assertEqual(route.destination, LatLng(40.75, -73.98))  # destination preserved

    def test_declined_or_reused_proposal(self):
        store = TripStore()
        trip = _trip_with_route(store)
        p = store.propose_stop(trip, Candidate("x", "X", LatLng(0, 0), detour_seconds=60))
        store.confirm(trip, p.proposal_id, accept=False)
        self.assertEqual(trip.route.stops, [])
        with self.assertRaises(KeyError):
            store.confirm(trip, p.proposal_id, accept=True)

    def test_stop_over_detour_limit_refused(self):
        store = TripStore()
        trip = _trip_with_route(store, max_detour=120)
        p = store.propose_stop(trip, Candidate("x", "X", LatLng(0, 0), detour_seconds=400))
        with self.assertRaises(ValueError):
            store.confirm(trip, p.proposal_id, accept=True)


class Context(unittest.TestCase):
    def test_history_is_bounded(self):
        store = TripStore()
        trip = store.get_or_create("t1")
        for i in range(MAX_HISTORY + 5):
            store.add_message(trip, "user", str(i))
        self.assertEqual(len(trip.history), MAX_HISTORY)
        self.assertIs(store.get_or_create("t1"), trip)

    def test_agent_reports_missing_bedrock_settings(self):
        import os
        from unittest.mock import patch
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(agent.missing_env(), ["AWS_REGION", "BEDROCK_MODEL_ID"])


if __name__ == "__main__":
    unittest.main()
