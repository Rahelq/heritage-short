
import json
import subprocess
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from pipeline.logger import log_run

ROOT = Path(__file__).resolve().parents[1]

CLIPS = ROOT / "outputs/clips"
RADIO = ROOT / "outputs/radio_cut"
FINAL = ROOT / "outputs/final"
MUSIC = ROOT / "outputs/music/mixed_audio.wav"

FINAL.mkdir(parents=True, exist_ok=True)

FPS = 24


def ffmpeg(args):
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner",
            "-loglevel", "error", *args
        ],
        cwd=ROOT,
        check=True
    )


def load_font(size, bold=False):

    names = [
        "C:/Windows/Fonts/arialbd.ttf"
        if bold else
        "C:/Windows/Fonts/arial.ttf",
        "DejaVuSans.ttf"
    ]

    for name in names:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue

    return ImageFont.load_default()


def centered_text(draw, text, y, font, color):

    draw.text(
        (640, y),
        text,
        font=font,
        fill=color,
        anchor="mm"
    )


def create_cards():

    background = (28, 24, 20)
    gold = (232, 204, 155)
    white = (240, 236, 228)

    # Opening title

    intro = Image.new(
        "RGB", (1280, 720), background
    )

    draw = ImageDraw.Draw(intro)

    centered_text(
        draw,
        "THE ROOTS OF MY DREAMS",
        300,
        load_font(55, True),
        gold
    )

    draw.line(
        (440, 365, 840, 365),
        fill=gold,
        width=2
    )

    centered_text(
        draw,
        "A story of resilience, love and legacy",
        420,
        load_font(30),
        white
    )

    intro.save(FINAL / "intro.png")

    # AI disclosure card

    ending = Image.new(
        "RGB", (1280, 720), background
    )

    draw = ImageDraw.Draw(ending)

    centered_text(
        draw,
        "The Roots of My Dreams",
        180,
        load_font(48, True),
        gold
    )

    draw.line(
        (440, 245, 840, 245),
        fill=gold,
        width=2
    )

    centered_text(
        draw,
        "My dreams did not begin with me.",
        320,
        load_font(34),
        white
    )

    centered_text(
        draw,
        "They began with them.",
        375,
        load_font(34),
        white
    )

    centered_text(
        draw,
        "Inspired by a true family story",
        490,
        load_font(26),
        gold
    )

    centered_text(
        draw,
        "Created with AI",
        590,
        load_font(22),
        (170, 160, 145)
    )

    ending.save(FINAL / "end_card.png")
    print("Opening and closing cards created.")


def create_card_video(image, scene, output):

    frames = max(
        1,
        round(scene["end"] * FPS)
        - round(scene["start"] * FPS)
    )

    ffmpeg([
        "-loop", "1",
        "-framerate", str(FPS),
        "-i", str(image),
        "-frames:v", str(frames),
        "-vf", "setsar=1,format=yuv420p",
        "-an",
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "18",
        str(output)
    ])


def assemble_visuals(timeline):

    create_cards()

    videos = []

    for scene in timeline:

        shot_id = scene["shot_id"]

        if shot_id == "INTRO":

            clip = FINAL / "intro.mp4"

            create_card_video(
                FINAL / "intro.png",
                scene,
                clip
            )

        elif shot_id == "S12":

            clip = FINAL / "end_card.mp4"

            create_card_video(
                FINAL / "end_card.png",
                scene,
                clip
            )

        else:

            clip = CLIPS / f"{shot_id}.mp4"

        if not clip.exists():
            raise FileNotFoundError(clip)

        videos.append(clip)

    concat_file = FINAL / "video_list.txt"

    concat_file.write_text(
        "\n".join(
            f"file '{p.resolve().as_posix()}'"
            for p in videos
        ),
        encoding="utf-8"
    )

    visuals = FINAL / "visuals.mp4"

    ffmpeg([
        "-f", "concat",
        "-safe", "0",
        "-i", str(concat_file),
        "-an",
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "18",
        "-pix_fmt", "yuv420p",
        str(visuals)
    ])

    print("Visual timeline assembled.")

    return visuals


def render_version(visuals, duration, vertical=False):

    subtitle_path = "outputs/radio_cut/subtitles.srt"

    if vertical:

        width = 1080
        height = 1920

        # Keep the full original scene visible.
        # Avoid cropping people or important details.

        resize = (
            "scale=1080:1920:"
            "force_original_aspect_ratio=decrease,"
            "pad=1080:1920:"
            "(ow-iw)/2:(oh-ih)/2:"
            "color=0x1c1814"
        )

        subtitle_style = (
            "FontName=Arial,"
            "FontSize=12,"
            "PrimaryColour=&H00FFFFFF,"
            "Outline=1.5,"
            "Alignment=2,"
            "MarginV=65,"
            "MarginL=15,"
            "MarginR=15"
        )

        output = FINAL / "heritage_short_vertical.mp4"

    else:

        width = 1920
        height = 1080

        resize = "scale=1920:1080"

        subtitle_style = (
            "FontName=Arial,"
            "FontSize=20,"
            "PrimaryColour=&H00FFFFFF,"
            "Outline=2,"
            "Alignment=2,"
            "MarginV=20"
        )

        output = FINAL / "heritage_short_horizontal.mp4"

    filters = (
        resize
        + ",setsar=1,"
        + f"subtitles={subtitle_path}:"
        + f"force_style='{subtitle_style}',"
        + "format=yuv420p"
    )

    print(f"Rendering: {output.name}", flush=True)

    start = time.perf_counter()

    ffmpeg([
        "-i", str(visuals),
        "-i", str(MUSIC),
        "-vf", filters,
        "-map", "0:v:0",
        "-map", "1:a:0",
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "20",
        "-c:a", "aac",
        "-b:a", "192k",
        "-movflags", "+faststart",
        "-t", str(duration),
        "-shortest",
        str(output)
    ])

    elapsed = round(
        time.perf_counter() - start, 2
    )

    log_run({
        "stage": "assembly",
        "model": "FFmpeg",
        "resolution": f"{width}x{height}",
        "fps": FPS,
        "duration_seconds": duration,
        "subtitles": True,
        "latency_seconds": elapsed,
        "cost_usd": 0,
        "success": True,
        "output": str(output.relative_to(ROOT))
    })

    print(f"Completed: {output.name}")


def assemble_final():

    timeline = json.loads(
        (RADIO / "timeline.json").read_text(
            encoding="utf-8"
        )
    )

    duration = timeline[-1]["end"]

    print(f"Film duration: {duration:.2f}s")

    if not 60 <= duration <= 90:
        raise ValueError(
            "Film must be between 60 and 90 seconds."
        )

    visuals = assemble_visuals(timeline)

    render_version(
        visuals,
        duration,
        vertical=False
    )

    render_version(
        visuals,
        duration,
        vertical=True
    )

    print("\nBoth final films created successfully!")


if __name__ == "__main__":
    assemble_final()
