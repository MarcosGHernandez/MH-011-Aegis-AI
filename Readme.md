# MH-011 Aegis AI — Industrial C4 Edge Security Command Platform

[![Python](https://img.shields.io/badge/Python-3.11%20%7C%203.12%20%7C%203.13-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688.svg)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-18-61DAFB.svg)](https://react.dev/)
[![TensorRT](https://img.shields.io/badge/NVIDIA-TensorRT%20FP16-76B900.svg)](https://developer.nvidia.com/tensorrt)
[![PyTorch](https://img.shields.io/badge/PyTorch-CUDA%20Accelerated-EE4C2C.svg)](https://pytorch.org/)
[![License](https://img.shields.io/badge/License-Proprietary-red.svg)]()

**MH-011 Aegis AI** es una plataforma de inteligencia artificial y analítica de video en tiempo real de grado industrial y latencia ultrarreducida (<= 20ms), diseñada para centros de comando y control C4/C5, infraestructuras críticas y despliegues Edge con aceleración de hardware por GPU (NVIDIA TensorRT FP16 / CUDA).

---

## 📌 Características Principales

1. **Pipeline de Inferencia Asíncrono de Cero Sobrecarga**:
   - Ejecución multihilo no bloqueante optimizada mediante `@torch.inference_mode()`.
   - Autoselección de kernels GPU acelerada con `torch.backends.cudnn.benchmark = True`.
   - Control de hilos secundarios en OpenCV (`cv2.setNumThreads(4)`) para evitar saturación de CPU.

2. **Motor Dual de Detección (TensorRT FP16 / PyTorch)**:
   - Inferencia de objetos en tiempo real con pesos optimizados `sentinel_best.engine` / `sentinel_best.pt`.
   - Clasificación tripartita en vivo:
     - **Personas (`PERSON`)**: Recuadro cian y seguimiento esquelético.
     - **Vehículos (`VEHICLE`)**: Detección perimetral y recuadro amarillo.
     - **Armas y Amenazas (`WEAPON`)**: Filtro estricto anti-falsos positivos que descarta accesorios personales (relojes, bolsos, carteras, mochilas).

3. **Estimación Esquelética y Análisis Biomecánico**:
   - Extracción continua de 17 puntos clave anatómicos COCO.
   - Detección heurística de vectores de amenaza y postura de puntería con brazos extendidos (~180°).

4. **Gestión Multicámara en Tiempo Real**:
   - Soporte nativo para Webcams USB (DSHOW/V4L2), cámaras IP de red y flujos RTSP/HTTP (incluyendo presets rápidos para DroidCam).
   - Generador de transmisiones continuas MJPEG y telemetría asíncrona WebSocket (`/ws/telemetry`).
   - Pantalla sintética de reconexión C4 en caso de pérdida de señal.

5. **Zonas de Restricción Interactivas (RoI Polygons)**:
   - Editor gráfico interactivo en Canvas para trazar perímetros y zonas restringidas de seguridad.
   - Algoritmo espacial punto-en-polígono por raycasting para detección inmediata de intrusiones.

6. **Bóveda de Evidencia y Auditoría Forense**:
   - Grabador en segundo plano de clips de video MP4 de 5 segundos con metadatos JSON al detectar alertas.
   - Exportación de auditoría completa de eventos en formato CSV para reportes de seguridad.

7. **Consola Web C4 Integrada**:
   - Interfaz táctica estilo militar/cyberpunk construida en React + Vite + Tailwind/Custom CSS.
   - Sintetizador sonoro WebAudio API para sirenas de alerta en consola C4.
   - Autenticación rápida basada en tokens JWT con cifrado `bcrypt`.

---

## 🏗️ Arquitectura del Sistema

```mermaid
graph TD
    A[Cámaras de Video: USB / RTSP / DroidCam] -->|Frames BGR| B[RTSPStreamCapture Worker]
    B -->|Frames en Memoria| C[Async Inference Pipeline]
    C -->|GPU TensorRT FP16| D[ThreatDetector]
    C -->|GPU PyTorch CUDA| E[PoseEstimator - 17 Keypoints]
    D --> F[BehaviorEngine]
    E --> F
    F -->|Evaluación de Amenazas & RoI| G[Event Hub & Queue]
    G -->|WebSocket /ws/telemetry| H[React C4 Frontend Console]
    G -->|MJPEG Stream /api/video_feed| H
    G -->|Grabación Asíncrona MP4| I[Evidence Vault & Audit CSV]
```

---

## 🚀 Despliegue e Instalación

### Requisitos del Sistema
- **Sistema Operativo**: Windows 10/11 (64-bit) o Linux (Ubuntu 22.04 LTS).
- **GPU**: NVIDIA GeForce RTX / Quadro / Tesla con soporte CUDA 11.8+ / 12.x.
- **Python**: 3.11, 3.12 o 3.13.
- **Node.js**: v18+ (para compilar frontend).

---

### Opción 1: Despliegue Rápido en 1 Clic (PowerShell - Windows)

```powershell
# Ejecutar script automatizado de compilación, test y lanzamiento
.\scripts\deploy.ps1
```

---

### Opción 2: Despliegue con Docker Compose

```bash
# Construir e iniciar contenedores con soporte GPU NVIDIA
docker compose up -d --build
```

---

### Opción 3: Ejecución Manual en Entorno Virtual

1. **Clonar el repositorio**:
   ```bash
   git clone https://github.com/MarcosGHernandez/MH-011-Aegis-AI.git
   cd MH-011-Aegis-AI
   ```

2. **Crear y activar entorno virtual**:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

3. **Inicializar la base de datos de usuarios**:
   ```powershell
   python scripts/init_db.py
   ```

4. **Compilar el frontend de React**:
   ```powershell
   cd frontend_react
   npm install
   npm run build
   cd ..
   ```

5. **Iniciar el servidor backend FastAPI**:
   ```powershell
   $env:PYTHONPATH="."
   .\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
   ```

6. **Acceder a la Consola C4**:
   - Abrir en el navegador: `http://127.0.0.1:8000/`
   - **Operator ID**: `admin`
   - **Authorization Key**: `admin123`

---

## 🧪 Pruebas Unitarias Automatizadas (Suite PyTest)

El repositorio incluye una suite completa de pruebas unitarias que validan el 100% de la funcionalidad del motor de inferencia, endpoints de la API y lógica de comportamiento:

```powershell
# Ejecutar todas las pruebas unitarias
.\.venv\Scripts\python.exe -m pytest tests/ -v
```

### Módulos Evaluados:
- `tests/test_api.py`: Validación de endpoints REST (`/api/health`, `/api/auth/token`, `/api/config/cameras`, `/api/config/thresholds`, `/api/config/roi`, `/api/evidence`, `/api/reports/export`).
- `tests/test_behavior_engine.py`: Cálculo trigonométrico de ángulos de 3 puntos, detección de puntería con brazo extendido, algoritmo de raycasting RoI y matriz de puntaje de amenazas.
- `tests/test_detector.py`: Categorización de etiquetas (`PERSON`, `VEHICLE`, `WEAPON`) y filtro estricto anti-falsos positivos.

---

## 📂 Estructura del Repositorio

```text
MH-011-Aegis-AI/
├── backend/                  # Servidor FastAPI, autenticación JWT, WebSockets y rutas API
│   ├── api/                  # Módulos de autenticación y endpoints REST
│   ├── models/               # Modelos SQLAlchemy y esquemas Pydantic
│   └── main.py               # Entrada principal del backend y pipeline de inferencia
├── sentinel_core/            # Motores de IA y visión computacional
│   ├── detector.py           # Inferencia multiobjeto TensorRT/PyTorch
│   ├── pose_estimator.py     # Estimación esquelética de 17 keypoints
│   ├── behavior_engine.py    # Reglas de comportamiento, puntería y zonas RoI
│   └── rtsp_stream.py        # Captura y normalización de flujos RTSP/USB/IP
├── frontend_react/           # Interfaz de usuario táctica React + Vite + Tailwind
│   ├── src/                  # Componentes de consola C4, modales y overlays
│   └── dist/                 # Archivos estáticos de producción compilados
├── models/weights/           # Modelos de IA (.engine TensorRT y .pt PyTorch)
├── scripts/                  # Scripts de automatización, base de datos y despliegue
│   ├── deploy.ps1            # Script de despliegue en 1 clic
│   ├── init_db.py            # Inicialización de usuarios y base de datos
│   └── seed_cameras.py       # Configuración inicial de cámaras
├── tests/                    # Suite de pruebas unitarias automatizadas (PyTest)
├── docker-compose.yml        # Configuración de despliegue Docker multinodo
├── Dockerfile                # Imagen de contenedor con soporte CUDA/PyTorch
├── MANUAL_DE_OPERACION.md    # Manual operativo para operadores de centros C4
└── README.md                 # Documentación técnica principal
```

---

## 📄 Licencia

Desarrollado para propósitos de seguridad perimetral e inteligencia táctica C4/C5.