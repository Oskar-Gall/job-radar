"""Wspólne dane testowe. Dane imitują rzeczywiste odpowiedzi API."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import pytest

from job_radar.modele import Oferta


@pytest.fixture
def dane_remotive() -> dict[str, Any]:
    return {
        "job-count": 2,
        "jobs": [
            {
                "id": 101,
                "url": "https://remotive.com/remote-jobs/software-dev/backend-101",
                "title": " Backend Engineer ",
                "company_name": "Acme",
                "tags": ["python", "aws"],
                "publication_date": "2026-12-01T10:00:00",
                "candidate_required_location": "Europe",
                "salary": "$80k - $100k",
                "description": "<p>We use <b>Python</b> &amp; FastAPI.</p>",
            },
            {
                "id": 102,
                "url": "https://remotive.com/remote-jobs/software-dev/frontend-102",
                "title": "Frontend Engineer",
                "company_name": "Beta",
                "tags": [],
                "publication_date": "2026-12-02T09:30:00",
                "candidate_required_location": "",
                "salary": "",
                "description": "<p>TypeScript and React.</p>",
            },
        ],
    }


@pytest.fixture
def strona_arbeitnow() -> dict[str, Any]:
    return {
        "data": [
            {
                "slug": "data-engineer-berlin-1",
                "company_name": "Gamma GmbH",
                "title": "Data Engineer (m/w/d)",
                "description": "<p>Python, Airflow, PostgreSQL</p>",
                "remote": False,
                "url": "https://www.arbeitnow.com/jobs/companies/gamma/data-engineer-berlin-1",
                "tags": ["Data"],
                "job_types": ["full time"],
                "location": "Berlin",
                "created_at": 1764583200,
            }
        ],
        "links": {"next": None},
    }


def utworz_oferte(**nadpisania: Any) -> Oferta:
    """Tworzy poprawną ofertę; przekazanie argumentów zmienia tylko potrzebne pola."""
    wartosci_domyslne: dict[str, Any] = {
        "zrodlo": "test",
        "id_zrodla": "1",
        "tytul": "Python Developer",
        "firma": "Acme",
        "adres": "https://example.com/1",
        "lokalizacja": "Remote",
        "zdalna": True,
        "opublikowano": datetime(2026, 12, 1, tzinfo=UTC),
        "tagi": (),
        "opis": "",
    }
    return Oferta(**(wartosci_domyslne | nadpisania))
