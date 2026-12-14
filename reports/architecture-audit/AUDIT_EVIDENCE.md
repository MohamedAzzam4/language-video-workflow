# Audit evidence

Evidence was collected against `e22ad4d6c7e0218efef9a12a8065978217b8ad0b` on 30 November 2026. Audit scripts and generated media are in the isolated worktree's ignored `output/` directory. No project in the integration library was opened for writing.

## Inputs

| Contract | SHA-256 |
| --- | --- |
| BUSINESS_REQUIREMENTS.md | `77942fd9688ba7c1f7296d8603ddcc3ab69e0f34fb893495a659aa6fcaa3a52a` |
| UI_UX_REQUIREMENTS.md | `270ac0f9c9dbdd1eabae2571d4aa24980ca5f7c2fa8df97959d73a930527c6a9` |
| UI_UX_RESEARCH.md | `9c1530523b632cbfc9b2fceaeee5cf808fb5a39da25a7fc87dd846a35b64aa55` |
| CODEX_HANDOFF.md | `dbd0ec68dde8f2329750cd06debf01c4192b6cf1648c89c088458252a6ecb306` |

The implementation's original [guide](../studio-integration/README.md), [audit](../studio-integration/AUDIT.md), [acceptance record](../studio-integration/ACCEPTANCE.md), [media probe results](../studio-integration/MEDIA_EVIDENCE.json), and stored screenshots were examined. Native and fast outputs were re-probed against locally retained bytes. No claim of owner visual approval is made.

## Reproduced findings

| Finding | Isolated setup | Outcome |
| --- | --- | --- |
| F01 | Master examples with trailing LF in scene ID, escaped lone surrogate in publishing title, and multiline translation | Scene ID and surrogate accepted. Surrogate fails UTF-8 writing. Structurally valid multiline translation rejected by runtime. |
| F02 | Stub Gemini transport with incomplete status and two audio blocks | Final block returned, earlier block discarded. No TTS service call. |
| F03 | Temporary project, native mode requested, missing Master ticket, export method stubbed | Export method never invoked. Error records narration. |
| F04 | Copy of prior Nature OSP and all referenced media, modify `time.Points` on locked narration | `verify_native` accepts the modified file. No tampered rendering or owner GUI. |
| F05 | Real source WAV/conversion, deterministic alignment stub and edited alignment file | Outer hash check rejects the file, then an inner cache check reuses its timing; stub ran only for initial alignment. |
| F06 | Invalid project JSON in isolated library | Both list and boot fail. Failed initialization temporarily retains the SQLite handle. |
| F07 | Two Flask clients receive own views of same project and upload different proposals for same scene/context. First client confirms only scene ID. | Second client's prompt is recorded as the worker override. |
| F08 | Fake final fast output stage waits while a stop is recorded, then completes | Run shows completed with no recorded stop outcome. |

Run the local probe scripts from the audit worktree with `$env:PYTHONPATH = (Get-Location).Path`, then `py -3.13 output/audit_probes.py` and `py -3.13 output/audit_workflow_probes.py`. Observed output is retained in [probe evidence](evidence/probes.jsonl). These probes describe candidate behavior and will need inverted assertions when converted to corrective regression tests.

## Integration reruns

- `output/audit-browser.log` records an initial local ComfyUI startup timeout. A second isolated run with dynamic VRAM disabled completed the original Playwright harness. ComfyUI job `86fc4c2c-537c-4b57-b139-fe47be4b94e9` produced image SHA‑256 `00f8a96ccb6110add4297e15502c058c98d5d1bfcc883fb7a37e5ab072356c19`. The worker reports 126.50 seconds for the prompt. This is one observed cold run. Logs and screenshots are in `output/audit-browser-retry.log` and `output/audit-live-retry/browser-screens`. The harness substitutes its TTS provider.
- `output/audit-browser-stub.log` records a separate passing browser run with a controlled image adapter and real FFmpeg.
- `output/audit-native.log` records a headless native save, edited export and rebuild. The 1080 × 1920 output is 360 frames at 30 fps. The exported file's hash matches the earlier archived edited output.
- `output/audit-alignment.log` records fresh local alignment with the installed checkpoint and a real FFmpeg render from the Nature fixture. Narration was an existing recording.
- [Probe and hash output](evidence/media.txt) records dimensions, frame counts and exact paths for audit-generated clips. Candidate archive MP4s and OSPs remain in the integration worktree.

The test plan describes sequence, scope and remaining failure fixtures. These are candidate verification results. Elephant Goldfish independent document review is tracked in [review status](INDEPENDENT_REVIEW_STATUS.md), which states the gate once.

Package validation checked every relative link, 20 business requirements, 12 UX requirements, all 11 remediation tasks, the 43 named tests, eight probe records, and the audit ComfyUI image hash.
