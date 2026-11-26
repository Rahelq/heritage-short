import json
import copy
import base64
from io import BytesIO
from pathlib import Path

import pytest
from PIL import Image
from jsonschema import validate, ValidationError

from pipeline.validator import load_storyboard
from pipeline.cache import generate_cache_key

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def storyboard():
    return json.loads(
        (ROOT / "storyboard.json").read_text(
            encoding="utf-8"
        )
    )


@pytest.fixture
def schema():
    return json.loads(
        (ROOT / "schema/storyboard.schema.json")
        .read_text(encoding="utf-8")
    )


def test_storyboard_schema(storyboard, schema):
    validate(instance=storyboard, schema=schema)


def test_storyboard_validator():
    assert load_storyboard() is not None


def test_invalid_storyboard(storyboard, schema):
    invalid = copy.deepcopy(storyboard)
    del invalid["shots"]

    with pytest.raises(ValidationError):
        validate(instance=invalid, schema=schema)


def test_shot_count(storyboard):
    assert 8 <= len(storyboard["shots"]) <= 12


def test_unique_shot_ids(storyboard):
    ids = [shot["id"] for shot in storyboard["shots"]]
    assert len(ids) == len(set(ids))


def test_planned_duration(storyboard):
    duration = sum(
        shot["duration"] for shot in storyboard["shots"]
    )

    assert 60 <= duration <= 90
    assert duration == storyboard["target_duration_seconds"]


def test_required_narration_and_subtitles(storyboard):
    for shot in storyboard["shots"]:
        if shot.get("end_card") or shot["id"] == "S12":
            continue

        assert shot["narration"].strip()
        assert shot["subtitle"].strip()


def test_cache_key_is_deterministic():
    data = {"prompt": "Ethiopian landscape", "seed": 42}

    assert generate_cache_key(data) == generate_cache_key(data)


def test_cache_key_order_independent():
    first = {"prompt": "Ethiopian landscape", "seed": 42}
    second = {"seed": 42, "prompt": "Ethiopian landscape"}

    assert generate_cache_key(first) == generate_cache_key(second)


def test_cache_invalidates_changed_prompt():
    original = {
        "prompt": "Traditional Ethiopian village",
        "seed": 42
    }

    modified = {
        "prompt": "Traditional Ethiopian village at sunrise",
        "seed": 42
    }

    assert generate_cache_key(original) != generate_cache_key(modified)


def test_cache_invalidates_changed_seed():
    original = {"prompt": "Ethiopian village", "seed": 42}
    modified = {"prompt": "Ethiopian village", "seed": 123}

    assert generate_cache_key(original) != generate_cache_key(modified)


def test_selective_keyframe_regeneration(
    monkeypatch, tmp_path, storyboard
):
    from pipeline import keyframes

    output = tmp_path / "keyframes"
    cache = tmp_path / "cache"
    references = tmp_path / "references"

    for folder in [output, cache, references]:
        folder.mkdir()

    monkeypatch.setattr(keyframes, "OUTPUT_DIR", output)
    monkeypatch.setattr(keyframes, "CACHE_DIR", cache)
    monkeypatch.setattr(keyframes, "REF_DIR", references)
    monkeypatch.setattr(keyframes, "ROOT", tmp_path)
    monkeypatch.setattr(keyframes, "log_run", lambda data: None)

    for name in [
        "grandmother_child.png",
        "grandparents_young.png",
        "grandmother_granddaughter.png"
    ]:
        Image.new("RGB", (64, 64), "brown").save(
            references / name
        )

    buffer = BytesIO()

    Image.new("RGB", (64, 64), "green").save(
        buffer, format="PNG"
    )

    encoded = base64.b64encode(
        buffer.getvalue()
    ).decode()

    calls = []

    class FakeResponse:
        ok = True
        status_code = 200

        def json(self):
            return {"result": {"image": encoded}}

    def fake_post(*args, **kwargs):
        calls.append(kwargs["files"]["prompt"])
        return FakeResponse()

    monkeypatch.setattr(
        keyframes.requests, "post", fake_post
    )

    first = copy.deepcopy(storyboard["shots"][0])
    second = copy.deepcopy(storyboard["shots"][1])

    # Initial generation: two simulated API calls.
    keyframes.generate_keyframe(first)
    keyframes.generate_keyframe(second)

    assert len(calls) == 2

    # Unchanged prompts: both should use cached images.
    keyframes.generate_keyframe(first)
    keyframes.generate_keyframe(second)

    assert len(calls) == 2

    # Modify only the first shot.
    first["image_prompt"] += " Warm sunrise lighting."

    keyframes.generate_keyframe(first)
    keyframes.generate_keyframe(second)

    # Only the modified shot should be regenerated.
    assert len(calls) == 3


def test_local_production_assets(storyboard):
    for shot in storyboard["shots"]:

        shot_id = shot["id"]

        if shot["narration"]:
            assert (
                ROOT / "outputs/narration"
                / f"{shot_id}.wav"
            ).is_file()

        if not shot.get("end_card") and shot_id != "S12":
            assert (
                ROOT / "outputs/keyframes"
                / f"{shot_id}.png"
            ).is_file()

    assert (
        ROOT / "outputs/music/selected_soundtrack.wav"
    ).is_file()


def test_final_timeline():
    path = ROOT / "outputs/radio_cut/timeline.json"

    timeline = json.loads(
        path.read_text(encoding="utf-8")
    )

    assert timeline[0]["shot_id"] == "INTRO"
    assert timeline[0]["duration"] == 3.0

    assert timeline[-1]["shot_id"] == "S12"

    for previous, current in zip(timeline, timeline[1:]):
        assert abs(
            previous["end"] - current["start"]
        ) < 0.01

    assert 60 <= timeline[-1]["end"] <= 90


def test_final_video_outputs():
    for filename in [
        "heritage_short_horizontal.mp4",
        "heritage_short_vertical.mp4"
    ]:
        path = ROOT / "outputs/final" / filename

        assert path.is_file()
        assert path.stat().st_size > 0