import re
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

from .. import models
from ..automation.agents import get_operation_settings
from ..security import detect_prompt_injection
from ..config import settings
from .routing import calculate_route
from .pricing import calculate_shipping_price
from .llm_gateway import LLMGateway

DOC_DIR = Path(__file__).resolve().parent.parent / "docs"

DEFAULT_SUGGESTIONS = [
    "Rastrear PKIA-1002",
    "Cotizar Lima a Trujillo, 2 kg",
    "¿Qué artículos están restringidos?",
    "Crear reclamo PKIA-1002: mi paquete está retrasado",
]


def detect_intent(message: str) -> str:
    text = message.lower().strip()
    if detect_prompt_injection(text):
        return "seguridad_prompt_injection"
    if any(w in text for w in ["hola", "buenas", "buen día", "buen dia", "hey"]):
        return "saludo"
    if any(w in text for w in ["adiós", "adios", "chao", "hasta luego"]):
        return "despedida"
    if any(w in text for w in ["timeline", "historial", "trazabilidad", "seguimiento completo"]):
        return "consultar_timeline"
    if any(w in text for w in ["reclamo", "queja", "incidencia", "problema", "asesor", "soporte"]):
        return "crear_reclamo"
    if any(w in text for w in ["tarifa", "costo", "precio", "cuánto cuesta", "cuanto cuesta", "cotiza", "cotizar"]):
        return "consultar_tarifa"
    if any(w in text for w in ["prohibido", "restricción", "restriccion", "frágil", "fragil", "no puedo enviar", "permitido"]):
        return "consultar_restricciones"
    if any(w in text for w in ["dónde", "donde", "estado", "tracking", "rastreo", "rastrear", "ubicación", "ubicacion"]):
        return "consultar_estado_paquete"
    if extract_code(message):
        return "consultar_estado_paquete"
    if any(w in text for w in ["gracias", "perfecto", "entendido"]):
        return "agradecimiento"
    return "faq"


def extract_code(message: str) -> str | None:
    match = re.search(r"PKIA-[A-Z0-9-]+|PK[A-Z0-9]{4,}", message.upper())
    return match.group(0) if match else None


def _clean_markdown(content: str) -> str:
    lines = []
    for line in content.splitlines():
        stripped = line.strip().lstrip("#").strip()
        if stripped:
            lines.append(stripped)
    return "\n".join(lines)


def search_docs(query: str) -> tuple[str, str | None]:
    words = {w for w in re.findall(r"[a-záéíóúñ0-9]+", query.lower()) if len(w) > 3}
    best: tuple[int, str, str] = (0, "", "")
    for path in DOC_DIR.glob("*.md"):
        content = _clean_markdown(path.read_text(encoding="utf-8"))
        lowered = content.lower()
        score = sum(2 if w in path.name.lower() else 1 for w in words if w in lowered or w in path.name.lower())
        if score > best[0]:
            best = (score, path.name, content)
    if best[0] > 0:
        excerpt = best[2][:900].strip()
        return excerpt, best[1]
    return "", None


def _authorized_package(db: Session, code: str, user: models.User | None) -> models.Package | None:
    query = db.query(models.Package).filter(models.Package.code == code.upper().strip())
    if user and user.role == "cliente":
        query = query.filter(models.Package.customer_id == user.id)
    elif user and user.role == "repartidor":
        query = query.filter(models.Package.assigned_driver_id == user.id)
    return query.first()


def package_status(db: Session, code: str, user: models.User | None) -> tuple[str, dict[str, Any] | None]:
    package = _authorized_package(db, code, user)
    if not package:
        return "No encontré un paquete con ese código para tu usuario. Revisa el código o solicita soporte.", None
    review = f" Requiere revisión: {package.review_reason}." if package.requires_review and package.review_reason else ""
    if user is None:
        answer = (
            f"El paquete {package.code} se encuentra en '{package.status}'. "
            f"Destino: {package.destination_city}. Tiempo estimado: {package.estimated_time or 'pendiente'}."
        )
        package_data = {
            "code": package.code,
            "status": package.status,
            "origin_city": "Información protegida",
            "destination_city": package.destination_city,
            "classification": None,
            "dispatch_channel": None,
            "distance_km": None,
            "estimated_time": package.estimated_time,
            "route_source": None,
            "requires_review": False,
            "review_reason": None,
            "quoted_price_pen": package.quoted_price_pen,
            "final_price_pen": package.final_price_pen,
            "payment_status": package.payment_status,
        }
    else:
        answer = (
            f"Tu paquete {package.code} se encuentra en '{package.status}'. "
            f"Su destino es {package.destination_city} y el tiempo estimado es {package.estimated_time or 'aún pendiente de cálculo'}. "
            f"Costo: S/ {(package.final_price_pen or package.quoted_price_pen or 0):.2f}; pago: {package.payment_status}." + review
        )
        package_data = {
            "id": package.id,
            "code": package.code,
            "status": package.status,
            "origin_city": package.origin_city,
            "destination_city": package.destination_city,
            "classification": package.classification,
            "dispatch_channel": package.dispatch_channel,
            "distance_km": package.distance_km,
            "estimated_time": package.estimated_time,
            "route_source": package.route_source,
            "requires_review": package.requires_review,
            "review_reason": package.review_reason,
            "quoted_price_pen": package.quoted_price_pen,
            "final_price_pen": package.final_price_pen,
            "payment_status": package.payment_status,
        }
    data = {"type": "package_status", "package": package_data}
    return answer, data


def package_timeline(db: Session, code: str, user: models.User | None) -> tuple[str, dict[str, Any] | None]:
    package = _authorized_package(db, code, user)
    if not package:
        return "No encontré historial para ese paquete o no tienes permiso para consultarlo.", None
    rows = (
        db.query(models.PackageHistory)
        .filter(models.PackageHistory.package_id == package.id)
        .order_by(models.PackageHistory.created_at)
        .all()
    )
    if not rows:
        return "El paquete existe, pero aún no tiene historial operativo.", None
    data = {
        "type": "timeline",
        "package_code": package.code,
        "items": [
            {
                "id": row.id,
                "status": row.status,
                "action": row.action,
                "description": row.description,
                "agent_name": row.agent_name,
                "created_at": row.created_at.isoformat() if row.created_at else None,
            }
            for row in rows
        ],
    }
    return f"Encontré {len(rows)} eventos en la trazabilidad de {package.code}.", data


def _extract_quote_parts(db: Session, message: str) -> tuple[str | None, str | None, float | None, str]:
    text = message.lower()
    cities = [row.city for row in db.query(models.CityCoordinate).order_by(models.CityCoordinate.city).all()]
    found = [city for city in cities if city.lower() in text]
    origin = found[0] if len(found) >= 1 else None
    destination = found[1] if len(found) >= 2 else None
    weight_match = re.search(r"(\d+(?:[\.,]\d+)?)\s*(?:kg|kilo|kilos|kilogramos?)", text)
    weight = float(weight_match.group(1).replace(",", ".")) if weight_match else None
    priority = "urgente" if "urgente" in text or "rápido" in text or "rapido" in text else "normal"
    return origin, destination, weight, priority


async def quote_from_message(db: Session, message: str) -> tuple[str, dict[str, Any] | None]:
    origin, destination, weight, priority = _extract_quote_parts(db, message)
    if not origin or not destination or weight is None:
        return (
            "Para cotizar, escribe origen, destino y peso. Ejemplo: 'Cotizar Lima a Trujillo, 2 kg'. "
            "Usaré dimensiones estándar referenciales y podrás obtener una cotización exacta en la sección Cotizar envío.",
            {"type": "quote_help"},
        )
    # Cotización conversacional referencial con caja estándar 20x15x10 cm.
    length, width, height = 20.0, 15.0, 10.0
    route = await calculate_route(db, origin, destination, priority)
    distance = float(route["distance_km"])
    pricing = calculate_shipping_price(
        weight_kg=weight, length_cm=length, width_cm=width, height_cm=height,
        distance_km=distance, priority=priority, content_type="General", operation=get_operation_settings(db),
    )
    base = float(pricing["base_fee_pen"])
    surcharge = float(pricing["priority_surcharge_pen"])
    total = float(pricing["total_pen"])
    answer = (
        f"La cotización referencial de {origin} a {destination} para {weight:g} kg es S/ {total:.2f}. "
        f"Distancia estimada: {distance:g} km; tiempo: {route['estimated_time']}."
    )
    data = {
        "type": "quote",
        "quote": {
            "origin_city": origin,
            "destination_city": destination,
            "weight_kg": weight,
            "priority": priority,
            "distance_km": distance,
            "estimated_time": route["estimated_time"],
            "route_source": route["source"],
            "base_price_pen": base,
            "weight_charge_pen": pricing["weight_charge_pen"],
            "distance_charge_pen": pricing["distance_charge_pen"],
            "priority_surcharge_pen": surcharge,
            "total_pen": total,
            "reference_dimensions_cm": "20 × 15 × 10",
        },
    }
    return answer, data


def create_ticket_from_message(db: Session, message: str, user: models.User | None) -> tuple[str, dict[str, Any] | None]:
    if not user:
        return "Para registrar un reclamo debes iniciar sesión. Desde la web pública sí puedo ayudarte con rastreo y preguntas frecuentes.", {"type": "login_required"}
    code = extract_code(message)
    if not code:
        return "Indica el código y el motivo. Ejemplo: 'Crear reclamo PKIA-1002: mi paquete está retrasado'.", {"type": "ticket_help"}
    package = _authorized_package(db, code, user)
    if not package:
        return "No encontré ese paquete entre los envíos que tienes autorización para consultar.", None
    description = re.sub(re.escape(code), "", message, flags=re.IGNORECASE)
    description = re.sub(r"\b(crear|registrar|reclamo|queja|soporte|asesor)\b", "", description, flags=re.IGNORECASE)
    description = description.strip(" :-,.")
    if len(description) < 10:
        return f"Describe el problema de {code} con un poco más de detalle para registrar el reclamo.", {"type": "ticket_help", "package_code": code}
    ticket = models.SupportTicket(
        user_id=user.id,
        package_id=package.id,
        reason="Reclamo creado desde chatbot",
        description=description,
        status="Abierto",
    )
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    return (
        f"Listo. Registré el reclamo #{ticket.id} para {package.code}. El estado inicial es 'Abierto' y podrás seguirlo en Reclamos / Soporte.",
        {"type": "ticket", "ticket": {"id": ticket.id, "package_code": package.code, "status": ticket.status, "description": ticket.description}},
    )


async def quote_from_entities(
    db: Session,
    message: str,
    *,
    origin: str | None = None,
    destination: str | None = None,
    weight: float | None = None,
    priority: str | None = None,
) -> tuple[str, dict[str, Any] | None]:
    """Cotiza usando entidades extraídas por IA y completa con reglas locales."""
    rule_origin, rule_destination, rule_weight, rule_priority = _extract_quote_parts(db, message)
    origin = origin or rule_origin
    destination = destination or rule_destination
    weight = weight if weight is not None else rule_weight
    priority = priority or rule_priority
    if not origin or not destination or weight is None:
        return (
            "Para cotizar, escribe origen, destino y peso. Ejemplo: 'Cotizar Lima a Trujillo, 2 kg'. "
            "Usaré dimensiones estándar referenciales y podrás obtener una cotización exacta en la sección Cotizar envío.",
            {"type": "quote_help"},
        )
    cities = {row.city.lower(): row.city for row in db.query(models.CityCoordinate).all()}
    if origin.lower() not in cities or destination.lower() not in cities:
        return (
            "No pude reconocer una de las ciudades. Usa una ciudad disponible como Lima, Trujillo, Chiclayo, Piura, Arequipa, Cusco, Cajamarca o Huancayo.",
            {"type": "quote_help"},
        )
    origin = cities[origin.lower()]
    destination = cities[destination.lower()]
    length, width, height = 20.0, 15.0, 10.0
    route = await calculate_route(db, origin, destination, priority)
    distance = float(route["distance_km"])
    pricing = calculate_shipping_price(
        weight_kg=weight, length_cm=length, width_cm=width, height_cm=height,
        distance_km=distance, priority=priority, content_type="General", operation=get_operation_settings(db),
    )
    total = float(pricing["total_pen"])
    answer = (
        f"La cotización referencial de {origin} a {destination} para {weight:g} kg es S/ {total:.2f}. "
        f"Distancia estimada: {distance:g} km; tiempo: {route['estimated_time']}."
    )
    data = {
        "type": "quote",
        "quote": {
            "origin_city": origin, "destination_city": destination, "weight_kg": weight,
            "priority": priority, "distance_km": distance, "estimated_time": route["estimated_time"],
            "route_source": route["source"], "base_price_pen": pricing["base_fee_pen"],
            "weight_charge_pen": pricing["weight_charge_pen"],
            "distance_charge_pen": pricing["distance_charge_pen"],
            "priority_surcharge_pen": pricing["priority_surcharge_pen"], "total_pen": total,
            "reference_dimensions_cm": "20 × 15 × 10",
        },
    }
    return answer, data


async def respond(
    db: Session,
    message: str,
    user: models.User | None,
) -> tuple[str, str, str | None, dict[str, Any] | None, list[str], dict[str, Any]]:
    # El guard de seguridad siempre corre antes de enviar texto a un proveedor externo.
    rule_intent = detect_intent(message)
    if rule_intent == "seguridad_prompt_injection":
        return (
            "No puedo realizar esa acción porque intenta alterar instrucciones internas o acceder a información no autorizada.",
            rule_intent,
            "prompt_guard",
            {"type": "security_block"},
            DEFAULT_SUGGESTIONS,
            {"mode": "security_guard", "provider": None, "fallback_used": False, "errors": []},
        )

    ai_interpretation, ai_meta = await LLMGateway().interpret(
        message,
        user_role=user.role if user else None,
        user_id=user.id if user else None,
    )
    intent = ai_interpretation["intent"] if ai_interpretation else rule_intent
    code = (ai_interpretation or {}).get("package_code") or extract_code(message)

    if intent == "saludo":
        return (
            "Hola, soy el asistente operativo de PackIA Express. Puedo rastrear tus paquetes, mostrar su trazabilidad, cotizar envíos y registrar reclamos.",
            intent, None, {"type": "welcome"}, DEFAULT_SUGGESTIONS, ai_meta,
        )
    if intent in {"despedida", "agradecimiento"}:
        return (
            "Gracias por comunicarte con PackIA Express. Estoy disponible cuando necesites revisar un envío.",
            intent, None, None, DEFAULT_SUGGESTIONS, ai_meta,
        )
    if intent == "consultar_estado_paquete":
        if not code:
            return (
                "Envíame el código del paquete, por ejemplo PKIA-1002.", intent, "get_package_status",
                {"type": "tracking_help"}, ["Rastrear PKIA-1002", "Ver trazabilidad PKIA-1002"], ai_meta,
            )
        answer, data = package_status(db, code, user)
        return answer, intent, "get_package_status", data, [f"Ver trazabilidad {code}", f"Crear reclamo {code}: necesito ayuda con el envío"], ai_meta
    if intent == "consultar_timeline":
        if not code:
            return (
                "Para mostrar la trazabilidad necesito el código, por ejemplo PKIA-1002.", intent, "get_package_timeline",
                {"type": "tracking_help"}, ["Ver trazabilidad PKIA-1002"], ai_meta,
            )
        answer, data = package_timeline(db, code, user)
        return answer, intent, "get_package_timeline", data, [f"Rastrear {code}", f"Crear reclamo {code}: tengo un problema con el envío"], ai_meta
    if intent == "consultar_tarifa":
        if code:
            package = _authorized_package(db, code, user)
            if not package:
                return "No encontré ese paquete para tu usuario.", intent, "get_package_price", None, DEFAULT_SUGGESTIONS, ai_meta
            amount = package.final_price_pen or package.quoted_price_pen
            label = "tarifa final" if package.final_price_pen else "cotización preliminar"
            answer = f"La {label} de {package.code} es S/ {float(amount or 0):.2f}. Estado de pago: {package.payment_status}."
            data = {"type": "package_price", "package": {"code": package.code, "quoted_price_pen": package.quoted_price_pen, "final_price_pen": package.final_price_pen, "payment_status": package.payment_status}}
            return answer, intent, "get_package_price", data, [f"Rastrear {code}", f"Ver trazabilidad {code}"], ai_meta
        entities = ai_interpretation or {}
        answer, data = await quote_from_entities(
            db, message, origin=entities.get("origin_city"), destination=entities.get("destination_city"),
            weight=entities.get("weight_kg"), priority=entities.get("priority"),
        )
        return answer, intent, "calculate_shipping_quote", data, ["Cotizar Lima a Trujillo, 2 kg", "Cotizar Trujillo a Arequipa, 5 kg urgente"], ai_meta
    if intent == "crear_reclamo":
        effective_message = message
        if code and not extract_code(message):
            effective_message = f"{message} {code}"
        description = (ai_interpretation or {}).get("support_description")
        if description and code:
            effective_message = f"Crear reclamo {code}: {description}"
        answer, data = create_ticket_from_message(db, effective_message, user)
        return answer, intent, "create_support_ticket", data, ["Mis reclamos", "Rastrear PKIA-1002"], ai_meta

    doc, source = search_docs(message)
    if doc:
        answer = f"Según la documentación interna de PackIA Express:\n\n{doc}"
        return answer, intent, "search_company_docs", {"type": "document", "source": source}, DEFAULT_SUGGESTIONS, ai_meta

    if ai_meta.get("fallback_used") and settings.llm_final_fallback == "rules":
        answer = (
            "En este momento estoy usando el modo de atención básica. Puedo ayudarte a rastrear un paquete, "
            "cotizar un envío, revisar restricciones o crear un reclamo."
        )
    else:
        answer = "No tengo información suficiente para responder con seguridad. Puedes reformular la consulta o registrar un reclamo."
    return answer, intent, None, None, DEFAULT_SUGGESTIONS, ai_meta
