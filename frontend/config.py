import os


# Backend URL
#
# Local development:
#   http://localhost:8000
#
# Docker Compose:
#   http://backend:8000
#
# Render:
#   https://your-nexlytics-backend.onrender.com
API_BASE_URL = os.getenv(
    "NEXTLYTICS_API_URL",
    "http://localhost:8000",
)


# Endpoint paths, kept separate from the base URL so they're easy to
# update if the backend's routing changes.
UPLOAD_ENDPOINT = "/api/v1/datasets/upload"
QUERY_ENDPOINT = "/api/v1/analysis/query"


# Seconds to wait before giving up on a request.
# Analysis can involve multi-step agent execution, so this is generous.
UPLOAD_TIMEOUT_S = 30
QUERY_TIMEOUT_S = 120


APP_TITLE = "Nexlytics"
APP_TAGLINE = "Your AI-native data analyst"