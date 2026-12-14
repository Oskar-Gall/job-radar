"""Wyszukuje nazwy technologii w tekstach ofert pracy.

To celowo prosty punkt wyjścia: słownik wzorców regex zapisanych ręcznie.
Ma znane ograniczenia, np. słowo "react" jako czasownik albo "spark" jako rzeczownik.
W kolejnych etapach można zastąpić go ekstraktorem LLM i zmierzyć, który działa lepiej.
"""

from __future__ import annotations

import re

# Nazwa kanoniczna -> regex, dopasowanie bez rozróżniania wielkości liter,
# tylko na pełnych słowach.
WZORCE_UMIEJETNOSCI: dict[str, str] = {
    # Ekosystem Python
    "Python": r"python\d?",
    "Django": r"django",
    "FastAPI": r"fast\s?api",
    "Flask": r"flask",
    "Pandas": r"pandas",
    "NumPy": r"numpy",
    "PyTorch": r"pytorch",
    "TensorFlow": r"tensorflow",
    "scikit-learn": r"scikit[- ]learn|sklearn",
    # AI
    "LLM": r"llms?|large language models?",
    "RAG": r"rag|retrieval[- ]augmented generation",
    "LangChain": r"langchain",
    "Machine Learning": r"machine learning|ml",
    # Dane
    "SQL": r"sql",
    "PostgreSQL": r"postgres(?:ql)?",
    "MySQL": r"mysql",
    "MongoDB": r"mongo(?:db)?",
    "Redis": r"redis",
    "Airflow": r"airflow",
    "Spark": r"pyspark|apache spark",
    "Kafka": r"kafka",
    # Infrastruktura
    "Docker": r"docker",
    "Kubernetes": r"kubernetes|k8s",
    "AWS": r"aws|amazon web services",
    "GCP": r"gcp|google cloud",
    "Azure": r"azure",
    "Terraform": r"terraform",
    "Linux": r"linux",
    "Git": r"git",
    "CI/CD": r"ci\s?/\s?cd|github actions|gitlab ci",
    # Bezpieczeństwo
    "Security": r"(?:cyber)?security|information security|infosec",
    "SIEM": r"siem",
    "Splunk": r"splunk",
    "Sentinel": r"sentinel",
    "OSCP": r"oscp",
    "Cloud": r"cloud|chmura",
    # API
    "REST API": r"rest(?:ful)?\s+apis?|restful",
    "GraphQL": r"graphql",
    # Inne języki
    "JavaScript": r"javascript",
    "TypeScript": r"typescript",
    "React": r"react\.?js|react",
    "Java": r"java",
    "Go": r"golang",
    "Rust": r"rust",
}

# "Słowo" może zawierać + # . /, dlatego np. PostgreSQL nie jest liczone jako SQL,
# a JavaScript nie jest liczony jako Java.
_PRZED = r"(?<![\w+#])"
_PO = r"(?![\w+#])"

_SKOMPILOWANE: dict[str, re.Pattern[str]] = {
    nazwa: re.compile(f"{_PRZED}(?:{wzorzec}){_PO}", re.IGNORECASE)
    for nazwa, wzorzec in WZORCE_UMIEJETNOSCI.items()
}


def wyodrebnij_umiejetnosci(tekst: str) -> set[str]:
    """Zwraca nazwy wszystkich umiejętności wspomnianych w tekście."""
    return {nazwa for nazwa, wzorzec in _SKOMPILOWANE.items() if wzorzec.search(tekst)}
