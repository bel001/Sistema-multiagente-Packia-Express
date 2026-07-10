from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field, field_validator
from typing import Any, Optional


class UserCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=160)
    password: str = Field(min_length=8, max_length=64)
    phone: str | None = Field(default=None, max_length=40)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()


class UserOut(BaseModel):
    id: int
    name: str
    email: str
    role: str
    phone: str | None = None
    is_active: bool
    created_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class UserAdminUpdate(BaseModel):
    role: str | None = None
    is_active: bool | None = None
    name: str | None = Field(default=None, min_length=2, max_length=120)
    phone: str | None = Field(default=None, max_length=40)


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class PackageCreate(BaseModel):
    recipient_name: str = Field(min_length=2, max_length=120)
    recipient_phone: str = Field(min_length=7, max_length=40)
    origin_address: str = Field(min_length=5, max_length=255)
    origin_city: str = Field(min_length=2, max_length=80)
    destination_address: str = Field(min_length=5, max_length=255)
    destination_city: str = Field(min_length=2, max_length=80)
    weight: float = Field(gt=0, le=1000)
    length: float = Field(gt=0, le=500)
    width: float = Field(gt=0, le=500)
    height: float = Field(gt=0, le=500)
    priority: str = "normal"
    content_type: str = Field(default="General", max_length=120)

    @field_validator("priority")
    @classmethod
    def validate_priority(cls, value: str) -> str:
        normalized = value.strip().lower()
        if normalized not in {"normal", "urgente"}:
            raise ValueError("La prioridad debe ser normal o urgente")
        return normalized


class PackageMeasurementsUpdate(BaseModel):
    weight: float = Field(gt=0, le=1000)
    length: float = Field(gt=0, le=500)
    width: float = Field(gt=0, le=500)
    height: float = Field(gt=0, le=500)
    content_type: str | None = Field(default=None, max_length=120)
    observation: str | None = Field(default=None, max_length=500)


class PackageOut(BaseModel):
    id: int
    code: str
    customer_id: int
    recipient_name: str
    recipient_phone: str
    origin_address: str
    origin_city: str
    destination_address: str
    destination_city: str
    weight: float
    length: float
    width: float
    height: float
    volume: Optional[float] = None
    priority: str
    content_type: str
    classification: Optional[str] = None
    dispatch_channel: Optional[str] = None
    status: str
    assigned_driver_id: Optional[int] = None
    distance_km: Optional[float] = None
    estimated_time: Optional[str] = None
    route_source: Optional[str] = None
    quoted_price_pen: Optional[float] = None
    final_price_pen: Optional[float] = None
    pricing_status: str = "Cotización preliminar"
    pricing_details_json: dict[str, Any] | None = None
    payment_status: str = "Pendiente de validación"
    payment_method: Optional[str] = None
    paid_at: Optional[datetime] = None
    requires_review: bool = False
    review_reason: Optional[str] = None
    automation_stage: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class PublicPackageOut(BaseModel):
    code: str
    origin_city: str
    destination_city: str
    status: str
    classification: Optional[str] = None
    dispatch_channel: Optional[str] = None
    distance_km: Optional[float] = None
    estimated_time: Optional[str] = None
    route_source: Optional[str] = None
    quoted_price_pen: Optional[float] = None
    final_price_pen: Optional[float] = None
    payment_status: str = "Pendiente de validación"
    requires_review: bool = False
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class PackageStatusUpdate(BaseModel):
    status: str = Field(min_length=2, max_length=50)
    observation: str | None = Field(default=None, max_length=500)


class StartRouteRequest(BaseModel):
    observation: str | None = Field(default=None, max_length=500)


class CancelPackageRequest(BaseModel):
    reason: str = Field(min_length=5, max_length=500)


class RetryDeliveryRequest(BaseModel):
    observation: str | None = Field(default=None, max_length=500)


class DeliveryUpdate(BaseModel):
    delivered: bool
    receiver_name: str | None = Field(default=None, max_length=120)
    failure_reason: str | None = Field(default=None, max_length=160)
    observation: str | None = Field(default=None, max_length=500)
    evidence_reference: str | None = Field(default=None, max_length=255)


class QuoteRequest(BaseModel):
    origin_city: str
    destination_city: str
    weight: float = Field(gt=0, le=1000)
    length: float = Field(gt=0, le=500)
    width: float = Field(gt=0, le=500)
    height: float = Field(gt=0, le=500)
    priority: str = "normal"
    content_type: str = Field(default="General", max_length=120)


class QuoteResponse(BaseModel):
    volume_cm3: float
    volumetric_weight_kg: float
    billable_weight_kg: float
    estimated_distance_km: float
    estimated_time: str
    route_source: str
    base_price_pen: float
    weight_charge_pen: float
    distance_charge_pen: float
    special_handling_pen: float
    special_handling_reason: str
    priority_surcharge_pen: float
    total_pen: float
    disclaimer: str


class PaymentRequest(BaseModel):
    method: str = Field(pattern=r"^(tarjeta_prueba|yape_simulado|efectivo_agencia)$")


class PaymentOut(BaseModel):
    id: int
    package_id: int
    user_id: int
    amount_pen: float
    method: str
    status: str
    reference: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PaymentResult(BaseModel):
    message: str
    payment: PaymentOut
    package: PackageOut
    automation_resumed: bool = False


class HistoryOut(BaseModel):
    id: int
    status: str
    action: str
    agent_name: str | None
    description: str
    metadata_json: dict[str, Any] | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1000)
    conversation_id: int | None = None


class ChatResponse(BaseModel):
    answer: str
    intent: str
    tool_used: str | None = None
    conversation_id: int | None = None
    data: dict[str, Any] | None = None
    suggestions: list[str] = []
    ai_mode: str = "rules"
    ai_provider: str | None = None
    ai_fallback_used: bool = False


class TicketCreate(BaseModel):
    package_id: int | None = None
    reason: str = Field(min_length=3, max_length=120)
    description: str = Field(min_length=10, max_length=1500)


class TicketStatusUpdate(BaseModel):
    status: str = Field(min_length=2, max_length=40)


class ReviewApproval(BaseModel):
    approved: bool = True
    note: str | None = Field(default=None, max_length=500)


class ReviewDecision(BaseModel):
    decision: str = Field(pattern=r"^(aprobar|rechazar|solicitar_correccion)$")
    note: str = Field(min_length=5, max_length=1000)


class AutomationRunOut(BaseModel):
    package_id: int
    code: str
    status: str
    requires_review: bool = False
    review_reason: str | None = None
    results: list[dict[str, Any]]
    run_id: int | None = None
    current_stage: str | None = None

class SystemSettingsUpdate(BaseModel):
    max_weight_kg: float = Field(gt=0, le=1000)
    small_volume_cm3: float = Field(gt=0)
    medium_volume_cm3: float = Field(gt=0)
    urgent_surcharge_percent: float = Field(ge=0, le=500)
    volumetric_divisor: float = Field(default=5000, gt=0)
    base_fee_pen: float = Field(default=8.50, ge=0)
    per_billable_kg_pen: float = Field(default=2.20, ge=0)
    per_km_pen: float = Field(default=0.045, ge=0)
    fragile_handling_pen: float = Field(default=8.00, ge=0)
    technology_handling_pen: float = Field(default=5.00, ge=0)
    human_review_enabled: bool = True
    automatic_notifications_enabled: bool = True
    max_delivery_attempts: int = Field(default=3, ge=1, le=10)

    @field_validator("medium_volume_cm3")
    @classmethod
    def validate_volume_thresholds(cls, value: float, info):
        small = info.data.get("small_volume_cm3")
        if small is not None and value <= small:
            raise ValueError("El límite mediano debe ser mayor que el límite pequeño")
        return value


class AutomationRunRecordOut(BaseModel):
    id: int
    package_id: int
    thread_id: str
    status: str
    current_stage: str | None = None
    started_by_id: int | None = None
    result_json: dict[str, Any] | list[Any] | None = None
    error_message: str | None = None
    started_at: datetime
    completed_at: datetime | None = None
    model_config = ConfigDict(from_attributes=True)


class HumanReviewOut(BaseModel):
    id: int
    package_id: int
    automation_run_id: int | None = None
    stage: str
    reason: str
    risk_level: str
    status: str
    requested_at: datetime
    reviewed_by_id: int | None = None
    reviewed_at: datetime | None = None
    note: str | None = None
    model_config = ConfigDict(from_attributes=True)


class DeliveryAttemptOut(BaseModel):
    id: int
    package_id: int
    driver_id: int
    attempt_number: int
    outcome: str
    receiver_name: str | None = None
    failure_reason: str | None = None
    observation: str | None = None
    evidence_reference: str | None = None
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)
