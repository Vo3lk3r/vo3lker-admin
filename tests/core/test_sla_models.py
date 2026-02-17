from __future__ import annotations

import pytest

from src.agents.sla_models import AgreementStatus, ServiceAgreement


def test_service_agreement_normalizes_fields():
    ag = ServiceAgreement(
        id=" a1 ",
        provider_swarm="p",
        consumer_swarm="c",
        service_type="capability",
        service_id="svc",
        price="-5",
        deadline="2026-12-01",
        metrics_target=None,
        status="completed",
        compliance_score="9",
        performance_history="bad",
    )
    assert ag.id == "a1"
    assert ag.price == 0.0
    assert ag.status == AgreementStatus.COMPLETED
    assert ag.metrics_target == {}
    assert ag.compliance_score == 1.0
    assert ag.performance_history == []


def test_service_agreement_defaults_invalid_status_to_active():
    ag = ServiceAgreement(
        id="a2",
        provider_swarm="p",
        consumer_swarm="c",
        service_type="resource",
        service_id="ord1",
        price=1,
        deadline="2026-12-01",
        metrics_target={},
        status="unknown",
    )
    assert ag.status == AgreementStatus.ACTIVE


def test_service_agreement_requires_core_fields():
    with pytest.raises(ValueError):
        ServiceAgreement(
            id="",
            provider_swarm="p",
            consumer_swarm="c",
            service_type="resource",
            service_id="ord1",
            price=1,
            deadline="2026-12-01",
            metrics_target={},
        )
