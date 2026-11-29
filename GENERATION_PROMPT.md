# Generate an EasyLang Studio ticket

Provide this file and `MASTER_SCHEMA.json` to the authoring model. Supply the topic, learner level, spoken and translation languages, approximate length, recurring subjects and the visual direction. Use `studio_examples/nature.json` as a compact example.

Return one JSON object matching the schema. Use `easylang_master_v1` and stable lowercase identifiers. Each segment contains one speakable sentence or short thought and its matching translation. Use natural language appropriate for the level. Keep IDs and spoken text stable during translation or visual revisions.

Assign every segment to one consecutive scene range. For each scene write a human-readable description and an actual image generation prompt, or reference an earlier scene explicitly with `reuse`. For useful still illustrations, describe one clear subject or action, keep details readable, and leave room for the lower caption area. Use consistent character features, palette, light and illustration medium across scenes. Avoid embedded lettering, logos, watermarks and decorative text. Put shared direction in `style_guidance` and recurring-character descriptions in `character_guidance` when needed.

Supply publication title, description, tags, hashtags and pinned comment as editorial copy. Omit estimates of exact cue timing, file paths, executable commands, provider and voice settings, credentials, and output destinations. Studio calculates timings from audio and applies local settings. Target duration guides writing.

To migrate a bilingual `visual_story_v1` ticket, run `python studio_contract.py legacy.json metadata.json new.json` with reviewed metadata for `project_id`, `translation_language`, `style_guidance` and `publishing`. Translation text is required. The command retains segment and scene IDs, prompt text and earlier-scene reuse. Legacy delivery, voice, search, motion and transition fields stay in the original file. The new file uses stationary cuts. Unknown versions are rejected.
