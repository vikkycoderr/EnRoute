# Credentials

Keys live only in `modules/enroute-waypoint/.env` (git-ignored) or your shell. Never commit them.

| Variable | Who needs it | How to get it |
|---|---|---|
| `AWS_REGION`, `BEDROCK_MODEL_ID` | Person 1, Person 3 | AWS console → Bedrock → Model access: request a model that supports tool use and images (e.g. a Claude model). Use its model ID or inference-profile ID (e.g. `us.anthropic...`) as `BEDROCK_MODEL_ID`. |
| AWS credentials | Person 1, Person 3 | `aws configure --profile waypoint` (IAM user with `bedrock:InvokeModel` and `bedrock:Converse`), then `AWS_PROFILE=waypoint`. Set a billing alert. |
| `GOOGLE_MAPS_API_KEY` | Person 2 | Google Cloud console: enable Routes API and Places API (New); restrict the key to those APIs. |
| `E2B_API_KEY` | per spec | e2b.dev dashboard. |
| `MTA_API_KEY` | per spec | api.mta.info. |

Check Bedrock works: `python3 -m backend.agent` (from this folder, after `pip install -r requirements.txt` and loading `.env`).
Without these keys the server still starts; `/chat` answers 503 and `/health` shows `bedrock_configured: false`.
