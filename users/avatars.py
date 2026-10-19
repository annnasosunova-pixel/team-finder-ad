import random
from io import BytesIO

from django.conf import settings
from django.core.files.base import ContentFile
from PIL import Image, ImageDraw, ImageFont

SIZE = 400
FONT_SIZE = 220
FONT_PATH = (
    settings.BASE_DIR / "static" / "fonts" / "Neue_Haas_Grotesk_Display_Pro_75_Bold.otf"
)
# Спокойные фоны, на которых белая буква хорошо читается.
COLOR_INDIGO = (99, 102, 241)
COLOR_BLUE = (59, 130, 246)
COLOR_GREEN = (16, 185, 129)
COLOR_AMBER = (245, 158, 11)
COLOR_RED = (239, 68, 68)
COLOR_PURPLE = (168, 85, 247)
COLOR_PINK = (236, 72, 153)
COLOR_TEAL = (20, 184, 166)
BACKGROUNDS = [
    COLOR_INDIGO,
    COLOR_BLUE,
    COLOR_GREEN,
    COLOR_AMBER,
    COLOR_RED,
    COLOR_PURPLE,
    COLOR_PINK,
    COLOR_TEAL,
]


def make_avatar(name):
    """Возвращает PNG (ContentFile) с первой буквой имени на однотонном фоне."""
    letter = (name.strip()[:1] or "?").upper()
    image = Image.new("RGB", (SIZE, SIZE), random.choice(BACKGROUNDS))
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype(str(FONT_PATH), FONT_SIZE)
    draw.text((SIZE / 2, SIZE / 2), letter, font=font, fill="white", anchor="mm")
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return ContentFile(buffer.getvalue())
