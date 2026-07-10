import pytest
from core.bridge import EventBridge

class MockAlertReceiver:
    """Clase auxiliar que soporta weakref para capturar alertas en los tests."""
    def __init__(self):
        self.alerts = []

    def capture_alert(self, message: str):
        self.alerts.append(message)

def test_event_bridge_filtering():
    """Valida que las reglas lógicas del EventBridge aíslen los datos anómalos de telemetría."""
    bridge = EventBridge()
    receiver = MockAlertReceiver()

    # Conectar usando el metodo de nuestra clase personalizada (compatible con weakref)
    bridge.alert_signal.connect(receiver.capture_alert)

    # Caso seguro (No genera alerta)
    safe_data = {"sensor_id": "TEMP_01", "type": "Temperatura", "value": 45.0}
    bridge.route_and_filter(safe_data)
    assert len(receiver.alerts) == 0

    # Caso peligroso (Supera los 85 grados)
    danger_data = {"sensor_id": "TEMP_01", "type": "Temperatura", "value": 92.5}
    bridge.route_and_filter(danger_data)
    assert len(receiver.alerts) == 1
    assert "ALERTA CRÍTICA" in receiver.alerts[0]