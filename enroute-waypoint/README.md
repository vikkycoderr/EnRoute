# enroute-waypoint (NYC Waypoint)

A walking companion that finds independent businesses along your route (Ask), helps from one photo (See), and suggests nearby spots as you walk (Discover). Spec: [specs/enroute.md](../../specs/enroute.md).

- **Backend (Person 1):** `backend/` — FastAPI, Deep Agents on AWS Bedrock, in-memory trip state.
- **Navigation (Person 2):** `navigation/` · **Intelligence (Person 3):** `intelligence/` · **Frontend (Person 4):** `frontend/`.
- Contracts: [docs/api-contracts.md](docs/api-contracts.md) · Keys: [docs/credentials.md](docs/credentials.md).

## Run it

Python 3.11+.

```bash
cd modules/enroute-waypoint
pip install -r requirements.txt
cp .env.example .env   # fill in, then: set -a; . ./.env; set +a
python3 -m backend.agent "Find an independent Thai place under a 5 minute detour"
uvicorn backend.main:app --reload --port 8000
```

Tests need no keys or packages: `python3 scripts/test.py` from the repository root.

## Safety

- Messages and tool results go to AWS Bedrock. Photos and location history are not stored; trips live in memory only.
- The route changes only after the user confirms (`/trips/{id}/confirm`).
- Tools are mocks labelled `simulated` until the real navigation and vision tools land.
