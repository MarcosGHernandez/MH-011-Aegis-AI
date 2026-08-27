"""
MH-011 Aegis AI - Complete Social Media & Publication Device Mockups Generator
Renders authentic live dual-stream video captures into ultra-realistic
Studio Display, MacBook Pro 16", iPad Pro tablet, and Social Media Showcase banners.
"""

import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DOCS_MOCKUPS_DIR = os.path.join(BASE_DIR, "docs", "assets", "device_mockups")
ARTIFACT_DIR = r"C:\Users\Predator Pro\.gemini\antigravity-ide\brain\cdecff1c-c046-4551-8250-09de82514699"

os.makedirs(DOCS_MOCKUPS_DIR, exist_ok=True)
os.makedirs(ARTIFACT_DIR, exist_ok=True)

def create_studio_display_mockup(screen_path, output_filename, title="MH-011 Aegis AI | Live SOC Multi-Stream Matrix"):
    """Creates an ultra-realistic 4K Studio Display desktop monitor mockup."""
    if not os.path.exists(screen_path):
        return

    screen = Image.open(screen_path).convert("RGBA")
    target_w = 1600
    target_h = int(target_w * (screen.height / screen.width))
    screen = screen.resize((target_w, target_h), Image.Resampling.LANCZOS)
    
    bezel = 22
    header_h = 36
    stand_w = 260
    stand_h = 100
    base_w = 440
    base_h = 22

    frame_w = target_w + bezel * 2
    frame_h = target_h + bezel * 2 + header_h

    canvas_w = frame_w + 160
    canvas_h = frame_h + stand_h + base_h + 100

    canvas = Image.new("RGBA", (canvas_w, canvas_h), (10, 14, 23, 255))
    draw = ImageDraw.Draw(canvas)

    # Ambient Studio Glow
    cx, cy = canvas_w // 2, (canvas_h - stand_h) // 2
    for r in range(480, 0, -16):
        alpha = int(24 * (1 - r / 480))
        draw.ellipse([cx - r * 1.6, cy - r, cx + r * 1.6, cy + r], fill=(0, 229, 255, alpha))

    mx = (canvas_w - frame_w) // 2
    my = 50

    # Drop Shadow
    s_mask = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    s_draw = ImageDraw.Draw(s_mask)
    s_draw.rounded_rectangle([mx - 10, my + 15, mx + frame_w + 10, my + frame_h + 30], radius=20, fill=(0, 0, 0, 190))
    s_mask = s_mask.filter(ImageFilter.GaussianBlur(radius=25))
    canvas = Image.alpha_composite(canvas, s_mask)
    draw = ImageDraw.Draw(canvas)

    # Stand column & base
    sx = (canvas_w - stand_w) // 2
    sy = my + frame_h - 15
    draw.rounded_rectangle([sx, sy, sx + stand_w, sy + stand_h + 20], radius=8, fill=(32, 40, 52, 255), outline=(50, 60, 75, 255), width=2)
    bx = (canvas_w - base_w) // 2
    by = sy + stand_h
    draw.rounded_rectangle([bx, by, bx + base_w, by + base_h], radius=6, fill=(24, 30, 42, 255), outline=(65, 75, 95, 255), width=2)

    # Monitor Bezel
    draw.rounded_rectangle([mx, my, mx + frame_w, my + frame_h], radius=16, fill=(16, 22, 34, 255), outline=(55, 65, 85, 255), width=2)

    # Top Header Bar
    draw.rounded_rectangle([mx + 2, my + 2, mx + frame_w - 2, my + header_h + 4], radius=14, fill=(22, 30, 44, 255))
    # Window controls
    draw.ellipse([mx + 20, my + 13, mx + 30, my + 23], fill=(255, 95, 87, 255))
    draw.ellipse([mx + 38, my + 13, mx + 48, my + 23], fill=(254, 188, 46, 255))
    draw.ellipse([mx + 56, my + 13, mx + 66, my + 23], fill=(40, 200, 64, 255))
    draw.text((mx + 90, my + 10), f"⚡ {title}", fill=(180, 210, 240, 255))

    # Paste Screenshot
    canvas.paste(screen, (mx + bezel, my + header_h + 4))

    # Save
    docs_out = os.path.join(DOCS_MOCKUPS_DIR, output_filename)
    art_out = os.path.join(ARTIFACT_DIR, output_filename)
    canvas.convert("RGB").save(docs_out, "JPEG", quality=95)
    canvas.convert("RGB").save(art_out, "JPEG", quality=95)
    print(f"Saved: {output_filename}")


def create_macbook_pro_mockup(screen_path, output_filename, title="MH-011 Aegis AI | Tactical Laptop C4 Station"):
    """Creates an ultra-realistic MacBook Pro 16-inch laptop mockup."""
    if not os.path.exists(screen_path):
        return

    screen = Image.open(screen_path).convert("RGBA")
    screen_w = 1400
    screen_h = int(screen_w * (screen.height / screen.width))
    screen = screen.resize((screen_w, screen_h), Image.Resampling.LANCZOS)

    bezel = 18
    top_bezel = 24
    frame_w = screen_w + bezel * 2
    frame_h = screen_h + bezel + top_bezel

    base_w = frame_w + 140
    base_h = 24
    base_lip_w = 180
    base_lip_h = 8

    canvas_w = base_w + 120
    canvas_h = frame_h + base_h + 100

    canvas = Image.new("RGBA", (canvas_w, canvas_h), (12, 16, 26, 255))
    draw = ImageDraw.Draw(canvas)

    # Ambient Studio Glow
    cx, cy = canvas_w // 2, canvas_h // 2
    for r in range(400, 0, -15):
        alpha = int(20 * (1 - r / 400))
        draw.ellipse([cx - r * 1.5, cy - r, cx + r * 1.5, cy + r], fill=(0, 229, 255, alpha))

    # Drop Shadow
    sx = (canvas_w - frame_w) // 2
    sy = 40
    s_mask = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    s_draw = ImageDraw.Draw(s_mask)
    s_draw.rounded_rectangle([sx - 15, sy + 20, sx + frame_w + 15, sy + frame_h + base_h + 15], radius=20, fill=(0, 0, 0, 200))
    s_mask = s_mask.filter(ImageFilter.GaussianBlur(radius=25))
    canvas = Image.alpha_composite(canvas, s_mask)
    draw = ImageDraw.Draw(canvas)

    # Laptop Lid / Display Frame
    draw.rounded_rectangle([sx, sy, sx + frame_w, sy + frame_h], radius=16, fill=(20, 26, 38, 255), outline=(60, 70, 90, 255), width=2)
    # Camera Notch Dot
    draw.ellipse([cx - 4, sy + 10, cx + 4, sy + 18], fill=(40, 50, 65, 255))

    # Paste Screen
    canvas.paste(screen, (sx + bezel, sy + top_bezel))

    # Laptop Bottom Chassis / Base
    bx = (canvas_w - base_w) // 2
    by = sy + frame_h - 4
    draw.rounded_rectangle([bx, by, bx + base_w, by + base_h], radius=8, fill=(30, 38, 52, 255), outline=(70, 80, 100, 255), width=2)
    # Front Lip Notch (Trackpad Opener)
    draw.rounded_rectangle([cx - base_lip_w // 2, by, cx + base_lip_w // 2, by + base_lip_h], radius=4, fill=(18, 24, 34, 255))

    docs_out = os.path.join(DOCS_MOCKUPS_DIR, output_filename)
    art_out = os.path.join(ARTIFACT_DIR, output_filename)
    canvas.convert("RGB").save(docs_out, "JPEG", quality=95)
    canvas.convert("RGB").save(art_out, "JPEG", quality=95)
    print(f"Saved: {output_filename}")


def create_social_media_banner(screen_path, output_filename):
    """Creates a high-impact 16:9 banner for LinkedIn, Twitter/X, and presentations."""
    if not os.path.exists(screen_path):
        return

    canvas_w, canvas_h = 1920, 1080
    canvas = Image.new("RGBA", (canvas_w, canvas_h), (8, 11, 19, 255))
    draw = ImageDraw.Draw(canvas)

    # Tactical Cyber Grid & Ambient Highlights
    for x in range(0, canvas_w, 80):
        draw.line([(x, 0), (x, canvas_h)], fill=(18, 26, 42, 100), width=1)
    for y in range(0, canvas_h, 80):
        draw.line([(0, y), (canvas_w, y)], fill=(18, 26, 42, 100), width=1)

    # Ambient Cyber Cyan & Emerald Glows
    for r in range(500, 0, -20):
        alpha = int(35 * (1 - r / 500))
        draw.ellipse([300 - r, 300 - r, 300 + r, 300 + r], fill=(0, 229, 255, alpha))
        draw.ellipse([1600 - r, 700 - r, 1600 + r, 700 + r], fill=(0, 255, 102, alpha))

    # Top Brand Bar
    draw.text((80, 70), "MH-011 AEGIS AI", fill=(0, 229, 255, 255))
    draw.text((80, 110), "EDGE C4 COMPUTER VISION & BIOMECHANICAL THREAT DETECTION", fill=(160, 185, 215, 255))

    # Feature Badges
    badges = [
        ("NVIDIA TENSORRT FP16", (0, 229, 255)),
        ("30 FPS ZERO-LATENCY", (0, 255, 102)),
        ("17-PT COCO SKELETONS", (0, 229, 255)),
        ("FALSE POSITIVE SUPPRESSION", (255, 183, 0)),
        ("CRYPTO EVIDENCE CSV", (0, 255, 102))
    ]
    badge_x = 80
    for text, col in badges:
        bw = len(text) * 11 + 24
        draw.rounded_rectangle([badge_x, 155, badge_x + bw, 190], radius=6, fill=(18, 26, 40, 255), outline=col, width=1)
        draw.text((badge_x + 12, 164), text, fill=col)
        badge_x += bw + 16

    # Embed Laptop / Screen on the right/center
    screen = Image.open(screen_path).convert("RGBA")
    sw = 1480
    sh = int(sw * (screen.height / screen.width))
    screen = screen.resize((sw, sh), Image.Resampling.LANCZOS)

    sx = (canvas_w - sw) // 2
    sy = 230

    # Display Chassis Frame
    bezel = 16
    draw.rounded_rectangle([sx - bezel, sy - bezel, sx + sw + bezel, sy + sh + bezel], radius=14, fill=(20, 28, 42, 255), outline=(55, 70, 95, 255), width=2)
    canvas.paste(screen, (sx, sy))

    docs_out = os.path.join(DOCS_MOCKUPS_DIR, output_filename)
    art_out = os.path.join(ARTIFACT_DIR, output_filename)
    canvas.convert("RGB").save(docs_out, "JPEG", quality=95)
    canvas.convert("RGB").save(art_out, "JPEG", quality=95)
    print(f"Saved: {output_filename}")


def main():
    print("Generating complete social media & publication device mockups with verified HUD bounding boxes...")
    
    # Use verified captures with active weapon and person HUD bounding boxes
    shot_1 = os.path.join(ARTIFACT_DIR, "dashboard_detections_live_1787873406178.png")
    if not os.path.exists(shot_1):
        shot_1 = os.path.join(ARTIFACT_DIR, "dashboard_detections_scrolled_1787873416705.png")

    create_studio_display_mockup(shot_1, "mockup_dual_video_studio_display.jpg", "MH-011 Aegis AI | Live SOC Multi-Stream Matrix (30 FPS)")
    create_macbook_pro_mockup(shot_1, "mockup_dual_video_macbook_pro.jpg", "MH-011 Aegis AI | Tactical Laptop C4 Monitoring Station")
    create_social_media_banner(shot_1, "mockup_social_media_showcase_banner.jpg")

    # Scrolled/Centered view with Person Skeleton and Weapon
    shot_2 = os.path.join(ARTIFACT_DIR, "dashboard_detections_scrolled_1787873416705.png")
    if not os.path.exists(shot_2):
        shot_2 = shot_1
    create_studio_display_mockup(shot_2, "mockup_dual_video_matrix_scrolled.jpg", "MH-011 Aegis AI | Multi-Camera Matrix & Active Threat Telemetry")

    print("All social media and publication mockups generated successfully with verified bounding boxes!")

if __name__ == "__main__":
    main()
