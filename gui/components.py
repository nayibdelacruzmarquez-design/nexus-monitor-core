from PySide6.QtWidgets import QFrame, QVBoxLayout, QLabel
from PySide6.QtCore import Qt

class LedIndicator(QFrame):
    """Widget personalizado que emula un indicador LED industrial."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(24, 24)
        self.set_state("OK")

    def set_state(self, state: str):
        if state == "OK":
            # Verde industrial suave
            self.setStyleSheet("background-color: #38a169; border-radius: 12px; border: 2px solid #2f855a;")
        elif state == "WARN":
            # Naranja/Ámbar de alerta
            self.setStyleSheet("background-color: #dd6b20; border-radius: 12px; border: 2px solid #c05621;")
        else:
            # Rojo de falla crítica
            self.setStyleSheet("background-color: #e53e3e; border-radius: 12px; border: 2px solid #9b2c2c;")