import json
import time
from pathlib import Path

from acestep.handler import AceStepHandler
from acestep.inference import (
    GenerationParams,
    GenerationConfig,
    generate_music
)

ROOT = Path('/kaggle/working/ACE-Step-1.5')
OUTPUT = Path('/kaggle/working/ethiopian_soundtracks')
OUTPUT.mkdir(parents=True, exist_ok=True)

print('Initializing ACE-Step model...')
handler = AceStepHandler()
print(handler.initialize_service(
    project_root=str(ROOT),
    config_path='acestep-v15-turbo',
    device='cuda'
))

prompts = [
    (789,
        "Traditional Ethiopian Tizita minor qenet, "
        "Ethiopian pentatonic melody, solo masenqo, "
        "gentle six-string krar and soft washint flute, "
        "nostalgic rural Ethiopian folk instrumental, "
        "slow expressive ornamentation, intimate and emotional, "
        "no Western orchestration, no piano, no vocals."
    ),
    (101,
        "Traditional Ethiopian Bati qenet folk instrumental, "
        "Ethiopian pentatonic melodies, acoustic krar, "
        "masenqo and bamboo washint flute, "
        "gentle traditional rhythmic patterns, "
        "warm hopeful rural Ethiopian atmosphere, "
        "no synthesizers, no Western instruments, no vocals."
    ),
    (202,
        "Traditional Ethiopian Anchihoye qenet, "
        "expressive Ethiopian folk melodies, "
        "traditional masenqo and krar duet, "
        "gentle washint flute, sparse traditional percussion, "
        "reflective emotional storytelling, "
        "authentic Ethiopian acoustic folk arrangement, "
        "no electronic instruments, no vocals."
    )
]

for seed, prompt in prompts:

    print(f'\nGenerating soundtrack with seed {seed}')

    params = GenerationParams(
        task_type='text2music',
        caption=prompt,
        lyrics='[Instrumental]',
        instrumental=True,
        duration=90,
        bpm=70,
        inference_steps=8,
        shift=3.0,
        thinking=False,
        seed=seed
    )

    config = GenerationConfig(
        batch_size=1,
        seeds=[seed],
        use_random_seed=False,
        audio_format='wav'
    )

    start = time.perf_counter()

    result = generate_music(
        handler,
        None,
        params,
        config,
        save_dir=str(OUTPUT)
    )

    elapsed = time.perf_counter() - start

    record = {
        'stage': 'music',
        'model': 'acestep-v15-turbo',
        'prompt': prompt,
        'seed': seed,
        'duration_seconds': 90,
        'bpm': 70,
        'inference_steps': 8,
        'shift': 3.0,
        'latency_seconds': round(elapsed, 2),
        'success': result.success,
        'provider': 'Kaggle'
    }

    if result.success:
        for audio in result.audios:
            print('Generated:', audio['path'])
    else:
        print('Failed:', result.error)
        record['error'] = str(result.error)

    with open(OUTPUT / 'music_runs.jsonl', 'a') as f:
        f.write(json.dumps(record) + '\n')

    print(f'Generation time: {elapsed:.2f} seconds')

print('\nMusic generation finished.')
