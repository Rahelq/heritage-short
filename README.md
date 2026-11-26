# The Roots of My Dreams | የሕልሜ ሥሮች

A 79.63-second heritage short about my paternal grandmother's resilience, my grandparents' partnership, and the education they made possible. Amharic narration, English subtitles and an original generated instrumental score accompany fictionalized illustrations of rural Ethiopia.

## Setup
Python 3.13 (local build tested on Windows), FFmpeg/ffprobe on PATH, Git Bash; Kaggle Python 3.11 with GPU for ACE-Step.

```bash
python -m venv .venv
source .venv/Scripts/activate # Windows Git Bash; Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```
Set your own provider credentials locally; never commit `.env`.

## Build
With approved source assets present, run:

```bash
python main.py --stage validate
python main.py --stage build
```
The build generates the radio cut, subtitles, ducked soundtrack, motion clips and both MP4s in `outputs/final/`. Required inputs: `outputs/narration/S01.wav` through `S11.wav`, `outputs/keyframes/S01.png` through `S11.png`, `outputs/music/selected_soundtrack.wav`. Reference PNGs belong in `assets/references/`.

A clean clone needs these assets restored separately if outputs are excluded from Git. The build does not automatically generate missing AI assets; this is a reproducibility limitation. Generate keyframes with `python main.py --stage keyframes`, narration with `python main.py --stage narration`, and music separately in Kaggle using ACE-Step. Preserve approved narration: different models were used across shots and a full rerun may change voices or exhaust quota.

Targeted generation: `python main.py --stage keyframes --shot S03` or `python main.py --stage narration --shot S03`. Unchanged inputs can hit the cache; changed inputs may consume quota. `python main.py --stage motion --shot S03` is local and free of API calls.

## Evidence
`storyboard.json` and `schema/` define the shot contract. See `DESIGN.md`, `ARCHITECTURE.md`, `EXPERIMENTS.md`, `FAILURES.md`, `COSTS.md`, `ETHICS.md` and the JSONL logs. Tested rebuild: 159.32 seconds, 11/11 motion cache hits, 79.63-second timeline. Final video dimensions and media durations should be checked with ffprobe before publication.
