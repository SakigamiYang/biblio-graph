FROM python:3.12-slim AS build

COPY --from=ghcr.io/astral-sh/uv:0.13.7 /uv /usr/local/bin/uv

WORKDIR /app

COPY pyproject.toml uv.lock ./

RUN uv sync --frozen --no-dev --no-install-project --no-cache

FROM python:3.12-slim AS runtime
WORKDIR /app
COPY --from=build /app/.venv ./.venv

COPY src/ ./src/

ENV PYTHONPATH=/app/src
ENV PATH="/app/.venv/bin:$PATH"
ENV HOME=/tmp
USER 10001:10001

FROM runtime AS dashboard
EXPOSE 8501
CMD ["streamlit", "run", "src/biblio_graph/interfaces/dashboard/app.py", "--server.address=0.0.0.0", "--server.headless=true", "--browser.gatherUsageStats=false"]

FROM runtime AS api

EXPOSE 8000

CMD ["uvicorn", "biblio_graph.interfaces.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
