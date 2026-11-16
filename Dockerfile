# VerseNet API + pages, for Google Cloud Run.
#
# The image holds only what the API needs at run time: the FastAPI code and the
# three HTML pages. The database is not in the image; the API reaches Neo4j
# AuraDB through NEO4J_URI / NEO4J_USERNAME / NEO4J_PASSWORD, which Cloud Run
# supplies as environment variables (see docs/guide/deployment.md).
FROM python:3.13-slim

WORKDIR /app

COPY requirements-api.txt .
RUN pip install --no-cache-dir -r requirements-api.txt

COPY src/cross_reference/api src/cross_reference/api
COPY src/cross_reference/viz src/cross_reference/viz

# Cloud Run tells the container which port to listen on through $PORT.
ENV PORT=8080
CMD ["sh", "-c", "exec uvicorn src.cross_reference.api.server:app --host 0.0.0.0 --port ${PORT}"]
