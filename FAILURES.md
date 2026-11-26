## F001 - Gemini TTS API compatibility

- Stage: Narration generation
- Model: gemini-3.8-flash-tts
- Error: 400 INVALID_ARGUMENT
- Details: Unknown field speechConfig.
- Observation: API authentication succeeded,
  but speech generation failed.
- Suspected cause: API endpoint compatibility.
- Attempted solution: Upgrade google-genai
  and explicitly select the v1beta endpoint.
- Status: Retesting.

## F002 - Missing Gemini environment configuration

- Stage: Production narration
- Error: Missing Gemini configuration in .env
- Cause: Incomplete environment configuration.
- Solution: Corrected the required Gemini variables.
- Result: S01 generated successfully.
- Planned duration: 5 seconds.
- Actual duration: 5.01 seconds.
- Status: Resolved.

## F003 - Gemini daily quota exhaustion

- Model: gemini-3.8-flash-tts
- Error: 429 RESOURCE_EXHAUSTED
- Daily free-tier limit: 10 requests
- Reported reset time: approximately 21 hours
- Impact: Production narration stopped at S06.
- Completed shots: S01-S05.
- Mitigation: Preserve generated audio and cached assets.
- Retry strategy: Fail immediately on quota errors.
- Alternative: Evaluate another TTS model.
- Status: In progress.

The project prioritizes a complete working baseline over repeated costly generation. Further improvements require time, quota and better cultural references.s