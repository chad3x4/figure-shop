import logging
from pathlib import Path

from django import template
from django.core.files.storage import default_storage
from PIL import Image, ImageOps

logger = logging.getLogger(__name__)
register = template.Library()


@register.filter
def money(value):
    """1250000 -> 1.250.000 ₫"""
    return f"{int(value or 0):,}".replace(',', '.') + ' ₫'


@register.simple_tag
def thumb(image, size):
    """URL bản WebP thu nhỏ của ảnh. Tạo một lần rồi dùng lại; ảnh gốc giữ nguyên."""
    if not image:
        return ''
    image_name = getattr(image, 'name', image)
    source = Path(default_storage.path(image_name))
    name = f'cache/{Path(image_name).with_suffix("").as_posix()}{source.suffix.replace(".", "-")}-{size}.webp'
    target = Path(default_storage.path(name))
    try:
        if not target.exists() or target.stat().st_mtime < source.stat().st_mtime:
            target.parent.mkdir(parents=True, exist_ok=True)
            with Image.open(source) as original:
                picture = ImageOps.exif_transpose(original).convert('RGBA')
                picture.thumbnail((size, size))
                picture.save(target, 'WEBP', quality=82)
    except (OSError, ValueError):
        logger.warning('Không tạo được ảnh thu nhỏ cho %s', image_name)
        return default_storage.url(image_name)
    return default_storage.url(name)
