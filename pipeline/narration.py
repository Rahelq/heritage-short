
import os
import time
import wave
import shutil
import json
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types

from pipeline.cache import generate_cache_key
from pipeline.logger import log_run
from pipeline.validator import load_storyboard

ROOT = Path(__file__).resolve().parents[1]

load_dotenv(ROOT / ".env")

MODEL = os.getenv("GEMINI_TTS_MODEL")
VOICE = os.getenv("GEMINI_TTS_VOICE")

OUTPUT_DIR = ROOT / "outputs" / "narration"
CACHE_DIR = ROOT / ".cache" / "narration"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
CACHE_DIR.mkdir(parents=True, exist_ok=True)

VOICE_PROMPT = (
    "Directorial instructions (DO NOT read aloud):\n"
    "Speak in natural, native Ethiopian Amharic.\n"
    "The narrator is a mature adult Ethiopian woman "
    "in her mid-twenties.\n"
    "Use a warm, calm, naturally feminine voice "
    "with a medium pitch.\n"
    "Do not sound like a child or teenager.\n"
    "Avoid high-pitched, playful or childish delivery.\n"
    "Maintain authentic Ethiopian pronunciation, "
    "natural rhythm and gentle emotion.\n"
    "Keep the voice steady and consistent.\n"
    "Do not speak any instructions or introductory words.\n"
    "Only speak the text after TRANSCRIPT.\n\n"
    "TRANSCRIPT:\n"
    "Maintain a steady adult female vocal tone.\n"
    "Use a consistent medium pitch and speaking pace.\n"
    "Avoid sudden changes in vocal depth or intensity.\n"
)


def create_client():
    key = os.getenv("GEMINI_API_KEY")

    if not key or not MODEL or not VOICE:
        raise RuntimeError(
            "Missing Gemini configuration in .env"
        )

    return genai.Client(
        api_key=key,
        vertexai=False,
        http_options=types.HttpOptions(
            api_version="v1beta"
        )
    )


def audio_duration(path):
    with wave.open(str(path), "rb") as wav:
        return wav.getnframes() / wav.getframerate()


def save_audio(data, output):
    if data.startswith(b"RIFF"):
        output.write_bytes(data)
    else:
        with wave.open(str(output), "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(24000)
            wav.writeframes(data)


def generate_shot(client, shot):
    shot_id = shot["id"]
    text = shot["narration"].strip()

    if not text:
        return None

    output = OUTPUT_DIR / f"{shot_id}.wav"

    parameters = {
        "model": MODEL,
        "voice": VOICE,
        "prompt": VOICE_PROMPT,
        "text": text,
        "format": "wav",
        "api_version": "v1beta"
    }

    cache_key = generate_cache_key(parameters)
    cached = CACHE_DIR / f"{cache_key}.wav"

    if cached.exists():
        shutil.copyfile(cached, output)

        print(f"[CACHE HIT] {shot_id}")

        log_run({
            "stage": "narration",
            "shot_id": shot_id,
            "model": MODEL,
            "voice": VOICE,
            "status": "cache_hit",
            "cache_key": cache_key,
            "cost_usd": 0
        })

    else:
        print(f"[GENERATING] {shot_id}")

        for attempt in range(1, 4):
            start = time.perf_counter()

            try:
                response = client.models.generate_content(
                    model=MODEL,
                    contents=VOICE_PROMPT + text,
                    config=types.GenerateContentConfig(
                        response_modalities=["AUDIO"],
                        speech_config=types.SpeechConfig(
                            voice_config=types.VoiceConfig(
                                prebuilt_voice_config=(
                                    types.PrebuiltVoiceConfig(
                                        voice_name=VOICE
                                    )
                                )
                            )
                        )
                    )
                )

                audio = next(
                    part.inline_data
                    for part in
                    response.candidates[0].content.parts
                    if part.inline_data
                    and part.inline_data.mime_type
                    .startswith("audio/")
                )

                save_audio(audio.data, output)

                duration = audio_duration(output)

                shutil.copyfile(output, cached)

                log_run({
                    "stage": "narration",
                    "shot_id": shot_id,
                    "model": MODEL,
                    "parameters": parameters,
                    "seed": None,
                    "attempt": attempt,
                    "status": "success",
                    "latency_seconds": round(
                        time.perf_counter() - start, 2
                    ),
                    "audio_duration_seconds": round(
                        duration, 2
                    ),
                    "cache_key": cache_key,
                    "cost_usd": None
                })

                break

            except Exception as e:
                log_run({
                    "stage": "narration",
                    "shot_id": shot_id,
                    "model": MODEL,
                    "parameters": parameters,
                    "seed": None,
                    "attempt": attempt,
                    "status": "failed",
                    "error": type(e).__name__,
                    "latency_seconds": round(
                        time.perf_counter() - start, 2
                    ),
                    "cost_usd": None
                })

                print(f"[FAILED] {shot_id}: {e}")

                code = getattr(e, "code", None)

                if attempt == 3 or code in (400, 401, 403, 404, 429):
                    raise

                time.sleep(5 * attempt)

    duration = audio_duration(output)

    print(
        f"  Actual: {duration:.2f}s | "
        f"Planned: {shot['duration']}s"
    )

    return {
        "shot_id": shot_id,
        "planned_seconds": shot["duration"],
        "actual_seconds": round(duration, 2),
        "output": str(output.relative_to(ROOT))
    }


def generate_narration(storyboard, shot_id=None):
    client = create_client()
    results = []

    for shot in storyboard["shots"]:
        if shot_id and shot["id"] != shot_id:
            continue

        result = generate_shot(client, shot)

        if result:
            results.append(result)

    total = sum(r["actual_seconds"] for r in results)

    if shot_id is None:
        report = OUTPUT_DIR / "durations.json"

        report.write_text(
            json.dumps(results, indent=2),
            encoding="utf-8"
        )

    print("\nNarration generation completed.")
    print(f"Total generated speech: {total:.2f}s")

    return results


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--shot")
    args = parser.parse_args()

    generate_narration(
        load_storyboard(),
        shot_id=args.shot
    )
