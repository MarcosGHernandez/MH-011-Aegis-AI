---

### `AGENTS.md`

```markdown
# AGENTS.md - Contexto y Guía Operativa para Agentes de Código (AI Instruct)

Este documento contiene las reglas de arquitectura, convenciones de código y el contexto técnico exhaustivo de **Sentinel**. Todo agente de inteligencia artificial o desarrollador que genere código para este repositorio **DEBE** seguir estrictamente las pautas descritas a continuación.

---

## Contexto Operativo y Dominio del Proyecto

Sentinel es un sistema de seguridad de **grado industrial** diseñado para ejecutarse en entornos **Edge** (servidores locales, hardware industrial o laptops de alto rendimiento con GPU NVIDIA dedicada). 

### Restricciones de Dominio Clave:
1. **Zero-Latency Constraint**: La latencia total del pipeline por frame (ingesta + inferencia + lógica de comportamiento + transmisión) **NO DEBE SUPERAR los 20 ms**. Queda estrictamente prohibido introducir llamadas bloqueantes en el hilo de captura o en la ruta crítica de inferencia.
2. **GPU Memory Allocation**: Todo el preprocesamiento de imágenes (redimensionamiento, normalización de color, conversión BGR a RGB) debe realizarse mediante Tensores de PyTorch/CUDA o funciones aceleradas por hardware para evitar transferencias innecesarias entre la memoria RAM del sistema (Host) y la VRAM de la GPU (Device).
3. **Resiliencia RTSP**: Las cámaras IP pueden perder paquetes o desconectarse. Los módulos de ingesta de video deben tolerar reconexiones automáticas sin arrojar excepciones que detengan el servidor.

---

## Convenciones de Código e Ingeniería de Software

1. **Python General**:
   * Utilizar **Python 3.10+**.
   * Type Hinting **obligatorio** en todas las firmas de funciones y métodos (`typing.List`, `typing.Dict`, `typing.Optional`, `typing.Tuple`, `numpy.ndarray`, `torch.Tensor`).
   * Documentación tipo Docstrings estilo Google en todas las clases y métodos públicos.
2. **Estructura Modular**:
   * Ningún archivo debe concentrar múltiples responsabilidades. Separar la captura de video (`rtsp_stream.py`), los motores de inferencia (`detector.py`, `pose_estimator.py`), la heurística de comportamiento (`behavior_engine.py`) y la entrega de datos (`backend/`).
3. **Manejo de Excepciones y Logging**:
   * Utilizar el módulo nativo `logging` (prohibido utilizar `print()` en componentes del motor core o backend).
   * Capturar excepciones específicas. No usar `except Exception:` genéricos en la ruta crítica de procesamiento.

---

## Guía de Módulos Técnicos

### 1. `sentinel_core/rtsp_stream.py`
* Debe implementar un hilo secundario (`threading.Thread` o proceso aislado) que ejecute un bucle de lectura sin buffer (`cv2.CAP_FFMPEG` con `fflags=nobuffer`).
* La función `.read()` sólo debe entregar el **último frame recuperado** (drop de frames obsoletos) para prevenir acumulación de lag.

### 2. `sentinel_core/detector.py`
* Debe encapsular la carga e inferencia de modelos YOLOv10 / YOLOv9.
* Debe admitir la carga de motores **TensorRT (`.engine`)** en precisión FP16 como modo primario de producción, y archivos PyTorch (`.pt`) únicamente para fallback o pruebas.
* Las salidas deben retornar bounding boxes en formato $(x_1, y_1, x_2, y_2)$, puntuación de confianza ($confidence$) y la clase correspondiente.

### 3. `sentinel_core/pose_estimator.py` & `behavior_engine.py`
* Extracción de keypoints esqueléticos (17 puntos de control estándar COCO).
* **Reglas de Comportamiento Agresivo**:
  * **Arma + Brazos Extendidos**: Vector entre hombro, codo y muñeca alineado horizontalmente con ángulo $\approx 180^\circ$ apuntando hacia un tercero o la cámara.
  * **Intrusión en RoI**: Verificación de si los keypoints o bounding boxes intersectan polígonos de Zonas Restringidas definidos en la configuración.
  * **Filtro Contextual**: Desactivar/Reducir sensibilidad de alerta si la clase `cuchillo` es detectada pero el entorno está marcado como `cocina/comida` Y la pose corporal no presenta vectores de extensión ni movimiento brusco.

### 4. `backend/` (FastAPI Asíncrono)
* `main.py` debe gestionar los ciclos de vida del motor mediante eventos de `lifespan` de FastAPI.
* Los endpoints WebSocket deben transmitir JSONs estructurados de bajo peso conteniendo únicamente metadatos de detección (coordenadas relativas, etiquetas, nivel de amenaza de 0.0 a 1.0).
* Ninguna tarea de I/O pesada (como guardar un archivo de video de evidencia a disco) debe ejecutarse de forma síncrona dentro del WebSocket loop. Utilizar `BackgroundTasks` o colas asíncronas (`asyncio.Queue`).

---

## Instrucciones de Generación de Código para Agentes

Al implementar o modificar cualquier módulo de este repositorio:
1. Revisa primero este archivo `AGENTS.md` y `README.md` para garantizar la alineación con la arquitectura.
2. Escribe código idempotente y defensivo.
3. Asegura que los tipos de datos en la frontera entre módulos (ej. de `detector.py` a `behavior_engine.py`) utilicen dataclasses o esquemas pydantic para asegurar contratos de datos estrictos.
4. Mantén la modularidad y sigue la estructura de directorios establecida.