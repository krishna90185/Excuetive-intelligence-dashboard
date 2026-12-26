from dataclasses import dataclass, field


@dataclass
class Finding:
    title: str
    detail: str
    metrics: list[dict] = field(default_factory=list)
    evidence: list[dict] = field(default_factory=list)
    assumptions: list[str] = field(default_factory=list)
    limitations: list[str] = field(default_factory=list)
    confidence: float | None = None


@dataclass
class Proposal:
    key: str  # same key on a later run means the same proposal
    category: str
    title: str
    description: str
    priority: str
    metrics: list[dict]
    evidence: list[dict]
    assumptions: list[str]
    expected_impact: str
    limitations: list[str] = field(default_factory=list)
    confidence: float | None = None
    department_id: int | None = None
    monthly_cost: float | None = None
    extra: dict = field(default_factory=dict)


@dataclass
class Output:
    findings: list[Finding] = field(default_factory=list)
    proposals: list[Proposal] = field(default_factory=list)


def confidence(sample_size: int) -> float | None:
    """Data coverage only: more underlying records, more confidence. None with no records."""
    if sample_size <= 0:
        return None
    return 0.4 if sample_size < 30 else 0.6 if sample_size < 100 else 0.8


def metric(name: str, value, unit: str = "") -> dict:
    return {"name": name, "value": value, "unit": unit}


def evidence(source: str, ids: list[int]) -> dict:
    return {"source": source, "record_count": len(ids), "record_ids": list(ids)[:100]}
