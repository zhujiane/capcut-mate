import os
from typing import Optional
from urllib.parse import unquote, urlparse

import config
from src.utils.logger import logger


def resolve_local_material_path(value: str) -> Optional[str]:
    """
    将 AetherVision 的本地素材引用解析成本机文件路径。

    支持：
    - /root/code/AetherVision/Data 下的绝对路径
    - file:// URL
    - /project-data/... 或 http(s)://.../project-data/... URL
    """
    if not value:
        return None

    raw_value = str(value).strip()
    if not raw_value:
        return None

    file_path = _resolve_file_url(raw_value)
    if file_path:
        return file_path

    if os.path.isabs(raw_value):
        return _resolve_absolute_path(raw_value)

    parsed = urlparse(raw_value)
    if parsed.scheme in ("http", "https"):
        return _resolve_project_data_path(unquote(parsed.path))

    return _resolve_project_data_path(raw_value)


def _resolve_file_url(value: str) -> Optional[str]:
    parsed = urlparse(value)
    if parsed.scheme != "file":
        return None
    return _resolve_absolute_path(unquote(parsed.path))


def _resolve_absolute_path(value: str) -> Optional[str]:
    full_path = os.path.abspath(value)
    if _is_under_data_root(full_path) or os.path.isfile(full_path):
        return full_path
    return None


def _resolve_project_data_path(path_value: str) -> Optional[str]:
    public_path = "/" + config.AETHERVISION_PUBLIC_PATH.strip("/")
    normalized = "/" + path_value.replace("\\", "/").lstrip("/")
    if normalized != public_path and not normalized.startswith(public_path + "/"):
        return None

    relative_path = normalized[len(public_path):].lstrip("/")
    if not relative_path:
        return None

    data_root = os.path.abspath(config.AETHERVISION_DATA_ROOT)
    local_path = os.path.abspath(os.path.join(data_root, relative_path))
    try:
        if os.path.commonpath([data_root, local_path]) != data_root:
            logger.warning("Rejected AetherVision material path escaping data root: %s", path_value)
            return None
    except ValueError:
        return None

    return local_path


def _is_under_data_root(path_value: str) -> bool:
    data_root = os.path.abspath(config.AETHERVISION_DATA_ROOT)
    try:
        return os.path.commonpath([data_root, path_value]) == data_root
    except ValueError:
        return False
