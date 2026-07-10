from fastapi.testclient import TestClient

from app.main import app


def login(client: TestClient, email: str, password: str) -> str:
    response = client.post('/auth/login', data={'username': email, 'password': password})
    assert response.status_code == 200
    return response.json()['access_token']


def auth(token: str):
    return {'Authorization': f'Bearer {token}'}


def test_health_readiness_and_customer_flow():
    with TestClient(app) as client:
        assert client.get('/health').json()['status'] == 'ok'
        assert client.get('/ready').json()['database'] == 'connected'
        token = login(client, 'cliente@packia.com', 'Cliente123*')
        packages = client.get('/packages/my', headers=auth(token))
        assert packages.status_code == 200
        assert len(packages.json()) >= 8
        quote = client.post('/packages/quote', json={
            'origin_city': 'Lima', 'destination_city': 'Trujillo', 'weight': 2.5,
            'length': 20, 'width': 15, 'height': 10, 'priority': 'normal'
        })
        assert quote.status_code == 200
        assert quote.json()['total_pen'] > 0


def test_role_based_admin_access_is_enforced():
    with TestClient(app) as client:
        customer = login(client, 'cliente@packia.com', 'Cliente123*')
        assert client.get('/admin/dashboard', headers=auth(customer)).status_code == 403
        admin = login(client, 'admin@packia.com', 'Admin123*')
        assert client.get('/admin/dashboard', headers=auth(admin)).status_code == 200


def test_automation_requires_reception_and_validation(monkeypatch):
    async def fake_route(_db, _origin, _destination, _priority='normal'):
        return {'distance_km': 555.5, 'estimated_time': '9 h 12 min', 'source': 'TEST_FALLBACK'}

    monkeypatch.setattr('app.automation.agents.calculate_route', fake_route)
    monkeypatch.setattr('app.routers.packages.calculate_route', fake_route)
    with TestClient(app) as client:
        customer = login(client, 'cliente@packia.com', 'Cliente123*')
        operator = login(client, 'operador@packia.com', 'Operador123*')
        packages = client.get('/packages/my', headers=auth(customer)).json()
        registered = next(package for package in packages if package['status'] == 'Registrado')

        denied = client.post(f"/automation/packages/{registered['id']}/run", headers=auth(operator))
        assert denied.status_code == 409

        assert client.put(f"/packages/{registered['id']}/receive", headers=auth(operator)).status_code == 200
        validated = client.put(
            f"/packages/{registered['id']}/measurements",
            headers=auth(operator),
            json={'weight': 2.4, 'length': 20, 'width': 15, 'height': 10, 'content_type': 'Documentos', 'observation': 'Verificación física conforme'},
        )
        assert validated.status_code == 200
        assert validated.json()['status'] == 'Validado'

        response = client.post(f"/automation/packages/{registered['id']}/run", headers=auth(operator))
        assert response.status_code == 200
        payload = response.json()
        assert payload['status'] == 'Pendiente de pago'
        assert payload['run_id'] is not None
        assert len(payload['results']) == 8
        assert payload['results'][0]['agent'] == 'Agente Validador de Datos'
        assert payload['results'][-1]['agent'] == 'Agente de Tarificación'

        payment = client.post(
            f"/packages/{registered['id']}/pay",
            headers=auth(customer),
            json={'method': 'tarjeta_prueba'},
        )
        assert payment.status_code == 200
        payment_payload = payment.json()
        assert payment_payload['package']['payment_status'] == 'Pagado'
        assert payment_payload['package']['status'] == 'Listo para despacho'
        assert payment_payload['automation_resumed'] is True


def test_driver_cannot_skip_route_and_delivery_states():
    with TestClient(app) as client:
        driver = login(client, 'repartidor@packia.com', 'Repartidor123*')
        packages = client.get('/packages/my', headers=auth(driver)).json()
        ready = next(p for p in packages if p['status'] == 'Listo para despacho')

        premature = client.post(
            f"/packages/{ready['id']}/delivery",
            headers=auth(driver),
            json={'delivered': True, 'receiver_name': 'Persona Receptora'},
        )
        assert premature.status_code == 409

        start = client.post(f"/packages/{ready['id']}/start-route", headers=auth(driver), json={'observation': 'Salida de almacén confirmada'})
        assert start.status_code == 200
        assert start.json()['status'] == 'En ruta'

        delivery = client.post(
            f"/packages/{ready['id']}/delivery",
            headers=auth(driver),
            json={'delivered': True, 'receiver_name': 'Persona Receptora', 'observation': 'Entrega conforme'},
        )
        assert delivery.status_code == 200
        assert delivery.json()['status'] == 'Entregado'


def test_failed_delivery_cannot_bypass_retry_policy():
    with TestClient(app) as client:
        driver = login(client, 'repartidor@packia.com', 'Repartidor123*')
        packages = client.get('/packages/my', headers=auth(driver)).json()
        failed = next(p for p in packages if p['status'] == 'No entregado')
        direct_start = client.post(
            f"/packages/{failed['id']}/start-route",
            headers=auth(driver),
            json={'observation': 'Intento de salto de política'},
        )
        assert direct_start.status_code == 409
        retry = client.post(
            f"/packages/{failed['id']}/retry-delivery",
            headers=auth(driver),
            json={'observation': 'Reintento programado correctamente'},
        )
        assert retry.status_code == 200
        assert retry.json()['status'] == 'En ruta'


def test_chatbot_returns_structured_package_quote_and_ticket():
    with TestClient(app) as client:
        token = login(client, 'cliente@packia.com', 'Cliente123*')
        headers = auth(token)

        tracking = client.post('/chat/message', headers=headers, json={'message': 'Rastrear PKIA-1002'})
        assert tracking.status_code == 200
        assert tracking.json()['ai_mode'] == 'rules'
        assert tracking.json()['ai_fallback_used'] is False
        body = tracking.json()
        assert body['tool_used'] == 'get_package_status'
        assert body['data']['type'] == 'package_status'
        assert body['data']['package']['code'] == 'PKIA-1002'
        conversation_id = body['conversation_id']

        quote = client.post('/chat/message', headers=headers, json={
            'message': 'Cotizar Lima a Trujillo, 2 kg',
            'conversation_id': conversation_id,
        })
        assert quote.status_code == 200
        quote_body = quote.json()
        assert quote_body['tool_used'] == 'calculate_shipping_quote'
        assert quote_body['data']['type'] == 'quote'
        assert quote_body['data']['quote']['total_pen'] > 0

        ticket = client.post('/chat/message', headers=headers, json={
            'message': 'Crear reclamo PKIA-1002: mi paquete tiene un retraso y necesito una revisión',
            'conversation_id': conversation_id,
        })
        assert ticket.status_code == 200
        ticket_body = ticket.json()
        assert ticket_body['tool_used'] == 'create_support_ticket'
        assert ticket_body['data']['type'] == 'ticket'
        assert ticket_body['data']['ticket']['status'] == 'Abierto'


def test_public_chatbot_limits_package_information():
    with TestClient(app) as client:
        response = client.post('/chat/public', json={'message': 'Rastrear PKIA-1002'})
        assert response.status_code == 200
        package = response.json()['data']['package']
        assert package['code'] == 'PKIA-1002'
        assert package['origin_city'] == 'Información protegida'
        assert package.get('id') is None
