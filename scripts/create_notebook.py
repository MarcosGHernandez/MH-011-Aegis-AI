"""
Sentinel Edge AI Security System
Jupyter Notebook Generator
"""

import os
import nbformat as nbf

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
NOTEBOOKS_DIR = os.path.join(BASE_DIR, "notebooks")
os.makedirs(NOTEBOOKS_DIR, exist_ok=True)

nb = nbf.v4.new_notebook()

cells = [
    nbf.v4.new_markdown_cell(
        "# Sentinel Edge AI Security System - Análisis Gráfico de Entrenamiento y Benchmark Hardware\n\n"
        "Este cuaderno de Jupyter proporciona una visualización interactiva y detallada de las métricas de rendimiento, "
        "curvas de pérdida y latencia por cuadro del modelo **YOLOv8m** optimizado con **TensorRT FP16**."
    ),
    nbf.v4.new_code_cell(
        "import os\n"
        "import pandas as pd\n"
        "import matplotlib.pyplot as plt\n"
        "from IPython.display import Image, display\n\n"
        "BASE_DIR = os.path.abspath('..')\n"
        "CSV_PATH = os.path.join(BASE_DIR, 'runs', 'detect', 'runs', 'detect', 'sentinel_threat_v1', 'results.csv')\n"
        "REPORTS_DIR = os.path.join(BASE_DIR, 'reports')\n\n"
        "df = pd.read_csv(CSV_PATH)\n"
        "df.columns = df.columns.str.strip()\n"
        "df.tail()"
    ),
    nbf.v4.new_markdown_cell(
        "## 1. Evolución de Métricas de Detección (Precisión, Recall, mAP50, mAP50-95)\n\n"
        "A continuación se visualizan las métricas clave alcanzadas a lo largo de las 30 épocas de ajuste fino:\n"
        "- **Precisión (P)**: 92.8%\n"
        "- **Cobertura (R)**: 79.3%\n"
        "- **mAP50**: 86.6%\n"
        "- **mAP50-95**: 63.9%"
    ),
    nbf.v4.new_code_cell(
        "display(Image(filename=os.path.join(REPORTS_DIR, 'metrics_evolution.png')))"
    ),
    nbf.v4.new_markdown_cell(
        "## 2. Convergencia de Curvas de Pérdida (Loss Curves)\n\n"
        "Visualización del comportamiento de las pérdidas de regresión (Box Loss), clasificación (Class Loss) y distribución focal (DFL Loss) en los conjuntos de entrenamiento y validación."
    ),
    nbf.v4.new_code_cell(
        "display(Image(filename=os.path.join(REPORTS_DIR, 'loss_curves.png')))"
    ),
    nbf.v4.new_markdown_cell(
        "## 3. Comparativa de Latencia e Inferencia Hardware (Zero-Latency Benchmark)\n\n"
        "Comparativa de tiempo de respuesta por cuadro entre PyTorch CUDA FP16 y TensorRT FP16 (.engine) sobre GPU NVIDIA GeForce RTX 3070 Ti:\n"
        "- **Latencia Promedio TensorRT**: 16.73 ms por cuadro (PASA restricción <=20 ms)\n"
        "- **Rendimiento Estimado**: 59.8 FPS"
    ),
    nbf.v4.new_code_cell(
        "display(Image(filename=os.path.join(REPORTS_DIR, 'latency_comparison.png')))"
    )
]

nb['cells'] = cells

notebook_path = os.path.join(NOTEBOOKS_DIR, "sentinel_training_analysis.ipynb")
with open(notebook_path, 'w', encoding='utf-8') as f:
    nbf.write(nb, f)

print(f"Jupyter Notebook created successfully at: {notebook_path}")
