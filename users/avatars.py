import random
from io import BytesIO

from django.conf import settings
from django.core.files.base import ContentFile
from PIL import Image, ImageDraw, ImageFont

SIZE = 400
FONT_PATH = (
    settings.BASE_DIR / "static" / "fonts" / "Neue_Haas_Grotesk_Display_Pro_75_Bold.otf"
)
# Спокойные фоны, на которых белая буква хорошо читается.
BACKGROUNDS = [
    (99, 102, 241),
    (59, 130, 246),
    (16, 185, 129),
    (245, 158, 11),
    (239, 68, 68),
    (168, 85, 247),
    (236, 72, 153),
    (20, 184, 166),
]


def make_avatar(name):
    """Возвращает PNG (ContentFile) с первой буквой имени на однотонном фоне."""
    letter = (name.strip()[:1] or "?").upper()
    image = Image.new("RGB", (SIZE, SIZE), random.choice(BACKGROUNDS))
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype(str(FONT_PATH), 220)
    draw.text((SIZE / 2, SIZE / 2), letter, font=font, fill="white", anchor="mm")
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return ContentFile(buffer.getvalue())
