from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph
from sqlalchemy.orm import Session

from .. import models
from ..workflow import PENDING_PAYMENT, RECEIVED, REVIEW, VALIDATED
from .agents import (
    AssignmentAgent,
    AttentionAgent,
    AuditAgent,
    ClassifierAgent,
    ComplianceAgent,
    CubicageAgent,
    DispatchPreparationAgent,
    NotificationAgent,
    PricingAgent,
    RiskAssessmentAgent,
    RouteAgent,
    ValidationAgent,
    add_history,
    create_review_case,
    log_agent,
)


class PackageGraphState(TypedDict):
    db: Session
    package: models.Package
    bypass_review: bool
    results: list[dict[str, Any]]
    run_id: int
    start_at: str


class PackageOrchestrator:
    """Orquestador multiagente con control de etapas y checkpoint operativo.

    LangGraph controla nodos y decisiones. PostgreSQL conserva Package,
    AutomationRun, HumanReview, historial y logs después de cada nodo, de modo
    que el proceso puede auditarse y reanudarse desde la etapa posterior a una
    aprobación humana sin repetir todo el flujo.
    """

    START_NODES = {
        "validar": "validar",
        "riesgo": "riesgo",
        "ruta": "ruta",
        "asignar_repartidor": "asignar_repartidor",
        "preparar_despacho": "preparar_despacho",
    }

    def __init__(self) -> None:
        self.validation_agent = ValidationAgent()
        self.attention_agent = AttentionAgent()
        self.cubicage_agent = CubicageAgent()
        self.classifier_agent = ClassifierAgent()
        self.compliance_agent = ComplianceAgent()
        self.risk_agent = RiskAssessmentAgent()
        self.route_agent = RouteAgent()
        self.pricing_agent = PricingAgent()
        self.assignment_agent = AssignmentAgent()
        self.dispatch_agent = DispatchPreparationAgent()
        self.notification_agent = NotificationAgent()
        self.audit_agent = AuditAgent()
        self.graph = self._build_graph()

    def _build_graph(self):
        builder = StateGraph(PackageGraphState)
        builder.add_node("validar", self._validation_node)
        builder.add_node("atender", self._attention_node)
        builder.add_node("cubicar", self._cubicage_node)
        builder.add_node("clasificar", self._classifier_node)
        builder.add_node("cumplimiento", self._compliance_node)
        builder.add_node("riesgo", self._risk_node)
        builder.add_node("ruta", self._route_node)
        builder.add_node("tarificar", self._pricing_node)
        builder.add_node("asignar_repartidor", self._assignment_node)
        builder.add_node("preparar_despacho", self._dispatch_node)
        builder.add_node("notificar", self._notification_node)
        builder.add_node("auditar", self._audit_node)

        builder.add_conditional_edges(START, self._start_router, self.START_NODES)
        builder.add_conditional_edges("validar", self._review_router, {"continuar": "atender", "detener": END})
        builder.add_edge("atender", "cubicar")
        builder.add_edge("cubicar", "clasificar")
        builder.add_edge("clasificar", "cumplimiento")
        builder.add_edge("cumplimiento", "riesgo")
        builder.add_conditional_edges("riesgo", self._review_router, {"continuar": "ruta", "detener": END})
        builder.add_edge("ruta", "tarificar")
        builder.add_conditional_edges("tarificar", self._payment_router, {"continuar": "asignar_repartidor", "esperar_pago": END})
        builder.add_conditional_edges("asignar_repartidor", self._review_router, {"continuar": "preparar_despacho", "detener": END})
        builder.add_conditional_edges("preparar_despacho", self._review_router, {"continuar": "notificar", "detener": END})
        builder.add_edge("notificar", "auditar")
        builder.add_edge("auditar", END)
        return builder.compile()

    @staticmethod
    def _start_router(state: PackageGraphState) -> str:
        return state.get("start_at", "validar")

    @staticmethod
    def _review_router(state: PackageGraphState) -> str:
        package = state["package"]
        if package.requires_review and not state["bypass_review"]:
            return "detener"
        return "continuar"

    @staticmethod
    def _payment_router(state: PackageGraphState) -> str:
        return "continuar" if state["package"].payment_status == "Pagado" else "esperar_pago"

    @staticmethod
    def _append(state: PackageGraphState, agent_name: str, result: dict[str, Any]) -> dict[str, Any]:
        return {"results": [*state["results"], {"agent": agent_name, "result": result}]}

    @staticmethod
    def _checkpoint(state: PackageGraphState, stage: str, result: dict[str, Any]) -> None:
        db = state["db"]
        run = db.query(models.AutomationRun).filter(models.AutomationRun.id == state["run_id"]).first()
        if run:
            run.current_stage = stage
            previous = run.result_json if isinstance(run.result_json, list) else []
            run.result_json = [*previous, {"stage": stage, "result": result}]
        db.commit()

    async def _validation_node(self, state: PackageGraphState):
        result = await self.validation_agent.run(state["db"], state["package"], state["run_id"])
        self._checkpoint(state, "validacion", result)
        return self._append(state, self.validation_agent.name, result)

    async def _attention_node(self, state: PackageGraphState):
        result = await self.attention_agent.run(state["db"], state["package"], state["run_id"])
        self._checkpoint(state, "atencion", result)
        return self._append(state, self.attention_agent.name, result)

    async def _cubicage_node(self, state: PackageGraphState):
        result = await self.cubicage_agent.run(state["db"], state["package"], state["run_id"])
        self._checkpoint(state, "cubicaje", result)
        return self._append(state, self.cubicage_agent.name, result)

    async def _classifier_node(self, state: PackageGraphState):
        result = await self.classifier_agent.run(state["db"], state["package"], state["run_id"])
        self._checkpoint(state, "clasificacion", result)
        return self._append(state, self.classifier_agent.name, result)

    async def _compliance_node(self, state: PackageGraphState):
        result = await self.compliance_agent.run(state["db"], state["package"], state["run_id"])
        self._checkpoint(state, "cumplimiento", result)
        return self._append(state, self.compliance_agent.name, result)

    async def _risk_node(self, state: PackageGraphState):
        result = await self.risk_agent.run(state["db"], state["package"], state["bypass_review"], state["run_id"])
        self._checkpoint(state, "riesgo", result)
        return self._append(state, self.risk_agent.name, result)

    async def _route_node(self, state: PackageGraphState):
        result = await self.route_agent.run(state["db"], state["package"], state["run_id"])
        self._checkpoint(state, "rutas", result)
        return self._append(state, self.route_agent.name, result)

    async def _pricing_node(self, state: PackageGraphState):
        result = await self.pricing_agent.run(state["db"], state["package"], state["run_id"])
        self._checkpoint(state, "tarificacion", result)
        return self._append(state, self.pricing_agent.name, result)

    async def _assignment_node(self, state: PackageGraphState):
        result = await self.assignment_agent.run(state["db"], state["package"], state["run_id"])
        self._checkpoint(state, "asignacion_repartidor", result)
        return self._append(state, self.assignment_agent.name, result)

    async def _dispatch_node(self, state: PackageGraphState):
        result = await self.dispatch_agent.run(state["db"], state["package"], state["run_id"])
        self._checkpoint(state, "preparacion_despacho", result)
        return self._append(state, self.dispatch_agent.name, result)

    async def _notification_node(self, state: PackageGraphState):
        result = await self.notification_agent.run(state["db"], state["package"], state["run_id"])
        self._checkpoint(state, "notificaciones", result)
        return self._append(state, self.notification_agent.name, result)

    async def _audit_node(self, state: PackageGraphState):
        result = await self.audit_agent.run(state["db"], state["package"], state["run_id"])
        self._checkpoint(state, "auditoria", result)
        return self._append(state, self.audit_agent.name, result)

    async def run(
        self,
        db: Session,
        package: models.Package,
        started_by_id: int | None = None,
        bypass_review: bool = False,
        start_at: str = "validar",
    ) -> tuple[models.AutomationRun, list[dict[str, Any]]]:
        if start_at not in self.START_NODES:
            raise ValueError(f"Etapa de reanudación no soportada: {start_at}")
        if start_at == "validar" and package.status not in {RECEIVED, VALIDATED}:
            raise ValueError("El paquete debe estar recibido y con mediciones listas antes de ejecutar la automatización.")

        run = models.AutomationRun(
            package_id=package.id,
            thread_id=f"{package.code}:{int(datetime.now(timezone.utc).timestamp())}",
            status="running",
            current_stage=start_at,
            started_by_id=started_by_id,
            result_json=[],
        )
        db.add(run)
        db.commit()
        db.refresh(run)

        initial_state: PackageGraphState = {
            "db": db,
            "package": package,
            "bypass_review": bypass_review,
            "results": [],
            "run_id": run.id,
            "start_at": start_at,
        }
        try:
            final_state = await self.graph.ainvoke(initial_state, config={"configurable": {"thread_id": run.thread_id}})
            db.refresh(package)
            run = db.query(models.AutomationRun).filter(models.AutomationRun.id == run.id).first()
            if package.requires_review:
                run.status = "paused"
                run.current_stage = package.automation_stage
            elif package.status == PENDING_PAYMENT:
                run.status = "waiting_payment"
                run.current_stage = "pago"
            else:
                run.status = "completed"
                run.current_stage = "finalizado"
                run.completed_at = datetime.now(timezone.utc)
            run.result_json = final_state["results"]
            db.commit()
            db.refresh(run)
            db.refresh(package)
            return run, final_state["results"]
        except Exception as exc:
            package.status = REVIEW
            package.requires_review = True
            package.review_reason = f"Fallo controlado del orquestador: {type(exc).__name__}"
            package.automation_stage = "error"
            create_review_case(db, package, "error", package.review_reason, run.id, risk_level="bloqueante")
            add_history(db, package, package.status, "Incidente de automatización", "Orquestador LangGraph", package.review_reason, {"error_type": type(exc).__name__, "run_id": run.id})
            log_agent(db, package, "Orquestador LangGraph", {"thread_id": run.thread_id}, {"error": str(exc)}, status="error", run_id=run.id)
            run.status = "failed"
            run.current_stage = "error"
            run.error_message = str(exc)
            run.completed_at = datetime.now(timezone.utc)
            db.commit()
            db.refresh(run)
            db.refresh(package)
            return run, [{"agent": "Orquestador LangGraph", "result": {"error": package.review_reason}}]
