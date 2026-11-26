# Architecture

`storyboard.json` is the validated shot contract: shot ID, duration, narration, subtitle, image prompt and motion prompt, with music and visual style metadata. JSON Schema and semantic checks enforce shot IDs, planned duration and closing disclosure. Planned duration is 88 seconds; actual narration determines the final timeline.

| Stage | Implementation | Input → output |
|---|---|---|
| Keyframes | Cloudflare FLUX.2 Klein 4B | Shot prompts, scene details, reference images → PNGs |
| Narration | Gemini TTS | Amharic shot text, voice prompt and model → WAVs |
| Music generation | ACE-Step 1.5 Turbo, Kaggle | Prompt, seed and generation parameters → candidate WAVs and JSONL |
| Radio cut | FFmpeg / Python | WAVs, subtitles → timeline JSON, SRT, padded narration, MP4 |
| Mixing | FFmpeg | Selected score and narration → ducked mixed WAV |
| Motion | FFmpeg Ken Burns | PNGs and timeline → individual clips |
| Assembly | Pillow / FFmpeg | Clips, cards, SRT and audio → horizontal and vertical MP4s |

The radio cut adds 3 seconds of introduction, approximately 0.45 seconds after each narration, and a 3-second ending. Motion duration uses frame-rounded timeline boundaries at 24 fps. Assembly preserves the full horizontal composition in the vertical canvas rather than cropping important subjects.

## Caching
Narration cache includes model, voice, text and prompt. Keyframe cache includes model, prompt, dimensions, seed and reference hashes. Motion cache includes image hash, duration, frame count, motion and version. Unchanged motion was reused for all 11 shots in the tested build. A changed AI prompt invalidation demonstration remains to be recorded. The default build reuses existing approved AI assets; it is not a clean-clone generation pipeline without asset provisioning.

## Failure handling
Narration uses bounded retry logic; quota errors require stopping or a deliberate alternative model. Keyframe generation stops on error rather than blindly retrying. Successful assets persist in cache. FFmpeg commands fail fast via subprocess check=True. Orchestration logs stage success/failure. Some earlier manual calls and failed operations were not captured in the main JSONL; separate music logs and failure notes supplement it. Credentials are loaded from `.env`.
