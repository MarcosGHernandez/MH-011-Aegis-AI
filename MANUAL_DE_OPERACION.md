# Manual de Operacion: MH-011 Aegis AI

## 1. Introduccion y Descripcion General

**MH-011 Aegis AI** es una plataforma de inteligencia artificial y analitica de video en tiempo real de latencia reducida (<= 20ms) optimizada para entornos Edge y centros de mando C4/C5.

El sistema ejecuta inferencia multiobjeto acelerada por GPU (TensorRT FP16 / PyTorch), estimacion de poses esqueléticas de 17 keypoints COCO y evaluacion heuristica de amenazas.

---

## 2. Inicio del Sistema

### Opcion A: Despliegue con Script en 1-Clic (Recomendado en Windows)
Ejecutar desde PowerShell:
```powershell
.\scripts\deploy.ps1
```

### Opcion B: Inicio Manual
```powershell
$env:PYTHONPATH="."
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

### Acceso a la Consola C4:
- URL Web: `http://127.0.0.1:8000/`
- Operator ID: `admin`
- Authorization Key: `admin123`

---

## 3. Guias de Operacion

### A. Conectar una Camara Celular (DroidCam / IP Camera)
1. Abrir la app DroidCam en el celular conectado a la red Wi-Fi.
2. Anotar la IP y puerto (ejemplo: `192.168.0.106:4747`).
3. En la consola C4, hacer clic en `+ ADD CAM`.
4. Ingresar la URL de transmisión: `http://192.168.0.106:4747/video`.
5. Hacer clic en `REGISTER CAMERA`.

### B. Trazado de Zonas Restringidas (RoI ZONES)
1. En la barra superior, hacer clic en `RoI ZONES`.
2. Seleccionar el nodo de camara objetivo.
3. Hacer clics en la pantalla para colocar los vértices del polígono de zona restringida (color rojo).
4. Hacer clic en `SAVE RESTRICTED ZONE`.
5. Toda persona u objeto que ingrese al poligono disparara una alerta de intrusión.

### C. Calibracion de Sensibilidad (TUNER)
1. Hacer clic en `TUNER` en el menu superior.
2. **YOLO Threat Detection Confidence**: Mueve el deslizador (25% - 45%) para ajustar el filtro de confianza.
3. **Behavior Siren Alert Threshold**: Mueve el umbral (20% - 95%) para controlar cuando suena la sirena y se graba la evidencia MP4.
4. Hacer clic en `APPLY LIVE THRESHOLDS`.

### D. Descarga de Evidencias e Informes CSV (VAULT)
1. Hacer clic en `VAULT` en la barra superior.
2. Inspeccionar los clips de video MP4 de 5 segundos grabados durante incidentes.
3. Hacer clic en `AUDIT CSV` para descargar el reporte estructurado de incidentes en formato Excel/CSV.

---

## 4. Resolucion de Problemas (Troubleshooting)

- **La camara se muestra OFFLINE**: Verificar que la URL RTSP/HTTP sea accesible desde la red local y que el celular/camara este encendido.
- **Sin audio en las alertas**: Verificar que el boton de silencio en la barra superior no este activo y hacer clic en la pantalla para habilitar el contexto WebAudio del navegador.
