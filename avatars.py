import uuid
from io import BytesIO
from pathlib import Path

from fastapi import HTTPException, status
from PIL import Image, ImageOps, UnidentifiedImageError

AVATAR_DIR = Path("media/profile_pics")
AVATAR_SIZE = (300, 300)
MAX_UPLOAD_BYTES = 2 * 1024 * 1024
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}


def bad_image(message: str):
    return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=message)


def save_avatar(data: bytes) -> str:
    if len(data) > MAX_UPLOAD_BYTES:
        raise bad_image("The picture must be 2 MB or smaller")

    try:
        image = Image.open(BytesIO(data))
        image_format = image.format
        image.load()
    except (UnidentifiedImageError, OSError):
        raise bad_image("That file isn't a picture we can read")

    if image_format not in ALLOWED_FORMATS:
        raise bad_image("Only JPG, PNG and WebP pictures are allowed")

    image = ImageOps.exif_transpose(image)
    if image.mode not in ("RGB", "RGBA"):
        image = image.convert("RGBA")
    image = ImageOps.fit(image, AVATAR_SIZE)

    filename = f"{uuid.uuid4().hex}.webp"
    AVATAR_DIR.mkdir(parents=True, exist_ok=True)
    image.save(AVATAR_DIR / filename, "WEBP")
    return filename


def delete_avatar(filename: str | None):
    if filename:
        (AVATAR_DIR / filename).unlink(missing_ok=True)
