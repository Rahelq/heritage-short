
import os
import json
import time
import base64
import hashlib
import argparse
import shutil
import requests

from pathlib import Path
from io import BytesIO
from dotenv import load_dotenv
from PIL import Image

from pipeline.validator import load_storyboard
from pipeline.logger import log_run

ROOT = Path(__file__).resolve().parents[1]

load_dotenv(ROOT / ".env")

ACCOUNT = os.getenv("CLOUDFLARE_ACCOUNT_ID")
TOKEN = os.getenv("CLOUDFLARE_API_TOKEN")
MODEL = os.getenv("CLOUDFLARE_IMAGE_MODEL")

OUTPUT_DIR = ROOT / "outputs/keyframes"
REF_DIR = ROOT / "assets/references"
CACHE_DIR = ROOT / ".cache/keyframes"

for folder in [OUTPUT_DIR, CACHE_DIR]:
    folder.mkdir(parents=True, exist_ok=True)

WIDTH = 1024
HEIGHT = 576
SEED = 42

STYLE = (
    "Semi-realistic hand-painted cinematic illustration, "
    "authentic rural Ethiopian Gondar and Amhara heritage, "
    "natural Ethiopian brown skin tones, "
    "traditional thatched round tukul houses, "
    "mud and stone walls, Ethiopian highland landscapes, "
    "rural farmland and unpaved paths where appropriate, "
    "traditional handwoven Ethiopian cotton clothing, "
    "Gondar Jano, habesha kemis and netela where appropriate, "
    "warm earthy colors and natural sunlight, "
    "respectful emotional storytelling, "
    "fictionalized characters, "
    "center important subjects for vertical video cropping, "
    "no text, no watermark."
)

SCENE_DETAILS = {
    "S01": (
        "Close-up of a rural Ethiopian child's hands "
        "holding roasted barley qollo. "
        "Traditional woven cotton clothing and "
        "rural Gondar atmosphere."
    ),

    "S02": (
        "Young Ethiopian girl doing exhausting household "
        "chores in a traditional rural Gondar homestead. "
        "Simple worn cotton clothing, clay pots, "
        "woven baskets and traditional tools."
    ),

    "S03": (
        "Young Ethiopian girl herding cattle in the "
        "Gondar highlands, rural farmland, wild fruits "
        "and natural streams. Simple rural clothing."
    ),

    "S04": (
        "A loving Ethiopian father feeding his young "
        "daughter by hand during dinner inside a "
        "traditional rural Ethiopian home. "
        "Traditional Ethiopian food and utensils."
    ),

    "S05": (
        "A young Ethiopian girl seeking safety near "
        "a traditional rural cattle shelter. "
        "Modest handwoven clothing, respectful "
        "non-graphic depiction of childhood hardship."
    ),

    "S06": (
        "Young adult Ethiopian married couple beginning "
        "their life together in rural Gondar. "
        "Husband in traditional Jano clothing, "
        "wife in traditional Gondar dress and netela. "
        "Humble home, love and determination."
    ),

    "S07": (
        "Hardworking Ethiopian grandparents rebuilding "
        "their livelihood in rural Gondar. "
        "Traditional Ethiopian cylindrical beehives, "
        "cattle, farmland and traditional clothing."
    ),

    "S08": (
        "Traditional Ethiopian rural family with children "
        "studying from books. Parents wearing Gondar "
        "traditional clothing. Humble family home, "
        "education, sacrifice and hope."
    ),

    "S09": (
        "Elderly Ethiopian grandparents in traditional "
        "Ethiopian Orthodox monastic clothing. "
        "Peaceful Ethiopian Orthodox church courtyard, "
        "spiritual devotion and quiet dignity."
    ),

    "S10": (
        "Elderly Ethiopian grandparents with their "
        "young adult granddaughter. Grandparents wear "
        "traditional Ethiopian clothing appropriate "
        "to their monastic life. "
        "Granddaughter wears modern blouse and trousers, "
        "holding books. Loving family atmosphere."
    ),

    "S11": (
        "Young adult Ethiopian granddaughter wearing "
        "modern contemporary clothing and holding books. "
        "Looking toward a hopeful future, "
        "with Ethiopian highlands in the background. "
        "Education, gratitude and family legacy."
    )
}

CHILD = "grandmother_child.png"
COUPLE = "grandparents_young.png"
ELDER = "grandmother_granddaughter.png"

REFERENCES = {
    "S01": [CHILD],
    "S02": [CHILD],
    "S03": [CHILD],
    "S04": [CHILD],
    "S05": [CHILD],
    "S06": [COUPLE],
    "S07": [COUPLE],
    "S08": [COUPLE],
    "S09": [COUPLE, ELDER],
    "S10": [COUPLE, ELDER],
    "S11": [ELDER]
}


def prepare_reference(path):
    with Image.open(path) as image:
        image = image.convert("RGB")
        image.thumbnail((480, 480))

        buffer = BytesIO()
        image.save(buffer, format="PNG")

        return buffer.getvalue()


def generate_keyframe(shot):

    shot_id = shot["id"]
    output = OUTPUT_DIR / f"{shot_id}.png"

    reference_names = REFERENCES.get(shot_id, [])

    reference_data = [
        prepare_reference(REF_DIR / name)
        for name in reference_names
    ]

    prompt = (
        shot["image_prompt"] + " "
        + SCENE_DETAILS.get(shot_id, "") + " "
        + STYLE
    )

    if reference_data:
        prompt += (
            " Use the relevant characters from the supplied "
            "reference images for visual consistency. "
            "Follow the current scene's age, clothing, "
            "environment and composition instructions "
            "rather than copying the reference composition."
        )

    parameters = {
        "model": MODEL,
        "prompt": prompt,
        "width": WIDTH,
        "height": HEIGHT,
        "seed": SEED,
        "references": reference_names,
        "reference_hashes": [
            hashlib.sha256(data).hexdigest()
            for data in reference_data
        ]
    }

    cache_key = hashlib.sha256(
        json.dumps(
            parameters,
            sort_keys=True,
            ensure_ascii=False
        ).encode("utf-8")
    ).hexdigest()

    cached = CACHE_DIR / f"{cache_key}.png"

    if cached.exists():
        shutil.copy2(cached, output)

        print(f"{shot_id}: Cache hit, no API call.")

        log_run({
            "stage": "keyframes",
            "shot_id": shot_id,
            **parameters,
            "cache_hit": True,
            "latency_seconds": 0,
            "cost_usd": 0,
            "success": True
        })

        return

    files = {
        "prompt": (None, prompt),
        "width": (None, str(WIDTH)),
        "height": (None, str(HEIGHT)),
        "seed": (None, str(SEED))
    }

    for index, data in enumerate(reference_data):

        files[f"input_image_{index}"] = (
            f"reference_{index}.png",
            data,
            "image/png"
        )

    url = (
        "https://api.cloudflare.com/client/v4/"
        f"accounts/{ACCOUNT}/ai/run/{MODEL}"
    )

    print(f"\nGenerating {shot_id}...", flush=True)
    start = time.perf_counter()

    try:
        response = requests.post(
            url,
            headers={
                "Authorization": f"Bearer {TOKEN}"
            },
            files=files,
            timeout=180
        )

        if not response.ok:
            raise RuntimeError(
                f"HTTP {response.status_code}: "
                f"{response.text}"
            )

        result = response.json()

        image_data = base64.b64decode(
            result["result"]["image"]
        )

        with Image.open(BytesIO(image_data)) as image:
            image.convert("RGB").save(output)

        shutil.copy2(output, cached)

        elapsed = round(
            time.perf_counter() - start, 2
        )

        log_run({
            "stage": "keyframes",
            "shot_id": shot_id,
            **parameters,
            "cache_hit": False,
            "latency_seconds": elapsed,
            "cost_usd": None,
            "success": True,
            "output": str(output.relative_to(ROOT))
        })

        print(f"Saved: {output.name}")
        print(f"Latency: {elapsed}s")

    except Exception as error:

        log_run({
            "stage": "keyframes",
            "shot_id": shot_id,
            **parameters,
            "success": False,
            "latency_seconds": round(
                time.perf_counter() - start, 2
            ),
            "cost_usd": None,
            "error": str(error)
        })

        raise


def generate_story_keyframes(shot_id=None):

    storyboard = load_storyboard()

    for shot in storyboard["shots"]:

        if shot.get("end_card") or shot["id"] == "S12":
            continue

        if shot_id and shot["id"] != shot_id:
            continue

        generate_keyframe(shot)

    print("\nKeyframe generation completed.")


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--keyframes",
        action="store_true"
    )

    parser.add_argument("--shot")

    args = parser.parse_args()

    if args.keyframes or args.shot:
        generate_story_keyframes(args.shot)
