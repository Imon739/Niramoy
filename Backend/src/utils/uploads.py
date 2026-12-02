"""Secure image upload validation helpers."""
from pathlib import Path
from django.core.exceptions import ValidationError

ALLOWED_IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp'}
MAX_IMAGE_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB


def validate_image_upload(uploaded_file):
    """Validate uploaded image extension and file size."""
    if not uploaded_file:
        return
    ext = Path(uploaded_file.name).suffix.lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValidationError('Unsupported image format. Use JPG, PNG, or WEBP.')
    if uploaded_file.size > MAX_IMAGE_SIZE_BYTES:
        raise ValidationError('Image file size must be 5 MB or less.')
