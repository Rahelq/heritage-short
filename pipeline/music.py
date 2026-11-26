
import json
import subprocess
import time
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]

MUSIC = ROOT / "outputs/music/selected_soundtrack.wav"
RADIO = ROOT / "outputs/radio_cut/radio_cut.mp4"
NARRATION = ROOT / "outputs/radio_cut/narration.wav"

MIXED_AUDIO = ROOT / "outputs/music/mixed_audio.wav"
OUTPUT = ROOT / "outputs/radio_cut/radio_cut_with_music.mp4"


def run_ffmpeg(args):
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner",
         "-loglevel", "error", *args],
        check=True,
        cwd=ROOT
    )


def get_duration(path):
    result = subprocess.check_output([
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(path)
    ])

    return float(result.decode().strip())


def mix_music():
    for path in [MUSIC, RADIO, NARRATION]:
        if not path.exists():
            raise FileNotFoundError(path)

    duration = get_duration(NARRATION)
    music_duration = get_duration(MUSIC)

    print(f"Narration timeline: {duration:.2f}s")
    print(f"Original soundtrack: {music_duration:.2f}s")
    print("Mixing narration and music...")

    start = time.perf_counter()

    fade_start = max(0, duration - 3.0)

    filters = (
        "[0:a]aresample=48000,"
        "aformat=channel_layouts=stereo,"
        "asplit=2[voice][control];"

        "[1:a]aresample=48000,"
        "aformat=channel_layouts=stereo,"
        "volume=0.50,"
        "afade=t=in:st=0:d=0.5,"
        f"afade=t=out:st={fade_start}:d=3.0[music];"

        "[music][control]"
        "sidechaincompress="
        "threshold=0.08:"
        "ratio=2:"
        "attack=30:"
        "release=500[ducked];"

        "[voice][ducked]"
        "amix=inputs=2:duration=first:normalize=0,"
        "alimiter=limit=0.95:level=false[mixed]"
    )

    run_ffmpeg([
        "-i", str(NARRATION),
        "-stream_loop", "-1",
        "-i", str(MUSIC),
        "-filter_complex", filters,
        "-map", "[mixed]",
        "-t", str(duration),
        "-ar", "48000",
        "-c:a", "pcm_s16le",
        str(MIXED_AUDIO)
    ])

    print("Mixed audio generated.")
    print("Creating radio cut with music...")

    run_ffmpeg([
        "-i", str(RADIO),
        "-i", str(MIXED_AUDIO),
        "-map", "0:v:0",
        "-map", "1:a:0",
        "-c:v", "copy",
        "-c:a", "aac",
        "-b:a", "192k",
        "-shortest",
        str(OUTPUT)
    ])

    elapsed = time.perf_counter() - start

    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "stage": "music_integration",
        "model": "FFmpeg DSP",
        "soundtrack_model": "ACE-Step 1.5 Turbo",
        "selected_candidate": 2,
        "music_volume": 0.50,
        "ducking_threshold": 0.08,
        "ducking_ratio": 2,
        "attack_ms": 30,
        "release_ms": 500,
        "duration_seconds": round(duration, 2),
        "latency_seconds": round(elapsed, 2),
        "cost_usd": 0,
        "success": True,
        "output": str(OUTPUT.relative_to(ROOT))
    }

    with open(ROOT / "runs.jsonl", "a",
              encoding="utf-8") as file:
        file.write(json.dumps(record) + "\n")

    print("\nMusic integration completed!")
    print(f"Duration: {duration:.2f} seconds")
    print(f"Processing time: {elapsed:.2f} seconds")
    print(f"Output: {OUTPUT}")


if __name__ == "__main__":
    mix_music()
