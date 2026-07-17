from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

import httpx


@dataclass(frozen=True)
class SecPayload:
    uri: str
    content: bytes
    media_type: str
    retrieved_at: datetime


class SecClient:
    """Small SEC data API client with explicit caller identification."""

    data_base_url = "https://data.sec.gov"
    files_base_url = "https://www.sec.gov/files"

    def __init__(
        self,
        contact: str,
        *,
        timeout_seconds: float = 30.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        if "@" not in contact or len(contact.strip()) < 8:
            raise ValueError(
                "SEC contact must be a descriptive User-Agent containing a contact address"
            )
        self._client = httpx.Client(
            timeout=timeout_seconds,
            transport=transport,
            follow_redirects=True,
            headers={
                "User-Agent": contact.strip(),
                "Accept-Encoding": "gzip, deflate",
                "Accept": "application/json",
            },
        )

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> SecClient:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    @staticmethod
    def normalize_cik(cik: str) -> str:
        digits = cik.strip().lstrip("0") or "0"
        if not digits.isdigit() or len(digits) > 10:
            raise ValueError("CIK must contain at most 10 digits")
        return digits.zfill(10)

    def _get(self, uri: str) -> SecPayload:
        response = self._client.get(uri)
        response.raise_for_status()
        return SecPayload(
            uri=str(response.url),
            content=response.content,
            media_type=response.headers.get("content-type", "application/json").split(";")[0],
            retrieved_at=datetime.now(UTC),
        )

    def submissions(self, cik: str) -> SecPayload:
        normalized = self.normalize_cik(cik)
        return self._get(f"{self.data_base_url}/submissions/CIK{normalized}.json")

    def company_facts(self, cik: str) -> SecPayload:
        normalized = self.normalize_cik(cik)
        return self._get(f"{self.data_base_url}/api/xbrl/companyfacts/CIK{normalized}.json")

    def company_tickers(self) -> SecPayload:
        return self._get(f"{self.files_base_url}/company_tickers.json")
