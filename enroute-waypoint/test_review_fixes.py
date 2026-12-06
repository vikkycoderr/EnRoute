"""Tests for the review fixes: route in context, candidates, retryable confirmations, recorded results."""
import inspect
import unittest

from backend import agent, main, mock_tools
from backend.schemas import Candidate, LatLng, Preferences, Route
from backend.state import TripStore


def _trip(store, max_detour=300):
    trip = store.get_or_create()
    trip.preferences = Preferences(max_detour_seconds=max_detour)
    trip.route = Route(origin=LatLng(40.74, -73.99), destination=LatLng(40.75, -73.98))
    return trip


def _cand(detour):
    return Candidate(place_id="p1", name="Sim Thai Kitchen", location=LatLng(40.741, -73.989), detour_seconds=detour)


class RefusedConfirmationStaysRetryable(unittest.TestCase):
    def test_refused_proposal_is_kept_and_succeeds_after_fix(self):
        store = TripStore()
        trip = _trip(store, max_detour=100)
        proposal = store.propose_stop(trip, _cand(detour=180))
        with self.assertRaises(ValueError):
            store.confirm(trip, proposal.proposal_id, accept=True)
        self.assertIn(proposal.proposal_id, trip.pending)  # not deleted by the refusal
        trip.preferences = Preferences(max_detour_seconds=300)  # the user corrects the limit
        route = store.confirm(trip, proposal.proposal_id, accept=True)
        self.assertEqual([s.place_id for s in route.stops], ["p1"])
        self.assertNotIn(proposal.proposal_id, trip.pending)

    def test_unknown_proposal_still_raises_keyerror(self):
        store = TripStore()
        with self.assertRaises(KeyError):
            store.confirm(_trip(store), "nope", accept=True)

    def test_decline_removes_proposal_without_changing_route(self):
        store = TripStore()
        trip = _trip(store)
        proposal = store.propose_stop(trip, _cand(detour=60))
        route = store.confirm(trip, proposal.proposal_id, accept=False)
        self.assertEqual(route.stops, [])
        self.assertNotIn(proposal.proposal_id, trip.pending)


class RouteReachesTheModel(unittest.TestCase):
    def test_context_has_origin_destination_and_confirmed_stops(self):
        store = TripStore()
        trip = _trip(store)
        trip.route.stops.append(_cand(detour=60))
        ctx = main.route_context(trip)["route"]
        self.assertEqual(ctx["origin"], {"lat": 40.74, "lng": -73.99})
        self.assertEqual(ctx["confirmed_stops"], [{"place_id": "p1", "name": "Sim Thai Kitchen", "detour_seconds": 60}])

    def test_no_route_yet(self):
        self.assertEqual(main.route_context(TripStore().get_or_create()), {"route": None})


class CandidatesAreReturned(unittest.TestCase):
    def test_places_become_unique_candidates_with_metadata(self):
        places = mock_tools.find_places("", max_detour_seconds=600)
        candidates = main.unique_candidates(places + places)  # duplicates collapse
        self.assertEqual(len(candidates), len(places))
        first = candidates[0]
        self.assertIsInstance(first, Candidate)
        self.assertEqual(first.place_id, places[0]["place_id"])
        self.assertEqual(first.detour_seconds, places[0]["detour_seconds"])
        self.assertEqual(first.inspection_grade, places[0]["inspection_grade"])
        self.assertEqual(first.location.lat, places[0]["lat"])


class RecordedTools(unittest.TestCase):
    def test_wrapper_keeps_name_doc_and_signature_and_records_results(self):
        sink = []
        wrapped = agent.recording_tool(mock_tools.find_places, sink.extend)
        self.assertEqual(wrapped.__name__, "find_places")
        self.assertEqual(wrapped.__doc__, mock_tools.find_places.__doc__)
        self.assertEqual(inspect.signature(wrapped), inspect.signature(mock_tools.find_places))
        result = wrapped("", max_detour_seconds=600)
        self.assertEqual(sink, result)
        self.assertTrue(sink)


class Concurrency(unittest.TestCase):
    def test_same_trip_shares_one_lock(self):
        self.assertIs(main.trip_lock("abc"), main.trip_lock("abc"))
        self.assertIsNot(main.trip_lock("abc"), main.trip_lock("def"))


if __name__ == "__main__":
    unittest.main()
