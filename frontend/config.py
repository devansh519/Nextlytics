"""
Central configuration for the Nexlytics frontend.

Keeping this isolated means the API base URL (and any future settings,
like request timeouts or feature flags) can be changed in one place
without touching UI or client code.
"""

import os

# FastAPI backend base URL. Override with the NEXLYTICS_API_URL env var
# when deploying (e.g. staging vs production backend).
API_BASE_URL = os.getenv(
    "NEXLYTICS_API_URL",
    "http://127.0.0.1:8000",
)

# Endpoint paths, kept separate from the base URL so they're easy to
# update if the backend's routing changes.
UPLOAD_ENDPOINT = "/api/v1/datasets/upload"
QUERY_ENDPOINT = "/api/v1/analysis/query"

# Seconds to wait before giving up on a request. Analysis can involve
# multi-step agent execution, so this is generous on purpose.
UPLOAD_TIMEOUT_S = 30
QUERY_TIMEOUT_S = 120

APP_TITLE = "Nexlytics"
APP_TAGLINE = "Your AI-native data analyst"
