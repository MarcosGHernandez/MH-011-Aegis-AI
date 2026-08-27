# MH-011 Aegis AI — Catálogo Completo de Funciones y Arquitectura Técnica

> **Especificación Formal de Módulos, Funciones, Algoritmos y Catálogo de Evidencias Técnicas.**

---

## 1. Núcleo de Inteligencia Artificial (`sentinel_core/`)

### 1.1 `sentinel_core/detector.py` — `ThreatDetector`

Clase encargada de la inferencia de objetos con aceleración TensorRT/PyTorch y filtrado morfológico.

| Función / Método | Parámetros | Tipo Retorno | Descripción |
| :--- | :--- | :--- | :--- |
| `__init__` | `model_path: str, conf_threshold: float = 0.35, iou_threshold: float = 0.45` | `None` | Inicializa el modelo YOLOv8/v11 cargando pesos `.engine` (TensorRT) o `.pt` (CUDA/CPU). |
| `categorize_label` | `class_name: str` | `str` | Clasifica la etiqueta detectada en una de las 4 categorías maestras: `'person'`, `'vehicle'`, `'weapon'` u `'other'`. Suprime accesorios benignos (relojes, teléfonos, bolsos). |
| `determine_sub_type` | `label: str, category: str, width: float, height: float` | `str` | Discrimina entre `'firearm'` (arma de fuego) y `'bladed'` (arma blanca/cuchillo/machete) mediante reglas heurísticas y análisis de silueta. |
| `detect` | `frame: np.ndarray` | `List[DetectionResult]` | Ejecuta inferencia optimizada con `@torch.inference_mode()`, aplica filtros geométricos de relación de aspecto ($aspect > 6.0$) y cobertura de encuadre ($> 85\%$) para eliminar artefactos lineales (tubos/patas de muebles). |

#### Estructura de Datos `DetectionResult` (Dataclass):
- `bbox`: Tupla `(x1, y1, x2, y2)` en píxeles absolutos.
- `bbox_normalized`: Tupla `(norm_x1, norm_y1, norm_x2, norm_y2)` en rango $[0.0, 1.0]$.
- `confidence`: Nivel de certidumbre del modelo $[0.0, 1.0]$.
- `class_id`: Identificador numérico de la clase detectada.
- `class_name`: Nombre textual de la clase (ej. `pistol`, `knife`, `person`, `car`).
- `category`: Categoría principal (`'weapon'`, `'person'`, `'vehicle'`, `'other'`).
- `sub_type`: Subcategoría técnica (`'firearm'`, `'bladed'`, `'vehicle'`, `'person'`).
- `is_held`: Booleano que indica si el arma está activamente empuñada por una persona.

---

### 1.2 `sentinel_core/pose_estimator.py` — `PoseEstimator`

Clase encargada del seguimiento cinemático de los 17 puntos clave COCO.

| Función / Método | Parámetros | Tipo Retorno | Descripción |
| :--- | :--- | :--- | :--- |
| `__init__` | `model_path: str = "yolo11n-pose.pt", conf_threshold: float = 0.35` | `None` | Carga el modelo de estimación postural optimizado para inferencia en tiempo real. |
| `estimate` | `frame: np.ndarray` | `List[PersonPose]` | Extrae las coordenadas $(x, y)$ y confianza de visibilidad para los 17 puntos anatómicos de cada persona detectada en el encuadre. |

#### Constantes de Puntos Clave COCO:
- `0`: Nariz | `1-2`: Ojos (Izq/Der) | `3-4`: Orejas (Izq/Der)
- `5-6`: Hombros (Izq/Der) | `7-8`: Codos (Izq/Der) | `9-10`: Muñecas (Izq/Der)
- `11-12`: Caderas (Izq/Der) | `13-14`: Rodillas (Izq/Der) | `15-16`: Tobillos (Izq/Der)

---

### 1.3 `sentinel_core/behavior_engine.py` — `BehaviorEngine`

Motor heurístico y de análisis de comportamiento para evaluar el nivel de amenaza global.

| Función / Método | Parámetros | Tipo Retorno | Descripción |
| :--- | :--- | :--- | :--- |
| `calculate_angle_3pts` | `p1: Tuple[float, float], p2: Tuple[float, float], p3: Tuple[float, float]` | `float` | Calcula el ángulo trigonométrico interior en grados ($0^\circ - 180^\circ$) formado por tres articulaciones esqueléticas usando el producto punto. |
| `is_arm_extended` | `pose: PersonPose, arm_side: str = "right"` | `bool` | Evalúa si el brazo especificado forma un vector horizontal de puntería agresiva ($\ge 150^\circ$). |
| `is_point_in_polygon` | `point: Tuple[float, float], polygon: List[Tuple[float, float]]` | `bool` | Implementa el algoritmo de raycasting espacial para determinar si un punto se encuentra dentro de un polígono cerrado (RoI). |
| `check_roi_intrusion` | `detections: List[DetectionResult], poses: List[PersonPose]` | `bool` | Verifica si el centroide de alguna persona o vehículo ha violado el perímetro de seguridad configurado. |
| `correlate_weapon_proximity` | `detections: List[DetectionResult], poses: List[PersonPose]` | `None` | Correlaciona la posición del arma detectada con las muñecas (`kpts[9]` y `kpts[10]`) o la caja anatómica de la persona, asignando `is_held = True`. |
| `evaluate` | `detections: List[DetectionResult], poses: List[PersonPose]` | `ThreatEvaluation` | Consolida todas las señales (armas empuñadas, vectores de tiro, intrusiones RoI y filtros contextuales) para producir la puntuación de amenaza final $[0.0, 1.0]$. |

---

### 1.4 `sentinel_core/rtsp_stream.py` — `RTSPStreamCapture`

Manejador asíncrono y resiliente de flujos de video para cámaras IP, RTSP, DroidCam y Webcams.

| Función / Método | Parámetros | Tipo Retorno | Descripción |
| :--- | :--- | :--- | :--- |
| `_normalize_source` | `url: Union[str, int]` | `Union[str, int]` | Detecta y normaliza automáticamente IPs de DroidCam (puerto 4747) formateándolas a `http://<IP>:4747/video`. |
| `_open_capture` | `None` | `cv2.VideoCapture` | Inicializa el socket de captura con búferes reducidos (`CAP_PROP_BUFFERSIZE = 1`) y backend `CAP_DSHOW` / `CAP_FFMPEG`. |
| `_capture_loop` | `None` | `None` | Hilo secundario continuo que lee los cuadros más recientes, descartando tramas viejas para garantizar cero retardo acumulativo. |
| `read` | `None` | `Tuple[bool, Optional[np.ndarray]]` | Retorna el último cuadro capturado o un frame sintético de contingencia si se interrumpe la red. |
| `stop` | `None` | `None` | Cierra limpiamente el hilo de captura y libera el descriptor del dispositivo de video. |

---

## 2. Servidor Backend y API REST/WebSocket (`backend/`)

### 2.1 Módulo Principal (`backend/main.py`)

| Función / Endpoint | Tipo / Método | Descripción |
| :--- | :--- | :--- |
| `lifespan(app)` | Context Manager | Inicializa la base de datos SQLite, carga configuraciones de umbrales y RoI, arranca el worker de evidencias y detiene cámaras al apagar el servidor. |
| `_run_pipeline_sync` | Worker Interno | Ejecuta la tubería completa de inferencia (`ThreatDetector` + `PoseEstimator` + `BehaviorEngine`) en un subproceso aislado de CPU. |
| `camera_inference_loop(cam_id)` | Async Task | Bucle infinito por cámara que captura cuadros, ejecuta inferencia, actualiza el búfer MJPEG y emite telemetría por WebSocket. |
| `video_evidence_recorder_worker` | Async Queue Worker | Procesa la cola de evidencias en segundo plano y compila clips MP4 de 5 segundos codificados en H.264. |
| `ConnectionManager` | Gestor WebSocket | Maneja conexiones concurrentes del navegador y transmite paquetes de telemetría a $\le 5\text{ ms}$. |

#### Catálogo de Endpoints de la API REST:
- `GET /api/health`: Estado de salud, conteo de cámaras activas y uso de GPU.
- `POST /api/auth/token`: Autenticación de operadores mediante OAuth2 Password Flow con JWT.
- `GET /api/cameras`: Lista de cámaras configuradas con estado de conexión.
- `POST /api/cameras`: Registro de nuevas cámaras (Webcam, DroidCam, RTSP).
- `PUT /api/cameras/{id}`: Modificación de parámetros de cámara (nombre, URL, estado activo/inactivo).
- `DELETE /api/cameras/{id}`: Eliminación de cámara y detención de su hilo de procesamiento.
- `GET /api/thresholds`: Obtención de umbrales de alerta y sensibilidad de modelos.
- `POST /api/thresholds`: Actualización en caliente de umbrales sin reiniciar el servicio.
- `GET /api/roi`: Lectura de los vértices poligonales de la zona de seguridad.
- `POST /api/roi`: Guardado de nuevos perímetros trazados por el operador.
- `GET /api/evidence`: Listado de todos los clips de incidentes grabados con metadatos.
- `GET /api/evidence/download/{file}`: Descarga directa del archivo MP4 de evidencia forense.
- `GET /api/report/csv`: Generación y descarga en 1-clic del reporte de auditoría en formato CSV.
- `GET /api/video_feed/{camera_id}`: Streaming de video continuo multipart MJPEG de ultra baja latencia.
- `WS /ws/telemetry`: Canal bidireccional WebSocket para la transmisión de telemetría en tiempo real.

---

## 3. Arquitectura Frontend React (`frontend_react/`)

| Componente | Archivo | Responsabilidad Operativa |
| :--- | :--- | :--- |
| `App` | `App.jsx` | Orquestador principal, gestor de estado global, conexión WebSocket de telemetría y sintetizador de sirena WebAudio API. |
| `CameraCard` | `CameraCard.jsx` | Renderiza el flujo MJPEG de video y superpone el canvas interactivo con cajas delimitadoras tácticas y esqueletos anatómicos. |
| `RoiDrawerModal` | `RoiDrawerModal.jsx` | Modal interactivo para trazar vértices poligonales sobre el video en vivo de la cámara. |
| `SettingsModal` | `SettingsModal.jsx` | Calibrador de sensibilidad: sliders dinámicos para confianza YOLO, umbral de amenaza y volumen de alarma. |
| `EvidenceVaultModal` | `EvidenceVaultModal.jsx` | Bóveda forense con reproductor de video de incidentes, visor de metadatos JSON y exportación CSV. |
| `AddCameraModal` | `AddCameraModal.jsx` | Asistente para agregar cámaras USB, flujos RTSP o cámaras móviles DroidCam. |
| `EditCameraModal` | `EditCameraModal.jsx` | Modal de edición rápida de fuentes y configuración de hardware de video. |
| `LoginOverlay` | `LoginOverlay.jsx` | Pantalla de inicio de sesión táctica con validación de credenciales JWT. |
