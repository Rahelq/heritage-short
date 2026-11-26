
import json
import wave
import subprocess
import textwrap
from pathlib import Path

from pipeline.validator import load_storyboard

ROOT = Path(__file__).resolve().parents[1]

NARRATION_DIR = ROOT / "outputs" / "narration"
RADIO_DIR = ROOT / "outputs" / "radio_cut"

RADIO_DIR.mkdir(parents=True, exist_ok=True)


def run_ffmpeg(args):
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner",
         "-loglevel", "error", *args],
        check=True,
        cwd=ROOT
    )


def audio_duration(path):
    with wave.open(str(path), "rb") as audio:
        return audio.getnframes() / audio.getframerate()


def srt_timestamp(seconds):
    milliseconds = round(seconds * 1000)

    hours, remainder = divmod(milliseconds, 3600000)
    minutes, remainder = divmod(remainder, 60000)
    secs, millis = divmod(remainder, 1000)

    return (
        f"{hours:02}:{minutes:02}:"
        f"{secs:02},{millis:03}"
    )


def create_radio_cut(storyboard):
    timeline = []
    subtitle_entries = []
    audio_segments = []

    current_time = 0.0
    intro_duration = 3.0

    intro_segment = RADIO_DIR / "intro.wav"

    run_ffmpeg([
        "-f", "lavfi",
        "-i", "anullsrc=r=24000:cl=mono",
        "-t", str(intro_duration),
        "-c:a", "pcm_s16le",
        str(intro_segment)
    ])

    audio_segments.append(intro_segment)

    timeline.append({
        "shot_id": "INTRO",
        "start": 0.0,
        "end": intro_duration,
        "duration": intro_duration,
        "narration_duration": 0.0
    })

    current_time = intro_duration
    for shot in storyboard["shots"]:
        shot_id = shot["id"]
        narration = shot["narration"].strip()
        planned = shot["duration"]

        segment = RADIO_DIR / f"{shot_id}.wav"

        if narration:
            source = NARRATION_DIR / f"{shot_id}.wav"

            if not source.exists():
                raise FileNotFoundError(source)

            actual = audio_duration(source)

            duration = actual + 0.45

            run_ffmpeg([
                "-i", str(source),
                "-af", "apad",
                "-t", str(duration),
                "-ar", "24000",
                "-ac", "1",
                "-c:a", "pcm_s16le",
                str(segment)
            ])

            subtitle = textwrap.fill(
                shot["subtitle"],
                width=55
            )

            subtitle_entries.append(
                f"{len(subtitle_entries) + 1}\n"
                f"{srt_timestamp(current_time)} --> "
                f"{srt_timestamp(current_time + actual)}\n"
                f"{subtitle}\n"
            )

        else:
            actual = 0
            duration = planned

            run_ffmpeg([
                "-f", "lavfi",
                "-i", "anullsrc=r=24000:cl=mono",
                "-t", str(duration),
                "-c:a", "pcm_s16le",
                str(segment)
            ])

        timeline.append({
            "shot_id": shot_id,
            "start": round(current_time, 3),
            "end": round(current_time + duration, 3),
            "duration": round(duration, 3),
            "narration_duration": round(actual, 3)
        })

        audio_segments.append(segment)
        current_time += duration

        print(
            f"{shot_id}: "
            f"{duration:.2f}s scene | "
            f"{actual:.2f}s narration"
        )

    if not 60 <= current_time <= 90:
        raise ValueError(
            f"Radio cut duration is {current_time:.2f}s. "
            "Required duration: 60-90 seconds."
        )

    concat_file = RADIO_DIR / "audio_list.txt"

    concat_file.write_text(
        "\n".join(
            f"file '{p.name}'"
            for p in audio_segments
        ),
        encoding="utf-8"
    )

    combined_audio = RADIO_DIR / "narration.wav"

    run_ffmpeg([
        "-f", "concat",
        "-safe", "0",
        "-i", str(concat_file),
        "-c:a", "pcm_s16le",
        str(combined_audio)
    ])

    subtitles = RADIO_DIR / "subtitles.srt"

    subtitles.write_text(
        "\n".join(subtitle_entries),
        encoding="utf-8"
    )

    timeline_file = RADIO_DIR / "timeline.json"

    timeline_file.write_text(
        json.dumps(timeline, indent=2),
        encoding="utf-8"
    )

    output = RADIO_DIR / "radio_cut.mp4"

    subtitle_filter = (
        "subtitles=outputs/radio_cut/subtitles.srt:"
        "force_style='FontName=Arial,FontSize=20,"
        "PrimaryColour=&H00FFFFFF,"
        "Outline=2,Alignment=2,MarginV=25'"
    )

    run_ffmpeg([
        "-f", "lavfi",
        "-i", "color=c=black:s=1280x720:r=24",
        "-i", str(combined_audio),
        "-vf", subtitle_filter,
        "-c:v", "libx264",
        "-preset", "fast",
        "-c:a", "aac",
        "-b:a", "192k",
        "-pix_fmt", "yuv420p",
        "-shortest",
        str(output)
    ])

    print("\nRadio cut generated successfully!")
    print(f"Duration: {current_time:.2f} seconds")
    print(f"Video: {output}")
    print(f"Subtitles: {subtitles}")
    print(f"Timeline: {timeline_file}")

    return output


if __name__ == "__main__":
    create_radio_cut(load_storyboard())
