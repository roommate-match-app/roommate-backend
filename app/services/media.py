"""Работа с файлами загруженных изображений."""

from pathlib import Path

from app.core.config import settings


def media_file_path(url: str | None) -> Path | None:
    """Вернуть безопасный путь к файлу по URL вида ``/media/<имя>``."""
    if not url or not url.startswith("/media/"):
        return None
    filename = Path(url).name
    if not filename:
        return None
    base = Path(settings.UPLOAD_DIR).resolve()
    candidate = (base / filename).resolve()
    if candidate.parent != base:
        return None
    return candidate


def delete_media_url(url: str | None) -> None:
    """Удалить файл из хранилища, если он существует."""
    path = media_file_path(url)
    if path is not None and path.is_file():
        path.unlink(missing_ok=True)
