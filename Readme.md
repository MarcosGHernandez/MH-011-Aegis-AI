# MH-011 Aegis AI — Industrial C4 Edge Security Command Platform

MH-011 Aegis AI es un sistema de seguridad e inteligencia artificial de grado industrial y latencia reducida (<= 20ms) diseñado para entornos Edge con aceleración de hardware GPU (NVIDIA TensorRT FP16 / PyTorch).

---

## Descripcion del Repositorio

### Short Description (GitHub About):
> MH-011 Aegis AI | Plataforma de Inteligencia Artificial Edge de Grado Industrial para Centros de Mando C4/C5. Monitoreo multicamara a bajo latencia, deteccion de armas, poses de amenaza, intrusion en zonas restringidas (RoI), clasificacion de personas y vehiculos con TensorRT.

---

## Arquitectura y Caracteristicas Tecnicas

1. **Pipeline de Inferencia Asincrono**: Procesamiento no bloqueante en subprocesos aislados con aceleración GPU.
2. **Motor Dual de Deteccion (TensorRT FP16 / PyTorch)**: Inferencia multiobjeto de alta precisión.
3. **Estimación de Pose Esquelética (17 Keypoints COCO)**: Analisis heuristico de vectores de puntería con brazos extendidos (~180 deg).
4. **Filtro Anti-Falsos Positivos & Clasificacion Tripartita**:
   - Personas (`PERSON`): Analisis esquelético y bounding box cian.
   - Vehículos (`VEHICLE`): Detección perimetral y bounding box amarillo.
   - Armas (`WEAPON`): Filtrado estricto que elimina desvíos por accesorios personales (relojes, carteras).
5. **Herramienta Interactiva RoI**: Trazado de polígonos de zonas restringidas en canvas interactivo.
6. **Sintonizador de Umbrales en Vivo**: Calibración en caliente de parámetros de detección y disparo de alarma.
7. **Sintetizador WebAudio API**: Sirena sonora industrial para consola C4.
8. **Bóveda de Evidencia & Auditoría CSV**: Almacenamiento automatico de clips MP4 ante incidentes y exportacion de datos de auditoria.

---

## Instrucciones de Despliegue Local

1. **Iniciar el Servidor Backend**:
   ```powershell
   $env:PYTHONPATH="."; python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
   ```
2. **Acceder a la Consola C4**:
   Abrir `http://127.0.0.1:8000/`
   - OPERATOR ID: `admin`
   - AUTHORIZATION KEY: `admin123`