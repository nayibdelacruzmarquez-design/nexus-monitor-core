from PySide6.QtCore import QThread, Signal as pyqtSignal
from core.emitters import SensorEmitter

class WorkerThread(QThread):
    """
    Hilo de trabajo seguro de PyQt6 que encapsula los emisores lógicos
    y transmite datos de forma asíncrona mediante hilos dedicados.
    """
    # Definición de señales nativas de PyQt6 para comunicación inter-hilos segura
    qt_data_ready = pyqtSignal(dict)
    qt_error_occurred = pyqtSignal(str, str)

    def __init__(self, sensor_emitter: SensorEmitter, frequency_hz: float):
        super().__init__()
        self.emitter = sensor_emitter
        self.frequency_hz = frequency_hz

        # Conectar el núcleo en Python puro al puente de hilos de Qt
        self.emitter.data_ready.connect(self._handle_core_data)
        self.emitter.error_occurred.connect(self._handle_core_error)

    def _handle_core_data(self, data):
        # Reemitir a través del canal de comunicación inter-hilos seguro de Qt
        self.qt_data_ready.emit(data)

    def _handle_core_error(self, sensor_id, err_msg):
        self.qt_error_occurred.emit(sensor_id, err_msg)

    def run(self):
        """Punto de entrada del hilo secundario."""
        self.emitter.simulate_hardware_stream(self.frequency_hz)

    def stop(self):
        """Detiene el bucle de hardware y el hilo."""
        self.emitter.stop()
        self.wait()