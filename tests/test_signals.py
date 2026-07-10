import pytest
import gc
from core.signals import Signal


class MockReceiver:
    def __init__(self):
        self.received_data = None
        self.call_order = []

    def slot_a(self, data):
        self.received_data = data
        self.call_order.append("A")

    def slot_b(self, data):
        self.call_order.append("B")


def test_signal_emission_and_priority():
    """Valida la entrega de argumentos y la ejecución en base al orden de prioridad establecido."""
    sig = Signal()
    receiver = MockReceiver()

    # Conectar con prioridades distintas
    sig.connect(receiver.slot_a, priority=1)
    sig.connect(receiver.slot_b, priority=10)  # Debe ejecutarse antes B por mayor prioridad

    payload = {"metric": 42.0}
    sig.emit(payload)

    assert receiver.received_data == payload
    assert receiver.call_order == ["B", "A"]


def test_memory_leak_prevention():
    """Verifica que el uso de weakref prevenga fugas de memoria si el receptor es eliminado."""
    sig = Signal()
    receiver = MockReceiver()

    sig.connect(receiver.slot_a)

    # Confirmar conexión inicial
    assert len(sig._slots) == 1

    # Destruir la instancia fuerte del receptor de forma deliberada
    del receiver
    gc.collect()  # Forzar llamada del Garbage Collector

    # Emitir fuerza la limpieza de referencias muertas dentro de la clase Signal
    sig.emit("test")
    assert len(sig._slots) == 0