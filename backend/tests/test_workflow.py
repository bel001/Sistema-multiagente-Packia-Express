import pytest
from fastapi import HTTPException

from app.workflow import assert_transition, can_transition


def test_valid_role_transitions():
    assert can_transition('Registrado', 'Recibido en almacén', 'operador')
    assert can_transition('Listo para despacho', 'En ruta', 'repartidor')
    assert can_transition('En ruta', 'Entregado', 'repartidor')


def test_invalid_skip_is_rejected():
    with pytest.raises(HTTPException):
        assert_transition('Registrado', 'En ruta', 'repartidor')
