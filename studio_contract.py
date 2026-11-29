"""Validate portable production tickets and adapt them to existing pipeline inputs."""

import json
from pathlib import Path

from jsonschema import Draft202012Validator

import lesson
import visual_story

ROOT = Path(__file__).resolve().parent
SCHEMA = ROOT / "MASTER_SCHEMA.json"
LIMIT = 512 * 1024


def read(text):
    if len(text.encode("utf-8")) > LIMIT:
        raise ValueError("Ticket exceeds 512 KiB.")

    def object_pairs(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"Duplicate JSON field {key}.")
            result[key] = value
        return result

    def invalid_number(value):
        raise ValueError(f"Invalid JSON number {value}.")

    ticket = json.loads(text.removeprefix("\ufeff"), object_pairs_hook=object_pairs, parse_constant=invalid_number)
    validate(ticket)
    return ticket


def validate(ticket):
    if not isinstance(ticket, dict) or ticket.get("schema_version") != "easylang_master_v1":
        raise ValueError("schema_version: expected easylang_master_v1. Migrate older tickets explicitly.")
    validator = Draft202012Validator(json.loads(SCHEMA.read_text(encoding="utf-8")))
    error = next(validator.iter_errors(ticket), None)
    if error:
        path = ".".join(map(str, error.absolute_path)) or "ticket"
        raise ValueError(f"{path}: {error.message[:240]}")

    speakers = visual_story.id_map(ticket["speakers"], "speakers")
    for index, segment in enumerate(ticket["segments"]):
        if segment["speaker"] not in speakers:
            raise ValueError(f"segments.{index}.speaker: unknown speaker {segment['speaker']}.")
        for field in ("text", "translation"):
            if not lesson.clean_string(segment[field], 220):
                raise ValueError(f"segments.{index}.{field}: use plain printable text.")

    segments = visual_story.id_map(ticket["segments"], "segments")
    visuals = visual_story.id_map(ticket["visuals"], "visuals")
    cursor = 0
    for index, scene in enumerate(ticket["visuals"]):
        left, right = (segments.get(scene[key], -1) for key in ("from_segment", "through_segment"))
        if left != cursor or right < left:
            raise ValueError(f"visuals.{index}: segment references must cover the next consecutive range.")
        if "reuse" in scene and visuals.get(scene["reuse"], index) >= index:
            raise ValueError(f"visuals.{index}.reuse: select an earlier scene.")
        cursor = right + 1
    if cursor != len(segments):
        raise ValueError("visuals: every segment needs an illustration.")
    if sum(len(segment["text"]) for segment in ticket["segments"]) > 12000:
        raise ValueError("segments: the single-request narration limit is 12,000 characters.")


def runtime(ticket, translations, voices, delivery):
    if len(voices) < len(ticket["speakers"]):
        raise ValueError("Configure a voice for each speaker in Studio startup settings.")
    return {
        **ticket, "seed": ticket.get("seed", 42),
        "speakers": [{**speaker, "voice_id": voice} for speaker, voice in zip(ticket["speakers"], voices)],
        "segments": [{**row, "delivery": delivery, "translation": translations.get(row["id"], row["translation"])}
                     for row in ticket["segments"]],
        "visuals": [{**scene, "motion": "static", "transition": "cut"} for scene in ticket["visuals"]],
    }


def migrate_visual_story(legacy, *, project_id, translation_language, style_guidance, publishing):
    visual_story.validate(legacy)
    result = {key: legacy[key] for key in (
        "title", "language", "level", "content_type", "target_duration_minutes", "visual_style", "seed",
    )}
    result.update(schema_version="easylang_master_v1", project_id=project_id,
                  translation_language=translation_language, style_guidance=style_guidance, publishing=publishing,
                  speakers=[{"id": row["id"]} for row in legacy["speakers"]],
                  segments=[{key: value for key, value in row.items() if key != "delivery"}
                            for row in legacy["segments"]],
                  visuals=[{key: value for key, value in row.items()
                            if key in {"id", "from_segment", "through_segment", "description", "generation_prompt", "reuse"}}
                           for row in legacy["visuals"]])
    validate(result)
    return result


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Write a new Master JSON file from a visual_story_v1 ticket.")
    parser.add_argument("legacy", type=Path)
    parser.add_argument("metadata", type=Path, help="JSON with project_id, translation_language, style_guidance and publishing")
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    migrated = migrate_visual_story(json.loads(args.legacy.read_text(encoding="utf-8-sig")),
                                    **json.loads(args.metadata.read_text(encoding="utf-8-sig")))
    with args.destination.open("x", encoding="utf-8") as stream:
        json.dump(migrated, stream, ensure_ascii=False, indent=2)
