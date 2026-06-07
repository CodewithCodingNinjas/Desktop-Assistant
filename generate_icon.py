"""
Generate application icons for Atlas
"""
from PIL import Image, ImageDraw, ImageFont
import os
from pathlib import Path


def create_icon(output_path: str, size: int = 256):
    """Create the Atlas app icon"""
    # Create base image
    image = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    
    # Colors
    bg_color = '#1A1B26'  # Dark background
    primary = '#8B5CF6'   # Purple
    secondary = '#A78BFA'  # Light purple
    accent = '#22D3EE'     # Cyan
    white = '#FFFFFF'
    
    # Draw background circle
    padding = int(size * 0.05)
    draw.ellipse(
        [padding, padding, size - padding, size - padding],
        fill=bg_color
    )
    
    # Draw outer ring
    ring_width = int(size * 0.05)
    draw.arc(
        [padding, padding, size - padding, size - padding],
        start=0, end=360,
        fill=primary, width=ring_width
    )
    
    # Draw robot head
    head_margin = int(size * 0.2)
    head_height = int(size * 0.4)
    head_top = int(size * 0.25)
    
    # Head shape (rounded rectangle)
    head_rect = [
        head_margin, head_top,
        size - head_margin, head_top + head_height
    ]
    draw.rounded_rectangle(head_rect, radius=int(size * 0.08), fill=primary)
    
    # Antenna
    antenna_height = int(size * 0.1)
    antenna_x = size // 2
    draw.line(
        [antenna_x, head_top - antenna_height, antenna_x, head_top],
        fill=secondary, width=int(size * 0.02)
    )
    draw.ellipse(
        [antenna_x - int(size * 0.03), head_top - antenna_height - int(size * 0.03),
         antenna_x + int(size * 0.03), head_top - antenna_height + int(size * 0.03)],
        fill=accent
    )
    
    # Eyes
    eye_y = head_top + int(head_height * 0.4)
    eye_size = int(size * 0.08)
    eye_spacing = int(size * 0.15)
    
    # Left eye
    draw.ellipse(
        [size // 2 - eye_spacing - eye_size, eye_y - eye_size,
         size // 2 - eye_spacing + eye_size, eye_y + eye_size],
        fill=white
    )
    # Left pupil
    draw.ellipse(
        [size // 2 - eye_spacing - eye_size // 2, eye_y - eye_size // 2,
         size // 2 - eye_spacing + eye_size // 2, eye_y + eye_size // 2],
        fill=accent
    )
    
    # Right eye
    draw.ellipse(
        [size // 2 + eye_spacing - eye_size, eye_y - eye_size,
         size // 2 + eye_spacing + eye_size, eye_y + eye_size],
        fill=white
    )
    # Right pupil
    draw.ellipse(
        [size // 2 + eye_spacing - eye_size // 2, eye_y - eye_size // 2,
         size // 2 + eye_spacing + eye_size // 2, eye_y + eye_size // 2],
        fill=accent
    )
    
    # Mouth/Speaker grille
    mouth_y = head_top + int(head_height * 0.7)
    mouth_width = int(size * 0.2)
    line_spacing = int(size * 0.025)
    
    for i in range(3):
        y = mouth_y + i * line_spacing
        draw.line(
            [size // 2 - mouth_width // 2, y, size // 2 + mouth_width // 2, y],
            fill=secondary, width=int(size * 0.015)
        )
    
    # Sound wave indicators
    wave_y = head_top + int(head_height * 0.5)
    
    # Right waves
    for i, wave_size in enumerate([0.12, 0.17, 0.22]):
        wave_x = size - head_margin + int(size * 0.02) + i * int(size * 0.04)
        wave_h = int(size * wave_size)
        alpha = int(255 * (1 - i * 0.3))
        draw.arc(
            [wave_x - int(size * 0.02), wave_y - wave_h // 2,
             wave_x + int(size * 0.02), wave_y + wave_h // 2],
            start=270, end=90,
            fill=(*tuple(int(accent[i:i+2], 16) for i in (1, 3, 5)), alpha) if len(accent) == 7 else accent,
            width=int(size * 0.015)
        )
    
    # Save as ICO with multiple sizes
    sizes = [16, 24, 32, 48, 64, 128, 256]
    images = []
    for s in sizes:
        resized = image.resize((s, s), Image.Resampling.LANCZOS)
        images.append(resized)
    
    images[0].save(
        output_path,
        format='ICO',
        sizes=[(s, s) for s in sizes],
        append_images=images[1:]
    )
    
    # Also save PNG version
    png_path = output_path.replace('.ico', '.png')
    image.save(png_path, format='PNG')
    
    print(f"Created: {output_path}")
    print(f"Created: {png_path}")


def main():
    """Generate all icons"""
    # Get assets directory
    script_dir = Path(__file__).parent
    icons_dir = script_dir / 'assets' / 'icons'
    icons_dir.mkdir(parents=True, exist_ok=True)
    
    # Create main icon
    create_icon(str(icons_dir / 'atlas.ico'), size=256)
    
    print("\nIcons generated successfully!")


if __name__ == "__main__":
    main()
