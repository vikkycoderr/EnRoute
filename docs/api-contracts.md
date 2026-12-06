# API contracts (v0.1)

Source of truth in code: `backend/schemas.py`. Change it there and here together, in one commit.

## HTTP (frontend → backend, local FastAPI on :8000)

| Method | Path | Body | Returns |
|---|---|---|---|
| GET | `/health` | | `{ok, bedrock_configured}` |
| POST | `/chat` | `ChatRequest {message, trip_id?, origin?, destination?, preferences?}` | `ChatResponse {trip_id, reply, candidates[], pending?}` |
| POST | `/trips/{trip_id}/confirm` | `{proposal_id, accept}` | updated `Route` (404 unknown proposal, 409 over detour limit) |
| GET | `/trips/{trip_id}` | | `{trip_id, preferences, route, pending[]}` |

The route changes only through `/confirm`. `pending` in a chat reply means "show a confirm card".

## Agent tools (backend → navigation/ and intelligence/)

Mocks with these exact names live in `backend/mock_tools.py`. Real ones must keep name, arguments and return keys, and a docstring (the model reads it).

| Tool | Owner | Args | Returns |
|---|---|---|---|
| `get_route` | Person 2 | origin_lat, origin_lng, dest_lat, dest_lng | `{duration_seconds, distance_meters, steps[], source}` |
| `find_places` | Person 2 | query, cuisine?, max_detour_seconds, exclude_chains | ≤3 × `{place_id, name, cuisine, lat, lng, rating, detour_seconds, inspection_grade, inspection_date, is_known_chain, municipal_data_available, source}` |
| `get_municipal_data` | Person 2 | place_name | `{inspection_grade?, inspection_date?, municipal_data_available, source}` |
| `calculate_detour` | Person 2 (pure) | direct, first_leg, second_leg seconds | int seconds |
| `analyze_photo` | Person 3 | photo_id, next_instruction | `{street_names[], landmarks[], supports_guidance, guidance, source}` |
| `find_similar_places` | Person 3 | reference_name | list like `find_places` |
| `propose_stop` | Person 1 | place_id, name, lat, lng, detour_seconds | text; creates a pending proposal |

`source` is one of `nyc-dohmh+google-places`, `google-places`, `simulated`.
