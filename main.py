
import argparse
import subprocess
import sys
import time
from pathlib import Path

from pipeline.validator import load_storyboard
from pipeline.logger import log_run

ROOT = Path(__file__).resolve().parent


def run_stage(name, module, arguments=None):

    print("\n" + "=" * 60)
    print(f"STAGE: {name}")
    print("=" * 60, flush=True)

    command = [
        sys.executable,
        "-m",
        module
    ]

    if arguments:
        command.extend(arguments)

    start = time.perf_counter()

    try:

        subprocess.run(
            command,
            cwd=ROOT,
            check=True
        )

        elapsed = round(
            time.perf_counter() - start, 2
        )

        log_run({
            "stage": "orchestration",
            "component": name,
            "latency_seconds": elapsed,
            "success": True
        })

        print(f"Completed: {name} ({elapsed}s)")

    except subprocess.CalledProcessError as error:

        log_run({
            "stage": "orchestration",
            "component": name,
            "success": False,
            "error": str(error)
        })

        raise


def verify_assets(storyboard):

    missing = []

    for shot in storyboard["shots"]:

        shot_id = shot["id"]

        if shot["narration"]:

            audio = (
                ROOT / "outputs/narration"
                / f"{shot_id}.wav"
            )

            if not audio.exists():
                missing.append(audio)

        if shot_id != "S12" and not shot.get("end_card"):

            image = (
                ROOT / "outputs/keyframes"
                / f"{shot_id}.png"
            )

            if not image.exists():
                missing.append(image)

    music = (
        ROOT / "outputs/music"
        / "selected_soundtrack.wav"
    )

    if not music.exists():
        missing.append(music)

    if missing:

        print("\nMissing required assets:")

        for path in missing:
            print("-", path.relative_to(ROOT))

        raise FileNotFoundError(
            "Required production assets are missing."
        )

    print("All required production assets verified.")


def build_film():

    start = time.perf_counter()

    storyboard = load_storyboard()

    print("Storyboard validation successful.")
    print("Film:", storyboard["title"])

    verify_assets(storyboard)

    run_stage(
        "Radio cut and subtitles",
        "pipeline.radio_cut"
    )

    run_stage(
        "Music integration and audio ducking",
        "pipeline.music"
    )

    run_stage(
        "Motion generation",
        "pipeline.motion"
    )

    run_stage(
        "Horizontal and vertical assembly",
        "pipeline.assembly"
    )

    elapsed = round(
        time.perf_counter() - start, 2
    )

    print("\n" + "=" * 60)
    print("PRODUCTION PIPELINE COMPLETED")
    print("=" * 60)
    print(f"Total build time: {elapsed}s")

    print(
        "Horizontal:",
        "outputs/final/heritage_short_horizontal.mp4"
    )

    print(
        "Vertical:",
        "outputs/final/heritage_short_vertical.mp4"
    )


def main():

    parser = argparse.ArgumentParser(
        description="The Roots of My Dreams production pipeline"
    )

    parser.add_argument(
        "--stage",
        choices=[
            "validate",
            "keyframes",
            "narration",
            "music",
            "radio",
            "motion",
            "assembly",
            "build"
        ],
        default="build"
    )

    parser.add_argument(
        "--shot",
        help="Regenerate a specific shot"
    )

    args = parser.parse_args()

    load_storyboard()

    if args.shot and args.stage not in [
        "keyframes", "narration", "motion"
    ]:
        parser.error(
            "--shot is supported for keyframes, "
            "narration and motion only."
        )

    if args.stage == "validate":

        print("Storyboard validation successful.")
        verify_assets(load_storyboard())

    elif args.stage == "keyframes":

        options = (
            ["--shot", args.shot]
            if args.shot
            else ["--keyframes"]
        )

        run_stage(
            "Keyframe generation",
            "pipeline.keyframes",
            options
        )

    elif args.stage == "narration":

        options = (
            ["--shot", args.shot]
            if args.shot
            else []
        )

        run_stage(
            "Narration generation",
            "pipeline.narration",
            options
        )

    elif args.stage == "music":

        run_stage(
            "Music integration",
            "pipeline.music"
        )

    elif args.stage == "radio":

        run_stage(
            "Radio cut",
            "pipeline.radio_cut"
        )

    elif args.stage == "motion":

        options = (
            ["--shot", args.shot]
            if args.shot
            else []
        )

        run_stage(
            "Motion generation",
            "pipeline.motion",
            options
        )

    elif args.stage == "assembly":

        run_stage(
            "Final assembly",
            "pipeline.assembly"
        )

    else:

        build_film()


if __name__ == "__main__":
    main()
