from __future__ import annotations

import pytest

from job_radar.umiejetnosci import wyodrebnij_umiejetnosci


@pytest.mark.parametrize(
    ("tekst", "oczekiwane"),
    [
        ("Senior Python developer", {"Python"}),
        ("python3, FastAPI and Fast API", {"Python", "FastAPI"}),
        ("Experience with PostgreSQL", {"PostgreSQL"}),
        ("JavaScript frontend", {"JavaScript"}),
        ("Java and JavaScript", {"Java", "JavaScript"}),
        ("We host code on GitHub", set()),
        ("Kubernetes (k8s) on AWS", {"Kubernetes", "AWS"}),
        ("CI/CD with GitHub Actions", {"CI/CD"}),
        ("Building RAG with LLMs", {"RAG", "LLM"}),
        ("Golang microservices", {"Go"}),
        ("A good sense of trust", set()),
        ("Pandas, NumPy, scikit-learn", {"Pandas", "NumPy", "scikit-learn"}),
        ("SIEM with Splunk and Sentinel", {"SIEM", "Splunk", "Sentinel"}),
        ("OSCP on cloud / w chmurze", {"OSCP", "Cloud"}),
    ],
)
def test_wyodrebnia_umiejetnosci(tekst: str, oczekiwane: set[str]) -> None:
    assert wyodrebnij_umiejetnosci(tekst) == oczekiwane


def test_wyodrebnia_umiejetnosci_bez_roznicy_liter() -> None:
    assert wyodrebnij_umiejetnosci("DOCKER and docker and Docker") == {"Docker"}


def test_wyodrebnia_umiejetnosci_z_pustego_tekstu() -> None:
    assert wyodrebnij_umiejetnosci("") == set()
