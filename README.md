# Nexus Industrial Solutions - Arquitectura Reactiva en Entornos Críticos

Este proyecto implementa el sistema **NexusMonitor Core**, una arquitectura de software de telemetría y monitoreo industrial completamente desacoplada y orientada a eventos. Diseñado para entornos críticos de manufactura, el sistema soluciona los problemas de congelamiento de interfaz de usuario (UI), fugas de memoria y acoplamiento monolítico presentes en sistemas legados mediante un mecanismo personalizado de **Señales y Slots Thread-Safe**.

---

## Descripción de la Arquitectura

La arquitectura se fundamenta en el patrón de diseño **Observer**, abstrayendo por completo la capa de adquisición de hardware de la capa de presentación visual:
* **Core Lógico Puro:** Las clases `Signal` y `SensorEmitter` operan de forma nativa en Python sin dependencias de frameworks gráficos. La clase `Signal` implementa un registro seguro basado en hilos y utiliza referencias débiles (`weakref`) para evitar ciclos de retención y asegurar una recolección de basura óptima.
* **EventBridge Intermediario:** Centraliza los flujos lógicos, aplicando reglas dinámicas de filtrado industrial (aislamiento de anomalías o alarmas fuera de rango) y un mecanismo de *Throttling* para evitar la saturación del bucle de eventos visual ante ráfagas densas de datos.
* **Capa Asíncrona GUI:** Integra trabajadores basados en hilos dedicados (`QThread`) utilizando **PySide6**, garantizando que la adquisición masiva de datos ocurra en background y la comunicación hacia el hilo principal de renderizado visual ocurra mediante el paso seguro de mensajes internos de Qt.

---

## Diagrama de Secuencia

El siguiente diagrama ilustra el flujo completo de una señal desde que el hardware simulado genera un evento en el hilo secundario hasta su procesamiento y renderizado seguro en los slots de la UI (Hilo Principal).

```mermaid
sequenceDiagram
    autonumber
    actor HW as Hardware Simulado (Hilo Secundario)
    participant SE as SensorEmitter (Python Puro)
    participant WT as WorkerThread (QThread)
    participant EB as EventBridge (Filtros/Throttling)
    participant UI as NexusDashboard (Main UI Thread)

    loop Cada ciclo de muestreo (alta frecuencia)
        HW->>SE: Genera lectura cruda de datos
        Note over SE: Empaqueta payload<br/>(sensor_id, value, timestamp)
        SE->>WT: data_ready.emit(payload) [Signal Core]
        Note over WT: Captura evento en background<br/>sin bloquear la app
        WT->>EB: qt_data_ready.emit(payload) [Signal]
        
        Note over EB: throttling_filter()<br/>(Asegura intervalo >= 0.04s)
        
        alt Pasa el filtro de Throttling
            EB->>UI: outbound_signal.emit(data)
            Note over UI: update_telemetry_display()<br/>Renderiza cambios en tabla y consola
        else Filtrado por alta frecuencia (Throttled)
            Note over EB: Descarta señal excedente<br/>para proteger el renderizado
        end

        alt El valor excede el umbral crítico
            EB->>UI: alert_signal.emit(mensaje_alerta) [Prioridad 10]
            Note over UI: log_alert_message()<br/>Enciende indicador LED en ámbar/rojo
        end
    end

    alt Excepción o Fallo de lectura física
        HW->>SE: Levanta IOError
        SE->>WT: error_occurred.emit(sensor_id, msg)
        WT->>UI: qt_error_occurred.emit(sensor_id, msg)
        Note over UI: handle_async_hardware_error()<br/>Muestra error visual sin colgar la UI
    end
```
## Requisitos del Sistema e Instalación
1. Python 3.10 o superior configurado en el entorno de desarrollo (PyCharm).
2. Instalación de dependencias del proyecto:
```Bash
pip install -r requirements.txt
```
## Instrucciones de Ejecución
Para iniciar el Dashboard de Control en tiempo real con su interfaz en Modo Oscuro y soporte de alta carga, ejecuta el paquete gráfico desde la raíz del proyecto utilizando la terminal:
```Bash
python -m gui.main_window
```
## Ejecución de Pruebas Automatizadas
```Bash
pytest -v
```