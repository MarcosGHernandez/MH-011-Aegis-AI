import os
import sys
import subprocess

def main():
    print("==================================================")
    print("   SENTINEL EDGE AI - LIVE DEPLOYMENT             ")
    print("==================================================")
    print("Seleccione la fuente de video para las pruebas:")
    print("  1. Webcam Local (Predeterminado)")
    print("  2. Cámara IP o Celular (App IP Webcam, EpocCam, etc.)")
    
    choice = input("\nOpcion (1 o 2) [1]: ").strip()
    
    if choice == "2":
        url = input("Ingrese la URL del stream (ej. http://192.168.1.10:8080/video): ").strip()
        if url:
            os.environ["SENTINEL_VIDEO_SOURCE"] = url
        else:
            print("URL no proporcionada. Usando Webcam local (0)...")
            os.environ["SENTINEL_VIDEO_SOURCE"] = "0"
    else:
        os.environ["SENTINEL_VIDEO_SOURCE"] = "0"
        
    print("\n[SYSTEM] Iniciando motor de inferencia Sentinel Core...")
    print("[SYSTEM] Por favor, abre el archivo frontend/index.html en tu navegador.")
    
    # Run FastAPI backend via uvicorn
    cmd = [sys.executable, "-m", "uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
    try:
        subprocess.run(cmd)
    except KeyboardInterrupt:
        print("\n[SYSTEM] Apagando Sentinel Core...")

if __name__ == "__main__":
    main()
