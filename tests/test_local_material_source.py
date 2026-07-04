import os
import importlib

import config
from src.utils.draft_cache import DRAFT_CACHE
from src.utils.local_material_source import resolve_local_material_path

add_videos_module = importlib.import_module("src.service.add_videos")


def test_resolve_aethervision_public_url_to_data_root(monkeypatch, tmp_path):
    data_root = tmp_path / "Data"
    video_path = data_root / "project-1" / "video" / "shot-1.mp4"
    video_path.parent.mkdir(parents=True)
    video_path.write_bytes(b"fake")

    monkeypatch.setattr(config, "AETHERVISION_DATA_ROOT", str(data_root))
    monkeypatch.setattr(config, "AETHERVISION_PUBLIC_PATH", "/project-data")

    assert resolve_local_material_path(
        "http://host.docker.internal:5254/project-data/project-1/video/shot-1.mp4"
    ) == str(video_path)


def test_resolve_rejects_project_data_escape(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "AETHERVISION_DATA_ROOT", str(tmp_path / "Data"))
    monkeypatch.setattr(config, "AETHERVISION_PUBLIC_PATH", "/project-data")

    assert resolve_local_material_path("http://x.test/project-data/../secret.mp4") is None


def test_prepare_videos_reuses_aethervision_local_file(monkeypatch, tmp_path):
    data_root = tmp_path / "Data"
    video_path = data_root / "p1" / "video" / "clip.mp4"
    video_path.parent.mkdir(parents=True)
    video_path.write_bytes(b"fake")

    draft_id = "draft-local-video"
    DRAFT_CACHE[draft_id] = object()
    monkeypatch.setattr(config, "DRAFT_DIR", str(tmp_path / "drafts"))
    monkeypatch.setattr(config, "AETHERVISION_DATA_ROOT", str(data_root))
    monkeypatch.setattr(config, "AETHERVISION_PUBLIC_PATH", "/project-data")

    def fail_download(*_args, **_kwargs):
        raise AssertionError("download should not be called for AetherVision local media")

    monkeypatch.setattr(add_videos_module, "download", fail_download)

    try:
        videos = add_videos_module._prepare_videos_local_files(
            f"http://localhost/get_draft?draft_id={draft_id}",
            '[{"video_url":"http://localhost:5254/project-data/p1/video/clip.mp4","start":0,"end":1000000}]',
        )
    finally:
        DRAFT_CACHE.pop(draft_id, None)

    assert videos[0]["local_video_path"] == str(video_path)
    assert not os.listdir(tmp_path / "drafts" / draft_id / "assets" / "videos")
