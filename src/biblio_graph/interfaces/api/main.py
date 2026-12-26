from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Annotated

from fastapi import APIRouter, FastAPI, HTTPException, Query, Request
from sqlalchemy import create_engine

from biblio_graph.analytics.application.catalog_overview import CatalogOverview
from biblio_graph.analytics.application.language_and_translation import LanguageAndTranslation
from biblio_graph.analytics.application.publication_trend import PublicationTrend
from biblio_graph.analytics.application.subjects_and_authors import AuthorWorkCount, SubjectWorkCount
from biblio_graph.analytics.infrastructure.postgres import (
    PostgresCatalogOverviewQuery, PostgresLanguageAndTranslationQuery,
    PostgresPublicationTrendQuery, PostgresSubjectsAndAuthorsQuery,
)
from biblio_graph.catalog.application.use_cases import GetWorkLanguageCoverage, WorkNotFoundError
from biblio_graph.catalog.application.work_discovery import GetWorkDetails, WorkBibliography, WorkSearchPage
from biblio_graph.catalog.domain.services import WorkLanguageService
from biblio_graph.catalog.domain.value_objects import WorkId
from biblio_graph.catalog.infrastructure.repositories.postgres import (
    PostgresEditionRepository, PostgresWorkRepository,
)
from biblio_graph.catalog.infrastructure.work_discovery import (
    PostgresWorkBibliographyQuery, PostgresWorkSearch,
)
from biblio_graph.infrastructure.database.config import get_database_url


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    engine = create_engine(
        get_database_url(),
        execution_options={"postgresql_readonly": True},
    )
    app.state.engine = engine
    try:
        yield
    finally:
        engine.dispose()


analytics = APIRouter(prefix="/api/v1/analytics", tags=["Analytics"])
catalog = APIRouter(prefix="/api/v1/catalog", tags=["Catalog"])


@analytics.get("/catalog-overview")
def get_catalog_overview(request: Request) -> CatalogOverview:
    with request.app.state.engine.connect() as connection:
        return PostgresCatalogOverviewQuery(connection).execute()


@analytics.get("/publication-trend")
def get_publication_trend(request: Request) -> PublicationTrend:
    with request.app.state.engine.connect() as connection:
        return PostgresPublicationTrendQuery(connection).execute()


@analytics.get("/languages")
def get_languages(request: Request) -> LanguageAndTranslation:
    with request.app.state.engine.connect() as connection:
        return PostgresLanguageAndTranslationQuery(connection).execute()


@analytics.get("/subjects")
def get_subjects(request: Request) -> tuple[SubjectWorkCount, ...]:
    with request.app.state.engine.connect() as connection:
        return PostgresSubjectsAndAuthorsQuery(connection).top_subjects()


@analytics.get("/subjects/{subject_key}/authors")
def get_subject_authors(request: Request, subject_key: str) -> tuple[AuthorWorkCount, ...]:
    with request.app.state.engine.connect() as connection:
        return PostgresSubjectsAndAuthorsQuery(connection).top_authors(subject_key)


@catalog.get("/works")
def search_works(
    request: Request,
    q: Annotated[str, Query(min_length=1)],
    page: Annotated[int, Query(ge=1, le=1_000_000)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> WorkSearchPage:
    if not q.strip():
        raise HTTPException(422, "Search query cannot be empty")
    with request.app.state.engine.connect() as connection:
        return PostgresWorkSearch(connection).search(q, page=page, page_size=page_size)


@dataclass(frozen=True, slots=True)
class LanguageCoverageResponse:
    language_codes: tuple[str, ...]
    language_count: int
    edition_count: int
    editions_without_language: int
    has_multilingual_evidence: bool


@dataclass(frozen=True, slots=True)
class WorkDetailsResponse:
    bibliography: WorkBibliography
    language_coverage: LanguageCoverageResponse


@catalog.get("/works/{work_key}")
def get_work_details(request: Request, work_key: str) -> WorkDetailsResponse:
    try:
        work_id = WorkId(f"/works/{work_key}")
    except ValueError as error:
        raise HTTPException(422, str(error)) from error

    with request.app.state.engine.connect() as connection:
        query = GetWorkDetails(
            PostgresWorkBibliographyQuery(connection),
            GetWorkLanguageCoverage(
                PostgresWorkRepository(connection),
                PostgresEditionRepository(connection),
                WorkLanguageService(),
            ),
        )
        try:
            details = query.execute(work_id)
        except WorkNotFoundError as error:
            raise HTTPException(404, str(error)) from error

    coverage = details.language_coverage
    return WorkDetailsResponse(
        bibliography=details.bibliography,
        language_coverage=LanguageCoverageResponse(
            language_codes=tuple(sorted(code.value for code in coverage.language_codes)),
            language_count=coverage.language_count,
            edition_count=coverage.edition_count,
            editions_without_language=coverage.editions_without_language,
            has_multilingual_evidence=coverage.has_multilingual_evidence,
        ),
    )


app = FastAPI(title="BiblioGraph", lifespan=lifespan)
app.include_router(analytics)
app.include_router(catalog)
