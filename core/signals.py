import threading
import weakref
import inspect
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("NexusSignal")


class Signal:
    """
    Implementación nativa, thread-safe y libre de fugas de memoria
    del patrón Señales y Slots mediante referencias débiles (weakref).
    """

    def __init__(self):
        self._slots = []
        self._lock = threading.Lock()

    def connect(self, slot, priority=0):
        """Conecta un slot (callback) a la señal con una prioridad específica (mayor valor = mayor prioridad)"""
        with self._lock:
            # Si el slot es un método de instancia, creamos una referencia débil para evitar ciclos
            if inspect.ismethod(slot):
                ref = weakref.WeakMethod(slot)
            else:
                ref = weakref.ref(slot)

            # Evitar duplicados
            if any(s['ref']() == slot for s in self._slots if s['ref']() is not None):
                return

            self._slots.append({'ref': ref, 'priority': priority})
            # Ordenar por prioridad descendente
            self._slots.sort(key=lambda x: x['priority'], reverse=True)

    def disconnect(self, slot):
        """Desconecta de forma segura un slot para que deje de recibir emisiones."""
        with self._lock:
            self._slots = [s for s in self._slots if s['ref']() is not None and s['ref']() != slot]

    def emit(self, *args, **kwargs):
        """Emite argumentos a todos los slots conectados en orden de prioridad."""
        slots_to_call = []
        with self._lock:
            # Limpiar referencias muertas y recolectar las vivas
            active_slots = []
            for s in self._slots:
                callable_slot = s['ref']()
                if callable_slot is not None:
                    active_slots.append(s)
                    slots_to_call.append(callable_slot)
            self._slots = active_slots

        # Ejecución de los slots fuera del lock para evitar deadlocks
        for slot in slots_to_call:
            try:
                slot(*args, **kwargs)
            except Exception as e:
                logger.error(f"Error ejecutando slot {slot}: {e}")


# Decorador para declarar de forma limpia las señales en una clase (Azúcar Sintáctico)
def reactive_component(cls):
    """Decorador de clase que inicializa automáticamente los atributos que terminan en '_signal'."""
    orig_init = cls.__init__

    def __init__(self, *args, **kwargs):
        # Buscar anotaciones o convenciones para inicializar señales automáticamente
        for attr, attr_type in getattr(cls, '__annotations__', {}).items():
            if attr_type == Signal:
                setattr(self, attr, Signal())
        orig_init(self, *args, **kwargs)

    cls.__init__ = __init__
    return cls