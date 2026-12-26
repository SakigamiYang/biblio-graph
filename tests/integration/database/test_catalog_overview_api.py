import asyncio

import httpx
import pytest

from biblio_graph.infrastructure.database.config import get_database_url
from biblio_graph.interfaces.api import main

pytestmark = pytest.mark.database
PATH = "/api/v1/analytics/catalog-overview"


def test_catalog_overview_api_reads_and_serializes_catalog(monkeypatch):
    test_url = get_database_url(testing=True)
    monkeypatch.setattr(main, "get_database_url", lambda: test_url)

    async def check_endpoint():
        async with (
            main.lifespan(main.app),
            httpx.AsyncClient(
                transport=httpx.ASGITransport(app=main.app),
                base_url="http://test",
            ) as client,
        ):
            response = await client.get(PATH)

            assert response.status_code == 200
            assert response.json() == {
                "work_count": 0,
                "edition_count": 0,
                "author_count": 0,
                "publisher_count": 0,
                "editions_per_work": {
                    "without_editions": 0,
                    "one_edition": 0,
                    "two_to_five_editions": 0,
                    "six_or_more_editions": 0,
                },
            }
            assert (await client.post(PATH)).status_code == 405

            analytics = "/api/v1/analytics"
            trend = await client.get(f"{analytics}/publication-trend")
            assert trend.status_code == 200
            assert trend.json() == {
                "editions_by_year": [], "missing_date_count": 0, "unparseable_date_count": 0,
            }
            languages = await client.get(f"{analytics}/languages")
            assert languages.status_code == 200
            empty_distribution = {
                "languages": [], "undetermined_count": 0,
                "multiple_languages_count": 0, "missing_count": 0,
            }
            assert languages.json() == {
                "publication": empty_distribution, "translation_source": empty_distribution,
            }
            for path in (f"{analytics}/subjects", f"{analytics}/subjects/unknown/authors"):
                response = await client.get(path)
                assert response.status_code == 200
                assert response.json() == []

            works = "/api/v1/catalog/works"
            search = await client.get(works, params={"q": "Test"})
            assert search.status_code == 200
            assert search.json() == {"works": [], "page": 1, "page_size": 20, "has_next": False}
            assert (await client.get(works, params={"q": " "})).status_code == 422
            assert (await client.get(works, params={"q": "Test", "page": 0})).status_code == 422
            assert (await client.get(f"{works}/invalid")).status_code == 422
            assert (await client.get(f"{works}/OL900000009W")).status_code == 404

    asyncio.run(check_endpoint())
