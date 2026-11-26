
import os
import wave
import time
import json
from pathlib import Path
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv(".env")

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY"),
    vertexai=False,
    http_options=types.HttpOptions(
        api_version="v1beta"
    )
)

model = "gemini-3.8-flash-tts"
start = time.perf_counter()

try:
    response = client.models.generate_content(
        model=model,
        contents=(
    "Speak in fluent, native Ethiopian Amharic. "
    "Use authentic Ethiopian pronunciation, natural rhythm "
    "and intonation, without a foreign accent. "
    "Use a slightly feminine, youthful adult female voice "
    "with a soft, warm and gentle tone. "
    "Keep the pitch natural, not too high or childish. "
    "You are a young Ethiopian woman telling a heartfelt "
    "family story about her grandmother. "
    "Speak with sincerity and subtle emotion. "
    "Avoid exaggerated expressions or robotic delivery. "
    "Read only the following Amharic text:\n\n"
    "ሕልሜ ከእኔ አልጀመረም። "
    "ከእነሱ ነው የጀመረው።"
),
        config=types.GenerateContentConfig(
            response_modalities=["AUDIO"],
            speech_config=types.SpeechConfig(
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(
                        voice_name="Kore"
                    )
                )
            )
        )
    )

    audio = response.candidates[0].content.parts[0].inline_data
    data = audio.data

    output = Path("outputs/narration/test_soft_female.wav")
    output.parent.mkdir(parents=True, exist_ok=True)

    if data.startswith(b"RIFF"):
        output.write_bytes(data)
    else:
        with wave.open(str(output), "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(24000)
            wav.writeframes(data)

    result = {
        "stage": "narration",
        "model": model,
        "voice": "Kore",
        "latency_seconds": round(time.perf_counter() - start, 2),
        "status": "success",
        "cost_usd": None,
        "seed": None,
        "output": str(output)
    }

    print("SUCCESS: Audio generated!")
    print("Saved to:", output)

except Exception as e:
    result = {
        "stage": "narration",
        "model": model,
        "latency_seconds": round(time.perf_counter() - start, 2),
        "status": "failed",
        "error": str(e)
    }

    print("FAILED:", e)

finally:
    with open("runs.jsonl", "a", encoding="utf-8") as log:
        log.write(json.dumps(result, ensure_ascii=False) + "\n")
