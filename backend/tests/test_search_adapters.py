from __future__ import annotations

import asyncio
from typing import Self

import httpx
import pytest

from people_crm.search.adapters import (
    BRAVE_SEARCH_URL,
    REDDIT_SEARCH_URL,
    REDDIT_TOKEN_URL,
    X_RECENT_SEARCH_URL,
    BraveSearchAdapter,
    ProviderNotConfiguredError,
    RedditOAuthSearchAdapter,
    XRecentSearchAdapter,
)
from people_crm.search.people import _provider_error


class FakeResponse:
    def __init__(self, payload: dict, status_code: int = 200) -> None:
        self._payload = payload
        self.status_code = status_code

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            request = httpx.Request("GET", "https://provider.invalid")
            response = httpx.Response(self.status_code, request=request)
            raise httpx.HTTPStatusError("provider failure", request=request, response=response)

    def json(self) -> dict:
        return self._payload


class FakeClient:
    def __init__(self, responses: list[FakeResponse]) -> None:
        self.responses = iter(responses)
        self.calls: list[tuple[str, str, dict]] = []
        self.client_kwargs: dict = {}

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *_: object) -> None:
        return None

    async def get(self, url: str, **kwargs: object) -> FakeResponse:
        self.calls.append(("GET", url, kwargs))
        return next(self.responses)

    async def post(self, url: str, **kwargs: object) -> FakeResponse:
        self.calls.append(("POST", url, kwargs))
        return next(self.responses)


def factory_for(client: FakeClient):
    def factory(**kwargs: object) -> FakeClient:
        client.client_kwargs = kwargs
        return client

    return factory


def test_brave_normalizes_web_results() -> None:
    client = FakeClient(
        [
            FakeResponse(
                {
                    "web": {
                        "results": [
                            {
                                "title": "Ana Torres | Example",
                                "url": "https://example.com/ana",
                                "description": "  Public mention  ",
                                "age": "2 days ago",
                            }
                        ]
                    }
                }
            )
        ]
    )
    results = asyncio.run(BraveSearchAdapter("secret", client_factory=factory_for(client)).search("Ana Torres", 5))

    assert results == [
        {
            "source": "brave",
            "external_id": "https://example.com/ana",
            "name": "Ana Torres | Example",
            "description": "Public mention",
            "url": "https://example.com/ana",
            "published_at": "2 days ago",
            "verification_status": "unreviewed",
            "result_type": "web_page",
        }
    ]
    assert client.calls[0][1] == BRAVE_SEARCH_URL
    assert client.client_kwargs["headers"]["X-Subscription-Token"] == "secret"


def test_x_escapes_query_and_normalizes_author() -> None:
    client = FakeClient(
        [
            FakeResponse(
                {
                    "data": [
                        {"id": "123", "text": "Hello", "author_id": "u1", "created_at": "2026-12-07T00:00:00Z"}
                    ],
                    "includes": {"users": [{"id": "u1", "name": "Ana", "username": "ana"}]},
                }
            )
        ]
    )
    results = asyncio.run(XRecentSearchAdapter("bearer", client_factory=factory_for(client)).search('Ana" OR from:anyone', 1))

    assert results[0]["url"] == "https://x.com/ana/status/123"
    assert results[0]["source"] == "x"
    assert '"Ana\\" OR from:anyone"' in client.calls[0][2]["params"]["query"]
    assert client.calls[0][1] == X_RECENT_SEARCH_URL


def test_reddit_uses_oauth_token_and_normalizes_post() -> None:
    client = FakeClient(
        [
            FakeResponse({"access_token": "access-token"}),
            FakeResponse(
                {
                    "data": {
                        "children": [
                            {
                                "data": {
                                    "id": "abc",
                                    "title": "A post",
                                    "selftext": "body",
                                    "permalink": "/r/test/comments/abc/a_post/",
                                    "author": "ana",
                                    "subreddit": "test",
                                }
                            }
                        ]
                    }
                }
            ),
        ]
    )
    results = asyncio.run(
        RedditOAuthSearchAdapter(
            "client-id", "client-secret", "crm-test/0.1 by test", client_factory=factory_for(client)
        ).search("Ana", 1)
    )

    assert results[0]["url"] == "https://www.reddit.com/r/test/comments/abc/a_post/"
    assert client.calls[0][0:2] == ("POST", REDDIT_TOKEN_URL)
    assert client.calls[1][0:2] == ("GET", REDDIT_SEARCH_URL)
    assert client.calls[1][2]["headers"]["Authorization"] == "Bearer access-token"


def test_missing_secret_is_sanitized() -> None:
    async def missing_secret() -> None:
        with pytest.raises(ProviderNotConfiguredError):
            await BraveSearchAdapter(None).search("Ana")

    asyncio.run(missing_secret())

    timeout = httpx.ReadTimeout("secret-token-must-not-appear", request=httpx.Request("GET", "https://provider.invalid"))
    assert _provider_error("brave", timeout) == {
        "provider": "brave",
        "error": "timeout",
        "detail": "El proveedor agotó el tiempo de espera",
    }
    assert "secret-token" not in str(_provider_error("brave", timeout))
