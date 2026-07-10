from datetime import datetime, timezone

from sqlalchemy.orm import Session

from . import models
from .auth import get_password_hash
from .services.pricing import calculate_shipping_price

USERS = [
    ("Administrador PackIA", "admin@packia.com", "Admin123*", "admin"),
    ("Cliente Principal", "cliente@packia.com", "Cliente123*", "cliente"),
    ("Cliente Empresa Norte", "empresa@packia.com", "Empresa123*", "cliente"),
    ("Operador Almacén", "operador@packia.com", "Operador123*", "operador"),
    ("Operador Turno Tarde", "operador2@packia.com", "Operador123*", "operador"),
    ("Repartidor Trujillo", "repartidor@packia.com", "Repartidor123*", "repartidor"),
    ("Repartidor Norte", "repartidor2@packia.com", "Repartidor123*", "repartidor"),
]

CITIES = {
    "Lima": (-12.0464, -77.0428),
    "Trujillo": (-8.1091, -79.0215),
    "Chiclayo": (-6.7714, -79.8409),
    "Piura": (-5.1945, -80.6328),
    "Arequipa": (-16.4090, -71.5375),
    "Cusco": (-13.5319, -71.9675),
    "Cajamarca": (-7.1617, -78.5128),
    "Huancayo": (-12.0651, -75.2049),
}

STATUS_SEQUENCE = [
    "Registrado",
    "Recibido en almacén",
    "Validado",
    "Clasificado",
    "Ruta asignada",
    "Pendiente de pago",
    "Asignado a repartidor",
    "Listo para despacho",
    "En ruta",
    "Entregado",
]


def _history_until(db: Session, package: models.Package, target: str):
    descriptions = {
        "Registrado": "Solicitud creada desde el portal del cliente.",
        "Recibido en almacén": "Ingreso físico confirmado por el operador.",
        "Validado": "Peso, dimensiones, ciudades y contenido verificados.",
        "Clasificado": "Clasificación y canal de despacho asignados.",
        "Ruta asignada": "Distancia y tiempo calculados mediante OSRM o fallback.",
        "Pendiente de pago": "Tarifa final confirmada y pendiente de pago del cliente.",
        "Asignado a repartidor": "Repartidor seleccionado por menor carga activa.",
        "Listo para despacho": "Paquete preparado para iniciar distribución.",
        "En ruta": "El repartidor inició el recorrido.",
        "Entregado": "Recepción confirmada por el destinatario.",
    }
    if target in STATUS_SEQUENCE:
        for status in STATUS_SEQUENCE[: STATUS_SEQUENCE.index(target) + 1]:
            db.add(models.PackageHistory(
                package_id=package.id,
                status=status,
                action=f"Hito: {status}",
                agent_name="Carga inicial coherente",
                description=descriptions[status],
                metadata_json={},
            ))
    elif target == "No entregado":
        _history_until(db, package, "En ruta")
        db.add(models.PackageHistory(package_id=package.id, status=target, action="Intento fallido", agent_name="Repartidor Trujillo", description="Cliente ausente en la dirección registrada.", metadata_json={"attempt": 1}))
    elif target == "Requiere revisión":
        for status in STATUS_SEQUENCE[:4]:
            db.add(models.PackageHistory(package_id=package.id, status=status, action=f"Hito: {status}", agent_name="Carga inicial coherente", description=descriptions[status], metadata_json={}))
        db.add(models.PackageHistory(package_id=package.id, status=target, action="Riesgo detectado", agent_name="Agente Evaluador de Riesgo", description=package.review_reason or "Caso crítico.", metadata_json={}))


def seed_data(db: Session):
    if db.query(models.User).count() == 0:
        for name, email, password, role in USERS:
            db.add(models.User(name=name, email=email, password_hash=get_password_hash(password), role=role, phone="999999999"))
        db.commit()

    for city, (lat, lon) in CITIES.items():
        if not db.query(models.CityCoordinate).filter(models.CityCoordinate.city == city).first():
            db.add(models.CityCoordinate(city=city, latitude=lat, longitude=lon))
    db.commit()

    cliente = db.query(models.User).filter(models.User.email == "cliente@packia.com").first()
    empresa = db.query(models.User).filter(models.User.email == "empresa@packia.com").first()
    driver1 = db.query(models.User).filter(models.User.email == "repartidor@packia.com").first()
    driver2 = db.query(models.User).filter(models.User.email == "repartidor2@packia.com").first()
    operator = db.query(models.User).filter(models.User.email == "operador@packia.com").first()

    if cliente and db.query(models.Package).count() == 0:
        tariff_settings = {
            "volumetric_divisor": 5000,
            "base_fee_pen": 8.50,
            "per_billable_kg_pen": 2.20,
            "per_km_pen": 0.045,
            "fragile_handling_pen": 8.00,
            "technology_handling_pen": 5.00,
            "urgent_surcharge_percent": 35,
        }
        samples = [
            # code, customer, status, origin, dest, kg, L, W, H, priority, content, driver, distance, time
            ("PKIA-1001", cliente, "Registrado", "Trujillo", "Lima", 2.4, 20, 15, 10, "normal", "Documentos", None, None, None),
            ("PKIA-1002", cliente, "Listo para despacho", "Lima", "Arequipa", 4.1, 35, 30, 20, "urgente", "Ropa", driver1, 1015.4, "15 h 20 min"),
            ("PKIA-1003", cliente, "Entregado", "Lima", "Cusco", 1.2, 12, 10, 8, "normal", "Documentos", driver1, 1102.8, "18 h 05 min"),
            ("PKIA-1004", cliente, "Validado", "Cajamarca", "Piura", 8.0, 45, 30, 25, "normal", "Accesorios", None, None, None),
            ("PKIA-1005", cliente, "Recibido en almacén", "Chiclayo", "Trujillo", 3.0, 18, 12, 12, "urgente", "Calzado", None, None, None),
            ("PKIA-1006", cliente, "Requiere revisión", "Lima", "Cajamarca", 30.0, 60, 40, 35, "urgente", "Tecnología frágil", None, None, None),
            ("PKIA-1007", cliente, "En ruta", "Arequipa", "Cusco", 2.0, 15, 15, 10, "normal", "Libros", driver2, 508.2, "8 h 40 min"),
            ("PKIA-1008", empresa, "Registrado", "Piura", "Chiclayo", 1.4, 12, 12, 10, "normal", "Muestras textiles", None, None, None),
            ("PKIA-1009", empresa, "Pendiente de pago", "Huancayo", "Lima", 6.0, 35, 22, 18, "urgente", "Repuestos", None, 302.6, "6 h 05 min"),
            ("PKIA-1010", cliente, "No entregado", "Trujillo", "Cajamarca", 4.5, 25, 20, 16, "normal", "Artículos del hogar", driver1, 298.4, "5 h 50 min"),
            ("PKIA-1011", empresa, "Asignado a repartidor", "Lima", "Trujillo", 7.2, 40, 25, 20, "normal", "Material promocional", driver2, 558.0, "9 h 15 min"),
        ]
        created: dict[str, models.Package] = {}
        for code, owner, status, origin, dest, weight, length, width, height, priority, content, driver, distance, eta in samples:
            p = models.Package(
                code=code,
                customer_id=owner.id,
                recipient_name="María Torres",
                recipient_phone="987654321",
                origin_address=f"Av. Central 123 - {origin}",
                origin_city=origin,
                destination_address=f"Jr. Destino 456 - {dest}",
                destination_city=dest,
                weight=weight,
                length=length,
                width=width,
                height=height,
                priority=priority,
                content_type=content,
                status=status,
                assigned_driver_id=driver.id if driver else None,
                distance_km=distance,
                estimated_time=eta,
                route_source="OSRM" if distance else None,
            )
            p.volume = round(length * width * height, 2)
            p.classification = "Paquete pequeño" if p.volume < 5000 else "Paquete mediano" if p.volume < 20000 else "Paquete grande"
            p.dispatch_channel = "Canal rápido" if priority == "urgente" else "Canal regular"
            quote_distance = distance if distance is not None else {
                ("Trujillo", "Lima"): 558.0, ("Chiclayo", "Trujillo"): 210.0, ("Piura", "Chiclayo"): 208.0,
                ("Cajamarca", "Piura"): 335.0, ("Lima", "Cajamarca"): 850.0,
            }.get((origin, dest), 450.0)
            pricing = calculate_shipping_price(
                weight_kg=weight, length_cm=length, width_cm=width, height_cm=height,
                distance_km=float(quote_distance), priority=priority, content_type=content, operation=tariff_settings,
            )
            p.quoted_price_pen = round(float(pricing["total_pen"]) * 0.96, 2)
            p.pricing_status = "Cotización preliminar"
            p.pricing_details_json = pricing
            if status in {"Registrado", "Recibido en almacén"}:
                p.final_price_pen = None
                p.payment_status = "Pendiente de validación"
            else:
                p.final_price_pen = float(pricing["total_pen"])
                p.pricing_status = "Tarifa final confirmada"
                p.payment_status = "Pendiente de pago" if status in {"Validado", "Pendiente de pago", "Requiere revisión"} else "Pagado"
                if p.payment_status == "Pagado":
                    p.payment_method = "tarjeta_prueba"
                    p.paid_at = datetime.now(timezone.utc)
            if status == "Requiere revisión":
                p.requires_review = True
                p.review_reason = "Peso superior al máximo automático; contenido frágil; envío urgente de volumen grande"
                p.automation_stage = "riesgo"
            db.add(p); db.flush(); created[code] = p
            _history_until(db, p, status)
        db.commit()

        # Corrida pausada y revisión real.
        p6 = created["PKIA-1006"]
        paused = models.AutomationRun(package_id=p6.id, thread_id="PKIA-1006:seed", status="paused", current_stage="riesgo", started_by_id=operator.id if operator else None, result_json=[])
        db.add(paused); db.flush()
        db.add(models.HumanReview(package_id=p6.id, automation_run_id=paused.id, stage="riesgo", reason=p6.review_reason, risk_level="alto", status="Pendiente"))

        # Corridas terminadas para envíos avanzados.
        for code in ["PKIA-1002", "PKIA-1003", "PKIA-1007", "PKIA-1010", "PKIA-1011"]:
            p = created[code]
            db.add(models.AutomationRun(package_id=p.id, thread_id=f"{code}:seed", status="completed", current_stage="finalizado", started_by_id=operator.id if operator else None, result_json=[{"stage": "seed", "result": "flujo coherente"}], completed_at=datetime.now(timezone.utc)))

        p9 = created["PKIA-1009"]
        db.add(models.AutomationRun(package_id=p9.id, thread_id="PKIA-1009:seed", status="waiting_payment", current_stage="pago", started_by_id=operator.id if operator else None, result_json=[{"agent": "Agente de Tarificación", "result": {"final_price_pen": p9.final_price_pen, "payment_status": p9.payment_status}}]))

        for code in ["PKIA-1002", "PKIA-1003", "PKIA-1007", "PKIA-1010", "PKIA-1011"]:
            p = created[code]
            db.add(models.Payment(
                package_id=p.id, user_id=p.customer_id, amount_pen=p.final_price_pen or 0, method="tarjeta_prueba",
                status="Aprobado", reference=f"PAY-{code}-SEED",
            ))
            db.add(models.PackageHistory(
                package_id=p.id, status=p.status, action="Pago registrado", agent_name="Pasarela simulada",
                description=f"Pago de S/ {p.final_price_pen:.2f} aprobado para el escenario precargado.",
                metadata_json={"method": "tarjeta_prueba", "reference": f"PAY-{code}-SEED"},
            ))

        db.add(models.DeliveryAttempt(package_id=created["PKIA-1003"].id, driver_id=driver1.id, attempt_number=1, outcome="Entregado", receiver_name="María Torres", observation="Entrega sin incidencias."))
        db.add(models.DeliveryAttempt(package_id=created["PKIA-1010"].id, driver_id=driver1.id, attempt_number=1, outcome="No entregado", failure_reason="Cliente ausente", observation="Se dejó aviso de visita."))
        db.commit()

    # Notificaciones por hitos.
    if cliente and db.query(models.Notification).count() == 0:
        packages = db.query(models.Package).filter(models.Package.customer_id == cliente.id).order_by(models.Package.id).all()
        for idx, package in enumerate(packages):
            db.add(models.Notification(package_id=package.id, user_id=cliente.id, channel="in_app", message=f"Actualización {package.code}: {package.status}.", sent=True, read=idx > 3))
        db.commit()

    if cliente and db.query(models.SupportTicket).count() == 0:
        p7 = db.query(models.Package).filter(models.Package.code == "PKIA-1007").first()
        p6 = db.query(models.Package).filter(models.Package.code == "PKIA-1006").first()
        db.add_all([
            models.SupportTicket(user_id=cliente.id, package_id=p7.id if p7 else None, reason="Consulta de entrega", description="Solicito confirmar el horario aproximado de llegada.", status="En revisión"),
            models.SupportTicket(user_id=cliente.id, package_id=p6.id if p6 else None, reason="Paquete en revisión", description="Deseo conocer qué información adicional se requiere.", status="Abierto"),
            models.SupportTicket(user_id=cliente.id, package_id=None, reason="Consulta comercial", description="Requiero información para envíos frecuentes de mi negocio.", status="Resuelto"),
        ])
        db.commit()

    if db.query(models.AutomationLog).count() == 0:
        package_rows = db.query(models.Package).filter(models.Package.status.notin_(["Registrado", "Recibido en almacén"])).order_by(models.Package.id).all()
        agent_names = [
            "Agente Validador de Datos",
            "Agente Atención al Cliente",
            "Agente de Cubicaje y Peso Volumétrico",
            "Agente Clasificador",
            "Agente de Cumplimiento y Restricciones",
            "Agente Evaluador de Riesgo",
            "Agente Optimizador de Rutas",
            "Agente de Tarificación",
            "Agente Asignador de Repartidor",
            "Agente Preparador de Despacho",
            "Agente de Notificaciones",
            "Agente Auditor de Trazabilidad",
        ]
        for index, package in enumerate(package_rows):
            limit = 6 if package.requires_review else 12
            for agent_index, agent_name in enumerate(agent_names[:limit]):
                status = "review" if package.requires_review and agent_name == "Agente Evaluador de Riesgo" else "success"
                db.add(models.AutomationLog(
                    package_id=package.id,
                    agent_name=agent_name,
                    input_json={"code": package.code, "stage": agent_index + 1},
                    output_json={"status": package.status, "classification": package.classification, "route_source": package.route_source or "pendiente", "final_price_pen": package.final_price_pen, "payment_status": package.payment_status},
                    status=status,
                    duration_ms=45 + (index * 13 + agent_index * 17) % 430,
                ))
        db.commit()

    if not db.query(models.SystemSetting).filter(models.SystemSetting.key == "operation").first():
        db.add(models.SystemSetting(key="operation", value_json={
            "max_weight_kg": 25,
            "small_volume_cm3": 5000,
            "medium_volume_cm3": 20000,
            "urgent_surcharge_percent": 35,
            "volumetric_divisor": 5000,
            "base_fee_pen": 8.50,
            "per_billable_kg_pen": 2.20,
            "per_km_pen": 0.045,
            "fragile_handling_pen": 8.00,
            "technology_handling_pen": 5.00,
            "human_review_enabled": True,
            "automatic_notifications_enabled": True,
            "max_delivery_attempts": 3,
        }))
        db.commit()
