from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from .database import Base


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    email = Column(String(160), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(30), nullable=False, default="cliente")
    phone = Column(String(40), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    packages = relationship("Package", foreign_keys="Package.customer_id", back_populates="customer")


class Package(Base):
    __tablename__ = "packages"
    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(40), unique=True, index=True, nullable=False)
    customer_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    recipient_name = Column(String(120), nullable=False)
    recipient_phone = Column(String(40), nullable=False)
    origin_address = Column(String(255), nullable=False)
    origin_city = Column(String(80), nullable=False)
    destination_address = Column(String(255), nullable=False)
    destination_city = Column(String(80), nullable=False)
    weight = Column(Float, nullable=False)
    length = Column(Float, nullable=False)
    width = Column(Float, nullable=False)
    height = Column(Float, nullable=False)
    volume = Column(Float, nullable=True)
    priority = Column(String(30), nullable=False, default="normal")
    content_type = Column(String(120), nullable=False, default="General")
    classification = Column(String(80), nullable=True)
    dispatch_channel = Column(String(80), nullable=True)
    status = Column(String(50), nullable=False, default="Registrado")
    assigned_driver_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    distance_km = Column(Float, nullable=True)
    estimated_time = Column(String(80), nullable=True)
    route_source = Column(String(50), nullable=True)
    quoted_price_pen = Column(Float, nullable=True)
    final_price_pen = Column(Float, nullable=True)
    pricing_status = Column(String(50), nullable=False, default="Cotización preliminar")
    pricing_details_json = Column(JSON, nullable=True)
    payment_status = Column(String(50), nullable=False, default="Pendiente de validación")
    payment_method = Column(String(80), nullable=True)
    paid_at = Column(DateTime(timezone=True), nullable=True)
    requires_review = Column(Boolean, default=False)
    review_reason = Column(Text, nullable=True)
    automation_stage = Column(String(80), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    customer = relationship("User", foreign_keys=[customer_id], back_populates="packages")
    driver = relationship("User", foreign_keys=[assigned_driver_id])
    history = relationship("PackageHistory", back_populates="package", cascade="all, delete-orphan")


class PackageHistory(Base):
    __tablename__ = "package_history"
    id = Column(Integer, primary_key=True, index=True)
    package_id = Column(Integer, ForeignKey("packages.id"), nullable=False)
    status = Column(String(50), nullable=False)
    action = Column(String(120), nullable=False)
    agent_name = Column(String(100), nullable=True)
    description = Column(Text, nullable=False)
    metadata_json = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    package = relationship("Package", back_populates="history")


class Notification(Base):
    __tablename__ = "notifications"
    id = Column(Integer, primary_key=True, index=True)
    package_id = Column(Integer, ForeignKey("packages.id"), nullable=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    channel = Column(String(40), nullable=False, default="in_app")
    message = Column(Text, nullable=False)
    sent = Column(Boolean, default=True)
    read = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class ChatConversation(Base):
    __tablename__ = "chat_conversations"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    title = Column(String(180), default="Nueva conversación")
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class ChatMessage(Base):
    __tablename__ = "chat_messages"
    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("chat_conversations.id"), nullable=False)
    sender = Column(String(20), nullable=False)
    message = Column(Text, nullable=False)
    intent = Column(String(80), nullable=True)
    tool_used = Column(String(80), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class SupportTicket(Base):
    __tablename__ = "support_tickets"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    package_id = Column(Integer, ForeignKey("packages.id"), nullable=True)
    reason = Column(String(120), nullable=False)
    description = Column(Text, nullable=False)
    status = Column(String(40), default="Abierto")
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class AutomationLog(Base):
    __tablename__ = "automation_logs"
    id = Column(Integer, primary_key=True, index=True)
    package_id = Column(Integer, ForeignKey("packages.id"), nullable=True)
    agent_name = Column(String(120), nullable=False)
    input_json = Column(JSON, nullable=True)
    output_json = Column(JSON, nullable=True)
    status = Column(String(30), nullable=False, default="success")
    duration_ms = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class CityCoordinate(Base):
    __tablename__ = "city_coordinates"
    id = Column(Integer, primary_key=True, index=True)
    city = Column(String(80), unique=True, index=True, nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)

class SystemSetting(Base):
    __tablename__ = "system_settings"
    id = Column(Integer, primary_key=True, index=True)
    key = Column(String(100), unique=True, index=True, nullable=False)
    value_json = Column(JSON, nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class AutomationRun(Base):
    __tablename__ = "automation_runs"
    id = Column(Integer, primary_key=True, index=True)
    package_id = Column(Integer, ForeignKey("packages.id"), nullable=False, index=True)
    thread_id = Column(String(120), nullable=False, index=True)
    status = Column(String(30), nullable=False, default="running")
    current_stage = Column(String(80), nullable=True)
    started_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    result_json = Column(JSON, nullable=True)
    error_message = Column(Text, nullable=True)
    started_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)


class HumanReview(Base):
    __tablename__ = "human_reviews"
    id = Column(Integer, primary_key=True, index=True)
    package_id = Column(Integer, ForeignKey("packages.id"), nullable=False, index=True)
    automation_run_id = Column(Integer, ForeignKey("automation_runs.id"), nullable=True)
    stage = Column(String(80), nullable=False)
    reason = Column(Text, nullable=False)
    risk_level = Column(String(30), nullable=False, default="alto")
    status = Column(String(40), nullable=False, default="Pendiente")
    requested_at = Column(DateTime(timezone=True), server_default=func.now())
    reviewed_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    note = Column(Text, nullable=True)


class DeliveryAttempt(Base):
    __tablename__ = "delivery_attempts"
    id = Column(Integer, primary_key=True, index=True)
    package_id = Column(Integer, ForeignKey("packages.id"), nullable=False, index=True)
    driver_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    attempt_number = Column(Integer, nullable=False, default=1)
    outcome = Column(String(40), nullable=False)
    receiver_name = Column(String(120), nullable=True)
    failure_reason = Column(String(160), nullable=True)
    observation = Column(Text, nullable=True)
    evidence_reference = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Payment(Base):
    __tablename__ = "payments"
    id = Column(Integer, primary_key=True, index=True)
    package_id = Column(Integer, ForeignKey("packages.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    amount_pen = Column(Float, nullable=False)
    method = Column(String(80), nullable=False)
    status = Column(String(40), nullable=False, default="Aprobado")
    reference = Column(String(120), nullable=False, unique=True, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class LLMCallLog(Base):
    """Metadatos de llamadas a proveedores de IA. No guarda prompts ni secretos."""

    __tablename__ = "llm_call_logs"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    provider_slot = Column(String(30), nullable=False)  # primary | fallback
    provider_name = Column(String(80), nullable=False)
    api_style = Column(String(40), nullable=False)
    model = Column(String(160), nullable=True)
    success = Column(Boolean, nullable=False, default=False)
    status_code = Column(Integer, nullable=True)
    error_type = Column(String(80), nullable=True)
    error_message = Column(Text, nullable=True)
    duration_ms = Column(Integer, nullable=False, default=0)
    retry_number = Column(Integer, nullable=False, default=0)
    fallback_used = Column(Boolean, nullable=False, default=False)
    circuit_open = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
