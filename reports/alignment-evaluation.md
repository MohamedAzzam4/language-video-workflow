# German speech alignment evaluation

The stress fixture uses free local Piper Thorsten speech. A separately synthesized segment supplies the approximate first and last audible sample using a 550/32768 amplitude threshold, followed by a known inserted pause. This reference measures speech boundaries, not individual words. The fixture includes a short utterance, repeated phrases, a pause of at least 1.55 s, rate variation, a long German sentence, umlauts, ß, a compound and a spoken number.

| Segment | Whisper start / end | Reference start / end | Start / end error |
|---|---|---|---|
| s01 | 160 / 440 ms | 176 / 432 ms | −16 / +8 ms |
| s02 | 1,180 / 3,280 ms | 1,205 / 3,289 ms | −25 / −9 ms |
| s03 | 5,220 / 9,520 ms | 5,266 / 9,687 ms | −46 / −167 ms |
| s04 | 10,440 / 13,700 ms | 10,443 / 13,689 ms | −3 / +11 ms |
| s05 | 14,440 / 15,140 ms | 14,436 / 15,137 ms | +4 / +3 ms |

The short “Ja” was flagged for low mean word probability and had no word highlight. The longest sentence ends 167 ms before the approximate reference. The original text stays visible in a sentence-level cue even when highlighting is disabled. Two of 18 editorial pilot segments and 12 of 72 forest segments were flagged for unreliable words. Shopping and nature had no warnings. This is evidence from synthetic human-like speech and a small boundary probe. Live Gemini deliveries, human recordings with background noise, and universal word-level accuracy were outside this evaluation.

A second pass substituted a sentence absent from the recording at s03. The aligner flagged s03 for missing timing and low probability and flagged the neighboring s04 for a missing word. This makes the affected area visible for review.
