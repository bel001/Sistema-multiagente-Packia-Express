from app.automation.agents import ClassifierAgent, RiskAssessmentAgent
from app import models

class DummyDB:
    def add(self, *_args, **_kwargs): pass
    def query(self, *_args, **_kwargs):
        class Q:
            def filter(self, *a, **k): return self
            def count(self): return 0
            def order_by(self, *a, **k): return self
            def first(self): return None
        return Q()


def test_classifier_small_package():
    pkg = models.Package(code="PKIA-T1", customer_id=1, recipient_name="A", recipient_phone="1", origin_address="A", origin_city="Lima", destination_address="B", destination_city="Trujillo", weight=1, length=10, width=10, height=10, priority="normal", content_type="General")
    pkg.volume = 1000
    import asyncio
    out = asyncio.run(ClassifierAgent().run(DummyDB(), pkg))
    assert out["classification"] == "Paquete pequeño"
    assert out["dispatch_channel"] == "Canal regular"


def test_classifier_urgent_fast_channel():
    pkg = models.Package(code="PKIA-T2", customer_id=1, recipient_name="A", recipient_phone="1", origin_address="A", origin_city="Lima", destination_address="B", destination_city="Trujillo", weight=1, length=30, width=20, height=20, priority="urgente", content_type="General")
    pkg.volume = 12000
    import asyncio
    out = asyncio.run(ClassifierAgent().run(DummyDB(), pkg))
    assert out["classification"] == "Paquete mediano"
    assert out["dispatch_channel"] == "Canal rápido"


def test_risk_agent_requires_human_review_for_heavy_package():
    pkg = models.Package(code="PKIA-T3", customer_id=1, recipient_name="A", recipient_phone="1", origin_address="A", origin_city="Lima", destination_address="B", destination_city="Trujillo", weight=35, length=10, width=10, height=10, priority="normal", content_type="General")
    import asyncio
    out = asyncio.run(RiskAssessmentAgent().run(DummyDB(), pkg))
    assert out["human_in_the_loop"] is True
    assert pkg.status == "Requiere revisión"
