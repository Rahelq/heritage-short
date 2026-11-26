## EXP-002: Native Amharic prompting

Hypothesis:
Explicit native-language instructions improve
Amharic pronunciation and naturalness.

Change:
Added instructions for Ethiopian pronunciation,
natural rhythm and authentic intonation.

Result:
Pronunciation improved compared to the baseline,
but the voice sounded too masculine.

## EXP-003: Feminine voice direction

Hypothesis:
A slightly feminine and youthful voice direction
improves emotional suitability.

Change:
Added instructions for a soft, warm, adult female
voice with natural pitch and subtle emotion.

Result:
The generated voice was acceptable for the film.

Decision:
Use the improved prompt for full narration.

## EXP-009: Cross-model voice consistency

Hypothesis:
Using the same voice preset and prompt across
two Gemini TTS models will maintain a consistent
narrator.

Observation:
- S01-S02: Consistent and satisfactory.
- S03-S05: Minor voice variation.
- S06-S11: Noticeably younger, childlike voice.

Result:
The original hypothesis was not supported.
The two models interpreted voice direction
differently.

Mitigation:
Replace youthful voice instructions with
explicit adult voice characteristics.

Status: Testing.

### Follow-up result

The revised adult female voice instructions
produced acceptable narration for S06.

Decision:
Retain S01-S05 and apply the revised voice
instructions to S06-S11.

The revised configuration was accepted for
continued production, although exact voice
consistency across models is not guaranteed.


## EXP-011: Cultural specificity in music prompting

Hypothesis:
Using specific Ethiopian musical scales such as
Tizita, Bati and Anchihoye would improve the
cultural authenticity of the generated soundtrack.

Method:
Three additional soundtracks were generated using
culturally specific prompts with ACE-Step 1.5 Turbo.

Result:
The additional candidates did not improve the overall
listening experience. Candidate 2 from the original
experiment remained the preferred soundtrack.

Final decision:
Candidate 2 was selected with a score of 16/20.
It provides good audio quality, emotional depth,
a gentle atmosphere and suitable accompaniment
for the Amharic narration.

Limitation:
Although the soundtrack is only moderately
Ethiopian in character, it supports the emotional
storytelling effectively.

## EXP-012: Audio balance and musical introduction

Hypothesis:
A short musical introduction and less aggressive
audio ducking will improve emotional engagement
and make the soundtrack more audible.

Baseline observation:
The narration started immediately, and the
background music was barely audible.

Changes:
- Added a three-second musical introduction.
- Increased music volume from 0.20 to 0.50.
- Reduced ducking ratio from 6:1 to 2:1.
- Increased ducking threshold from 0.025 to 0.08.
- Preserved narration and subtitle synchronization.
- Added smoother music transitions.

Result:
The revised audio mix was reviewed and accepted.
The three-second musical introduction improved
the opening, while the increased music volume
and reduced ducking produced a more satisfying
balance between narration and soundtrack.

Status: Successful.

Decision:
Retain the revised audio configuration for
final film production.

## EXP-013: Cultural specificity in visual generation

Hypothesis:
Detailed Gondar clothing and rural Ethiopian
environment descriptions would improve the
cultural accuracy of character references.

Result:
The revised character references did not fully
meet the desired level of cultural authenticity.

Decision:
Retain the existing references to conserve API
quota and use detailed scene-specific cultural
instructions during keyframe generation.

Limitation:
AI-generated Ethiopian clothing, character
appearance and rural environments may not
accurately represent all traditional details.

## Motion generation strategy

FFmpeg-based pan and zoom animation was selected
instead of computationally expensive generative
video models.

The approach preserves the generated characters
and cultural environments while providing gentle
cinematic camera movement.

Scene durations are derived from the actual
narration timeline to maintain synchronization.

Motion clips are cached using the source image
hash and animation parameters, enabling selective
regeneration without additional AI API calls.

Limitation:
The approach provides camera motion rather than
independent character or environmental movement.

## EXP-014: Pipeline caching and reproducibility

Hypothesis:
Caching motion clips based on source image hashes
and animation parameters will eliminate unnecessary
motion regeneration during repeated builds.

Method:
Execute the complete production build using existing
approved visual and audio assets. Then request
individual motion generation for S03.

Results:
- Storyboard validation: Passed
- Required assets verification: Passed
- Motion cache hits: 11 out of 11
- Complete motion stage: 0.27 seconds
- Individual cached S03 request: 0.22 seconds
- Total pipeline build: 159.32 seconds
- Final film duration: 79.63 seconds
- Both video versions generated successfully

Conclusion:
The pipeline successfully reused cached motion
clips and rebuilt both films without additional
AI generation requests.

Limitation:
Selective regeneration after an actual input
change requires a separate verification test.

## EXP-015: Selective regeneration and automated testing

Hypothesis:
Changing a single shot prompt should invalidate only
the corresponding keyframe cache entry.

Method:
Automated tests using simulated Cloudflare responses,
temporary reference images and isolated cache storage.

Results:
- All 15 automated tests passed.
- Test execution time: 0.90 seconds.
- Unchanged prompts reused cached images.
- Changing one prompt triggered only one additional
  simulated generation request.
- Production assets and timeline validation passed.
- Both final video files were verified.

Conclusion:
The selective keyframe regeneration logic works
under controlled test conditions.

Limitation:
The test simulated Cloudflare responses rather than
making live API requests.