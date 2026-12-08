"""HTTP adapters for external people and mention search providers.

Adapters deliberately return plain dictionaries because these values are sent through the
existing API boundary. Provider-specific response shapes stay inside this module.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import httpx

DEFAULT_USER_AGENT = "PeopleIntelligenceCRM/0.1"
BRAVE_SEARCH_URL = "https://api.search.brave.com/res/v1/web/search"
X_RECENT_SEARCH_URL = "https://api.x.com/2/tweets/search/recent"
REDDIT_TOKEN_URL = "https://www.reddit.com/api/v1/access_token"
REDDIT_SEARCH_URL = "https://oauth.reddit.com/search"

HttpClientFactory = Callable[..., httpx.AsyncClient]


class ProviderNotConfiguredError(RuntimeError):
    """Raised when a provider cannot be used because its secret is missing."""


def _clean_text(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    text = " ".join(value.split())
    return text or None


def _mapping(value: Any, provider: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise TypeError(f"{provider} returned an invalid JSON object")
    return value


def _limit(value: int) -> int:
    return max(1, min(value, 20))


def _x_query(query: str) -> str:
    """Search the literal query and do not allow user input to add X operators."""
    escaped = query.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}" -is:retweet'


@dataclass(frozen=True)
class BraveSearchAdapter:
    api_key: str | None
    timeout_seconds: float = 8.0
    user_agent: str = DEFAULT_USER_AGENT
    client_factory: HttpClientFactory = httpx.AsyncClient

    async def search(self, query: str, limit: int = 5) -> list[dict[str, Any]]:
        if not self.api_key:
            raise ProviderNotConfiguredError("Brave Search API key is not configured")

        headers = {
            "Accept": "application/json",
            "Accept-Encoding": "gzip",
            "User-Agent": self.user_agent,
            "X-Subscription-Token": self.api_key,
        }
        params = {"q": query, "count": _limit(limit), "search_lang": "en"}
        async with self.client_factory(timeout=self.timeout_seconds, headers=headers) as client:
            response = await client.get(BRAVE_SEARCH_URL, params=params)
            response.raise_for_status()
            payload = _mapping(response.json(), "Brave")

        web = payload.get("web") or {}
        if not isinstance(web, dict):
            raise TypeError("Brave returned an invalid web object")
        rows = web.get("results", [])
        if not isinstance(rows, list):
            raise TypeError("Brave returned an invalid results collection")
        return [
            {
                "source": "brave",
                "external_id": row.get("url"),
                "name": _clean_text(row.get("title")) or query,
                "description": _clean_text(row.get("description")),
                "url": row.get("url"),
                "published_at": row.get("age") or row.get("page_age"),
                "verification_status": "unreviewed",
                "result_type": "web_page",
            }
            for row in rows[: _limit(limit)]
            if isinstance(row, dict) and isinstance(row.get("url"), str)
        ]


@dataclass(frozen=True)
class XRecentSearchAdapter:
    bearer_token: str | None
    timeout_seconds: float = 8.0
    user_agent: str = DEFAULT_USER_AGENT
    client_factory: HttpClientFactory = httpx.AsyncClient

    async def search(self, query: str, limit: int = 5) -> list[dict[str, Any]]:
        if not self.bearer_token:
            raise ProviderNotConfiguredError("X API bearer token is not configured")

        headers = {
            "Authorization": f"Bearer {self.bearer_token}",
            "User-Agent": self.user_agent,
        }
        params = {
            "query": _x_query(query),
            "max_results": max(10, _limit(limit)),
            "tweet.fields": "author_id,created_at,lang,public_metrics",
            "expansions": "author_id",
            "user.fields": "name,username,description",
        }
        async with self.client_factory(timeout=self.timeout_seconds, headers=headers) as client:
            response = await client.get(X_RECENT_SEARCH_URL, params=params)
            response.raise_for_status()
            payload = _mapping(response.json(), "X")

        includes = payload.get("includes") or {}
        if not isinstance(includes, dict):
            raise TypeError("X returned an invalid includes object")
        users = {
            user.get("id"): user
            for user in includes.get("users", [])
            if isinstance(user, dict) and user.get("id")
        }
        rows = payload.get("data", [])
        if not isinstance(rows, list):
            raise TypeError("X returned an invalid results collection")

        results: list[dict[str, Any]] = []
        for row in rows[: _limit(limit)]:
            if not isinstance(row, dict) or not row.get("id"):
                continue
            author = users.get(row.get("author_id"), {})
            username = author.get("username")
            tweet_id = str(row["id"])
            results.append(
                {
                    "source": "x",
                    "external_id": tweet_id,
                    "name": _clean_text(author.get("name")) or username or query,
                    "description": _clean_text(row.get("text")),
                    "url": f"https://x.com/{username}/status/{tweet_id}" if username else None,
                    "published_at": row.get("created_at"),
                    "author_username": username,
                    "language": row.get("lang"),
                    "public_metrics": row.get("public_metrics", {}),
                    "verification_status": "unreviewed",
                    "result_type": "social_post",
                }
            )
        return results


@dataclass
class RedditOAuthSearchAdapter:
    client_id: str | None
    client_secret: str | None
    user_agent: str
    timeout_seconds: float = 8.0
    client_factory: HttpClientFactory = httpx.AsyncClient
    _access_token: str | None = None

    async def _token(self, client: httpx.AsyncClient) -> str:
        if not self.client_id or not self.client_secret:
            raise ProviderNotConfiguredError("Reddit OAuth credentials are not configured")
        response = await client.post(
            REDDIT_TOKEN_URL,
            auth=(self.client_id, self.client_secret),
            data={"grant_type": "client_credentials"},
        )
        response.raise_for_status()
        payload = _mapping(response.json(), "Reddit")
        token = payload.get("access_token")
        if not isinstance(token, str) or not token:
            raise ValueError("Reddit returned no access token")
        return token

    async def search(self, query: str, limit: int = 5) -> list[dict[str, Any]]:
        if not self.client_id or not self.client_secret:
            raise ProviderNotConfiguredError("Reddit OAuth credentials are not configured")
        headers = {"User-Agent": self.user_agent}
        async with self.client_factory(timeout=self.timeout_seconds, headers=headers) as client:
            token = self._access_token or await self._token(client)
            self._access_token = token
            response = await client.get(
                REDDIT_SEARCH_URL,
                headers={"Authorization": f"Bearer {token}", "User-Agent": self.user_agent},
                params={"q": query, "limit": _limit(limit), "sort": "relevance", "t": "all"},
            )
            response.raise_for_status()
        payload = _mapping(response.json(), "Reddit")

        data = payload.get("data") or {}
        if not isinstance(data, dict):
            raise TypeError("Reddit returned an invalid data object")
        children = data.get("children", [])
        if not isinstance(children, list):
            raise TypeError("Reddit returned an invalid results collection")
        results: list[dict[str, Any]] = []
        for child in children[: _limit(limit)]:
            row = child.get("data", {}) if isinstance(child, dict) else {}
            if not isinstance(row, dict) or not row.get("id"):
                continue
            permalink = row.get("permalink")
            results.append(
                {
                    "source": "reddit",
                    "external_id": str(row["id"]),
                    "name": _clean_text(row.get("title")) or query,
                    "description": _clean_text(row.get("selftext")),
                    "url": f"https://www.reddit.com{permalink}" if permalink else row.get("url"),
                    "published_at": row.get("created_utc"),
                    "author_username": row.get("author"),
                    "subreddit": row.get("subreddit"),
                    "verification_status": "unreviewed",
                    "result_type": "social_post",
                }
            )
        return results
