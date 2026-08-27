"""
MH-011 Aegis AI - Realistic Device Mockup Generator
Wraps authentic live screenshots and real dataset inferences into
sleek, professional studio monitor & laptop device frames.
"""

import os
from PIL import Image, ImageDraw, ImageFilter

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DOCS_MOCKUPS_DIR = os.path.join(BASE_DIR, "docs", "assets", "device_mockups")
ARTIFACT_DIR = r"C:\Users\Predator Pro\.gemini\antigravity-ide\brain\cdecff1c-c046-4551-8250-09de82514699"

os.makedirs(DOCS_MOCKUPS_DIR, exist_ok=True)
os.makedirs(ARTIFACT_DIR, exist_ok=True)

def create_studio_display_mockup(screen_path, output_filename, device_title="MH-011 Aegis AI C4 Console"):
    """Wraps a real screenshot into a realistic Ultra-Thin Pro Studio Display mockup."""
    if not os.path.exists(screen_path):
        print(f"Warning: {screen_path} not found.")
        return

    screen = Image.open(screen_path).convert("RGBA")
    
    # Standardize screen dimensions (1600x900 aspect ratio)
    target_w = 1600
    target_h = int(target_w * (screen.height / screen.width))
    screen = screen.resize((target_w, target_h), Image.Resampling.LANCZOS)
    
    bezel_thickness = 24
    header_bar_h = 36
    stand_w = 280
    stand_h = 110
    base_w = 460
    base_h = 24

    frame_w = target_w + bezel_thickness * 2
    frame_h = target_h + bezel_thickness * 2 + header_bar_h

    canvas_w = frame_w + 160
    canvas_h = frame_h + stand_h + base_h + 120

    # Create background with elegant dark studio gradient
    canvas = Image.new("RGBA", (canvas_w, canvas_h), (11, 15, 25, 255))
    draw = ImageDraw.Draw(canvas)

    # 1. Subtle Radial Studio Glow behind monitor
    center_x = canvas_w // 2
    center_y = (canvas_h - stand_h) // 2
    for r in range(450, 0, -15):
        alpha = int(22 * (1 - r / 450))
        glow_color = (0, 229, 255, alpha)
        draw.ellipse([center_x - r * 1.6, center_y - r, center_x + r * 1.6, center_y + r], fill=glow_color)

    monitor_x = (canvas_w - frame_w) // 2
    monitor_y = 60

    # 2. Drop Shadow for Monitor Body
    shadow_mask = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    s_draw = ImageDraw.Draw(shadow_mask)
    s_draw.rounded_rectangle(
        [monitor_x - 10, monitor_y + 15, monitor_x + frame_w + 10, monitor_y + frame_h + 30],
        radius=20, fill=(0, 0, 0, 180)
    )
    shadow_mask = shadow_mask.filter(ImageFilter.GaussianBlur(radius=25))
    canvas = Image.alpha_composite(canvas, shadow_mask)
    draw = ImageDraw.Draw(canvas)

    # 3. Monitor Aluminum Stand & Base (Behind & Bottom)
    stand_x = (canvas_w - stand_w) // 2
    stand_y = monitor_y + frame_h - 20
    # Stand column
    draw.rounded_rectangle([stand_x, stand_y, stand_x + stand_w, stand_y + stand_h + 20], radius=8, fill=(35, 42, 54, 255), outline=(55, 65, 81, 255), width=2)
    # Stand base
    base_x = (canvas_w - base_w) // 2
    base_y = stand_y + stand_h
    draw.rounded_rectangle([base_x, base_y, base_x + base_w, base_y + base_h], radius=6, fill=(28, 34, 46, 255), outline=(75, 85, 99, 255), width=2)

    # 4. Monitor Bezel Frame
    draw.rounded_rectangle([monitor_x, monitor_y, monitor_x + frame_w, monitor_y + frame_h], radius=16, fill=(18, 24, 38, 255), outline=(60, 70, 90, 255), width=2)

    # 5. Top Window/C4 Header Bar
    draw.rounded_rectangle([monitor_x + 2, monitor_y + 2, monitor_x + frame_w - 2, monitor_y + header_bar_h + 4], radius=14, fill=(24, 32, 48, 255))
    # Window Action Dots (Mac/Linux Pro Style)
    dot_y = monitor_y + 18
    draw.ellipse([monitor_x + 20, dot_y - 5, monitor_x + 30, dot_y + 5], fill=(255, 95, 87, 255))
    draw.ellipse([monitor_x + 38, dot_y - 5, monitor_x + 48, dot_y + 5], fill=(254, 188, 46, 255))
    draw.ellipse([monitor_x + 56, dot_y - 5, monitor_x + 66, dot_y + 5], fill=(40, 200, 64, 255))

    # Header Title Text
    draw.text((monitor_x + 90, monitor_y + 11), f"⚡ {device_title}", fill=(180, 210, 240, 255))

    # 6. Paste Real Screenshot Screen
    screen_x = monitor_x + bezel_thickness
    screen_y = monitor_y + header_bar_h + 4
    canvas.paste(screen, (screen_x, screen_y))

    # Inner Screen Border
    draw.rectangle([screen_x, screen_y, screen_x + target_w, screen_y + target_h], outline=(40, 50, 70, 255), width=1)

    # Save outputs
    docs_out = os.path.join(DOCS_MOCKUPS_DIR, output_filename)
    artifact_out = os.path.join(ARTIFACT_DIR, output_filename)

    canvas.convert("RGB").save(docs_out, "JPEG", quality=95)
    canvas.convert("RGB").save(artifact_out, "JPEG", quality=95)
    print(f"Generated realistic device mockup: {output_filename}")

def main():
    print("Generating realistic device mockups from authentic screenshots...")
    
    # 1. Main Live C4 Dashboard
    main_shot = os.path.join(ARTIFACT_DIR, "dashboard_main_view_1787857593806.png")
    create_studio_display_mockup(main_shot, "mockup_real_dashboard_c4.jpg", "MH-011 Aegis AI | Live SOC Multi-Stream Matrix")

    # 2. Evidence Vault Modal
    vault_shot = os.path.join(ARTIFACT_DIR, "evidence_vault_open_1787857770388.png")
    create_studio_display_mockup(vault_shot, "mockup_real_evidence_vault.jpg", "MH-011 Aegis AI | Forensics Evidence Vault & Audit Export")

    # 3. RoI Zones Editor Modal
    roi_shot = os.path.join(ARTIFACT_DIR, "roi_zones_modal_open_1787857978200.png")
    create_studio_display_mockup(roi_shot, "mockup_real_roi_editor.jpg", "MH-011 Aegis AI | Polygon RoI Spatial Perimeter Config")

    # 4. Sensitivity Tuner Modal
    tuner_shot = os.path.join(ARTIFACT_DIR, "tuner_modal_open_1787857682838.png")
    create_studio_display_mockup(tuner_shot, "mockup_real_sensitivity_tuner.jpg", "MH-011 Aegis AI | Dynamic TensorRT Sensitivity Calibration")

    # 5. Real Dataset Inference Evidence
    real_inf = os.path.join(ARTIFACT_DIR, "real_inference_evidence_01.jpg")
    create_studio_display_mockup(real_inf, "mockup_real_ai_inference.jpg", "MH-011 Aegis AI | Real Dataset Inference & Forensics HUD")

    print("All realistic device mockups created successfully!")

if __name__ == "__main__":
    main()
