"""Build the 1200×630 social card from the site's photo. Requires Pillow."""
from pathlib import Path
import os
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
FONT_DIR = Path(os.environ.get('RESUME_FONT_DIR', '/usr/share/fonts/truetype/dejavu'))


def font(size, bold=False):
    return ImageFont.truetype(str(FONT_DIR / ('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf')), size)


def build():
    image = Image.new('RGB', (1200, 630), '#f5f3fc')
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((36, 36, 1164, 594), radius=32, fill='white')
    draw.rounded_rectangle((72, 82, 82, 548), radius=5, fill='#7260c2')
    draw.text((118, 122), 'ЛИЧНЫЙ САЙТ', font=font(22, True), fill='#7260c2')
    draw.text((114, 200), 'Бугаенко', font=font(64, True), fill='#333333')
    draw.text((118, 288), 'Роман Сергеевич', font=font(43, True), fill='#333333')
    draw.text((118, 404), 'Медиа · Урбанистика · IT', font=font(28), fill='#5a4a9e')
    draw.text((118, 493), 'bugromka.github.io/personal-site', font=font(20), fill='#6b6580')
    avatar = ImageOps.fit(Image.open(ROOT / 'assets/images/avatar.jpg').convert('RGB'), (248, 248))
    mask = Image.new('L', avatar.size)
    ImageDraw.Draw(mask).ellipse((0, 0, 247, 247), fill=255)
    image.paste(avatar, (856, 191), mask)
    image.save(ROOT / 'assets/images/og-image.jpg', quality=92, optimize=True)


if __name__ == '__main__':
    build()
