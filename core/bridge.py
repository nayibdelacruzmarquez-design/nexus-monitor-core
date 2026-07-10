import time
from core.signals import Signal

class EventBridge:
    """ Intermediario arquitectónico para el procesamiento avanzado de señales. """
    def __init__(self):
        self.outbound_signal = Signal()
        self.alert_signal = Signal()
        self._last_processed_times = {}

    def route_and_filter(self, data: dict):
        """Recibe señales crudas, aplica filtrado de umbrales y emite alertas."""
        sensor_type = data.get("type")
        val = data.get("value")

        # Regla de Filtrado Industrial: Alerta si se superan los límites de seguridad
        if sensor_type == "Temperatura" and val > 85.0:
            self.alert_signal.emit(f"ALERTA CRÍTICA: {data['sensor_id']} sobrepasó umbral de seguridad: {val}°C")
        elif sensor_type == "Presión" and val > 120.0:
            self.alert_signal.emit(f"ALERTA CRÍTICA: {data['sensor_id']} sobrepasó presión máxima: {val} PSI")

        # Propagar al canal general de procesamiento
        self.outbound_signal.emit(data)

    def throttling_filter(self, data: dict, interval_sec: float = 0.05):
        """
        Filtro de Throttling para mitigar la saturación de la GUI bajo alta frecuencia.
        Solo deja pasar una señal por sensor si ha transcurrido el 'interval_sec'.
        """
        sensor_id = data.get("sensor_id")
        now = time.time()
        last_time = self._last_processed_times.get(sensor_id, 0)

        if now - last_time >= interval_sec:
            self._last_processed_times[sensor_id] = now
            self.outbound_signal.emit(data)