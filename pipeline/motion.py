
import json
import math
import hashlib
import subprocess
import time
from pathlib import Path

from pipeline.logger import log_run

ROOT = Path(__file__).resolve().parents[1]

KEYFRAMES = ROOT / "outputs/keyframes"
CLIPS = ROOT / "outputs/clips"
TIMELINE = ROOT / "outputs/radio_cut/timeline.json"
CACHE = ROOT / ".cache/motion"

CLIPS.mkdir(parents=True, exist_ok=True)
CACHE.mkdir(parents=True, exist_ok=True)

FPS = 24

MOTIONS = {
    "S01": "zoom_in",
    "S02": "pan_right",
    "S03": "pan_left",
    "S04": "zoom_in",
    "S05": "zoom_in",
    "S06": "zoom_out",
    "S07": "pan_right",
    "S08": "zoom_out",
    "S09": "zoom_in",
    "S10": "zoom_in",
    "S11": "zoom_out"
}


def run_ffmpeg(args):

    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner",
            "-loglevel", "error", *args
        ],
        cwd=ROOT,
        check=True
    )


def create_motion(scene):

    shot_id = scene["shot_id"]

    image = KEYFRAMES / f"{shot_id}.png"
    output = CLIPS / f"{shot_id}.mp4"

    if not image.exists():
        raise FileNotFoundError(image)

    start_frame = round(scene["start"] * FPS)
    end_frame = round(scene["end"] * FPS)

    frames = max(1, end_frame - start_frame)
    duration = frames / FPS

    motion = MOTIONS.get(shot_id, "zoom_in")

    params = {
        "shot_id": shot_id,
        "duration": duration,
        "frames": frames,
        "motion": motion,
        "fps": FPS,
        "resolution": "1280x720",
        "image_hash": hashlib.sha256(
            image.read_bytes()
        ).hexdigest(),
        "version": 1
    }

    key = hashlib.sha256(
        json.dumps(
            params, sort_keys=True
        ).encode()
    ).hexdigest()

    marker = CACHE / f"{shot_id}.json"

    if marker.exists() and output.exists():

        old = json.loads(
            marker.read_text(encoding="utf-8")
        )

        if old.get("key") == key:
            print(f"{shot_id}: Cached motion clip.")
            return

    progress = f"on/{max(1, frames-1)}"

    if motion == "zoom_in":

        z = f"1+0.08*({progress})"
        x = "iw/2-iw/zoom/2"

    elif motion == "zoom_out":

        z = f"1.08-0.08*({progress})"
        x = "iw/2-iw/zoom/2"

    elif motion == "pan_right":

        z = "1.10"
        x = f"(iw-iw/zoom)*({progress})"

    else:

        z = "1.10"
        x = f"(iw-iw/zoom)*(1-({progress}))"

    y = "ih/2-ih/zoom/2"

    vf = (
        "scale=2560:1440:"
        "force_original_aspect_ratio=increase,"
        "crop=2560:1440,"
        f"zoompan=z='{z}':"
        f"x='{x}':y='{y}':"
        f"d={frames}:s=1280x720:fps={FPS},"
        "setsar=1,format=yuv420p"
    )

    print(
        f"Animating {shot_id}: "
        f"{motion}, {duration:.2f}s",
        flush=True
    )

    start = time.perf_counter()

    run_ffmpeg([
        "-i", str(image),
        "-vf", vf,
        "-frames:v", str(frames),
        "-an",
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "18",
        str(output)
    ])

    elapsed = round(
        time.perf_counter() - start, 2
    )

    marker.write_text(
        json.dumps({"key": key}),
        encoding="utf-8"
    )

    log_run({
        "stage": "motion",
        "model": "FFmpeg Ken Burns",
        **params,
        "latency_seconds": elapsed,
        "cost_usd": 0,
        "success": True,
        "output": str(output.relative_to(ROOT))
    })

    print(f"Saved: {output.name}")


def generate_motion(shot_id=None):

    timeline = json.loads(
        TIMELINE.read_text(encoding="utf-8")
    )

    for scene in timeline:

        if scene["shot_id"] in ["INTRO", "S12"]:
            continue

        if shot_id and scene["shot_id"] != shot_id:
            continue

        create_motion(scene)

    print("\nMotion generation completed!")


if __name__ == "__main__":

    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--shot")

    args = parser.parse_args()

    generate_motion(args.shot)
