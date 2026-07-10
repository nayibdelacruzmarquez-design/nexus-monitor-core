import time
import random
import threading
from core.signals import Signal, reactive_component


@reactive_component
class SensorEmitter:
    """ Emisor lógico de telemetría industrial. """
    data_ready: Signal  # Declaración tipada para el decorador
    error_occurred: Signal

    def __init__(self, sensor_id: str, sensor_type: str, min_val: float, max_val: float):
        self.sensor_id = sensor_id
        self.sensor_type = sensor_type
        self.min_val = min_val
        self.max_val = max_val
        self.running = False

        # Inicialización explícita por seguridad si no se usan anotaciones
        self.data_ready = Signal()
        self.error_occurred = Signal()

    def simulate_hardware_stream(self, frequency_hz: float):
        """Genera un flujo de datos continuo en un hilo secundario."""
        self.running = True
        delay = 1.0 / frequency_hz

        while self.running:
            try:
                # Simular falla aleatoria de hardware (1% de probabilidad) para el manejo de errores
                if random.random() < 0.01:
                    raise IOError(f"Fallo crítico de comunicación en sensor {self.sensor_id}")

                value = random.uniform(self.min_val, self.max_val)
                # Agregar una anomalía ocasional para probar filtros
                if random.random() < 0.05:
                    value *= 1.3

                payload = {
                    "sensor_id": self.sensor_id,
                    "type": self.sensor_type,
                    "value": round(value, 2),
                    "timestamp": time.time()
                }
                self.data_ready.emit(payload)

            except Exception as e:
                self.error_occurred.emit(self.sensor_id, str(e))

            time.sleep(delay)

    def stop(self):
        self.running = False