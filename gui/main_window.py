import sys
from PySide6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                               QPushButton, QTextEdit, QLabel, QTableWidget, QTableWidgetItem, QHeaderView)
from PySide6.QtCore import Qt
from core.emitters import SensorEmitter
from core.bridge import EventBridge
from gui.workers import WorkerThread
from gui.components import LedIndicator


class NexusDashboard(QMainWindow):
    """ Dashboard de Control de Telemetría Industrial - Nexus Industrial Solutions """

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Dashboard de Control Nexus v1.0")
        self.resize(900, 600)

        # Aplicar el estilo moderno en Modo Oscuro y alta accesibilidad preferido por Nayib
        self.setStyleSheet("""
            QMainWindow { background-color: #1a202c; }
            QWidget { background-color: #1a202c; color: #e2e8f0; font-family: 'Segoe UI', Arial; }
            QPushButton { background-color: #3182ce; color: white; border-radius: 4px; padding: 8px 15px; font-weight: bold; border: none; }
            QPushButton:hover { background-color: #2b6cb0; }
            QPushButton:disabled { background-color: #4a5568; color: #a0aec0; }
            QTextEdit { background-color: #10141d; color: #48bb78; border: 1px solid #2d3748; font-family: Consolas, monospace; }
            QTableWidget { background-color: #2d3748; gridline-color: #4a5568; border: none; }
            QHeaderView::section { background-color: #1a202c; color: #e2e8f0; padding: 5px; border: 1px solid #4a5568; font-weight: bold; }
            QLabel { font-size: 11pt; }
        """)

        # Inicialización del Core de Eventos y Puentes
        self.bridge = EventBridge()
        self.workers = []

        # Configurar la Interfaz de Usuario
        self._init_ui()

        # Conectar señales del EventBridge a los slots de actualización visual de la UI
        self.bridge.outbound_signal.connect(self.update_telemetry_display)
        self.bridge.alert_signal.connect(self.log_alert_message, priority=10)  # Mayor prioridad para alertas

    def _init_ui(self):
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        main_layout = QVBoxLayout(main_widget)

        # Encabezado Comercial
        title = QLabel("NEXUS INDUSTRIAL SOLUTIONS | MONITOR DE PLANTA REACTIVO")
        title.setStyleSheet("font-size: 14pt; font-weight: bold; color: #3182ce; letter-spacing: 1px;")
        main_layout.addWidget(title)

        # Panel de Controles Superiores
        ctrl_layout = QHBoxLayout()
        self.btn_start = QPushButton("Iniciar Monitoreo (1,000 Hz/S)")
        self.btn_stop = QPushButton("Detener Sistema")
        self.btn_stop.setEnabled(False)

        self.led_status = LedIndicator()
        self.lbl_led = QLabel("Estado del Sistema: OPERATIVO")

        ctrl_layout.addWidget(self.btn_start)
        ctrl_layout.addWidget(self.btn_stop)
        ctrl_layout.addSpacing(20)
        ctrl_layout.addWidget(self.led_status)
        ctrl_layout.addWidget(self.lbl_led)
        ctrl_layout.addStretch()
        main_layout.addLayout(ctrl_layout)

        # Tabla de Datos en Tiempo Real
        self.table = QTableWidget(2, 3)
        self.table.setHorizontalHeaderLabels(["ID Sensor", "Tipo", "Valor Actual"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().setVisible(False)

        # Llenado inicial estático para mapear las filas
        self.table.setItem(0, 0, QTableWidgetItem("TEMP_01"))
        self.table.setItem(0, 1, QTableWidgetItem("Temperatura"))
        self.table.setItem(0, 2, QTableWidgetItem("0.0 °C"))

        self.table.setItem(1, 0, QTableWidgetItem("PRES_01"))
        self.table.setItem(1, 1, QTableWidgetItem("Presión"))
        self.table.setItem(1, 2, QTableWidgetItem("0.0 PSI"))
        main_layout.addWidget(self.table)

        # Consola de Eventos y Alertas de Sistema
        main_layout.addWidget(QLabel("Consola Analítica de Eventos en Tiempo Real (Slots Activos):"))
        self.console = QTextEdit()
        self.console.setReadOnly(True)
        main_layout.addWidget(self.console)

        # Conectar los botones de la interfaz (Control Bidireccional)
        self.btn_start.clicked.connect(self.start_monitoring_system)
        self.btn_stop.clicked.connect(self.stop_monitoring_system)

    def start_monitoring_system(self):
        """Inicia los hilos de trabajo bajo alta frecuencia."""
        self.btn_start.setEnabled(False)
        self.btn_stop.setEnabled(True)
        self.console.append("[SISTEMA] Inicializando hilos de adquisición de datos a alta frecuencia...")

        # Instanciar sensores de hardware simulados
        sensor_temp = SensorEmitter("TEMP_01", "Temperatura", 20.0, 100.0)
        sensor_pres = SensorEmitter("PRES_01", "Presión", 30.0, 140.0)

        # Configurar hilos a una frecuencia masiva (500 Hz por hilo = 1,000 lecturas/seg totales)
        self.worker_temp = WorkerThread(sensor_temp, frequency_hz=500.0)
        self.worker_pres = WorkerThread(sensor_pres, frequency_hz=500.0)

        # Conectar las salidas de Qt directamente a nuestro ruteador/EventBridge centralizado
        # Aquí se demuestra el salto seguro del hilo secundario al principal de la GUI
        self.worker_temp.qt_data_ready.connect(lambda d: self.bridge.throttling_filter(d, interval_sec=0.04))
        self.worker_pres.qt_data_ready.connect(lambda d: self.bridge.throttling_filter(d, interval_sec=0.04))

        # Gestión asíncrona de excepciones capturadas sin colgar el hilo
        self.worker_temp.qt_error_occurred.connect(self.handle_async_hardware_error)
        self.worker_pres.qt_error_occurred.connect(self.handle_async_hardware_error)

        # Guardar instancias de hilos para evitar recolección prematura
        self.workers.extend([self.worker_temp, self.worker_pres])

        # Lanzar hilos al pool de ejecución de la CPU
        self.worker_temp.start()
        self.worker_pres.start()
        self.led_status.set_state("OK")

    def update_telemetry_display(self, data: dict):
        """Slot encargado del Renderizado en UI mediante la señal filtrada."""
        s_id = data["sensor_id"]
        val = data["value"]

        if s_id == "TEMP_01":
            self.table.setItem(0, 2, QTableWidgetItem(f"{val} °C"))
            self.console.append(f"[EMISIÓN] Telemetría recibida en Slot UI -> {s_id}: {val} °C")
        elif s_id == "PRES_01":
            self.table.setItem(1, 2, QTableWidgetItem(f"{val} PSI"))
            self.console.append(f"[EMISIÓN] Telemetría recibida en Slot UI -> {s_id}: {val} PSI")

    def log_alert_message(self, message: str):
        """Slot prioritario para el manejo inmediato de advertencias industriales."""
        self.console.append(f"<font color='#dd6b20'><b>[FILTRO ALERTA] {message}</b></font>")
        self.led_status.set_state("WARN")

    def handle_async_hardware_error(self, sensor_id: str, err_msg: str):
        """Manejo elegante de excepciones críticas de hardware sin cuelgues."""
        self.console.append(
            f"<font color='#e53e3e'><b>[ERROR HARDWARE] Sensor {sensor_id} desconectado: {err_msg}</b></font>")
        self.led_status.set_state("CRIT")

    def stop_monitoring_system(self):
        """Termina de forma limpia las subrutinas asíncronas."""
        self.console.append("[SISTEMA] Deteniendo hilos de telemetría de forma segura...")
        for worker in self.workers:
            worker.stop()
        self.workers.clear()

        self.btn_start.setEnabled(True)
        self.btn_stop.setEnabled(False)
        self.console.append("[SISTEMA] Monitoreo finalizado en modo seguro.")
        self.led_status.set_state("OK")

    def closeEvent(self, event):
        """Garantiza la desconexión total de señales al cerrar la ventana para cero fugas de memoria."""
        self.stop_monitoring_system()
        event.accept()


def main():
    app = sys.argv if len(sys.argv) > 0 else []
    from PySide6.QtWidgets import QApplication
    qt_app = QApplication(app)
    dashboard = NexusDashboard()
    dashboard.show()
    sys.exit(qt_app.exec())


if __name__ == "__main__":
    main()