"""Visual story ticket validation and conversion to the shared speech interface."""

import json
from pathlib import Path

from jsonschema import Draft202012Validator

import lesson


HERE = Path(__file__).resolve().parent
SCHEMA = json.loads((HERE / "visual_story.schema.json").read_text(encoding="utf-8-sig"))
VALIDATOR = Draft202012Validator(SCHEMA)


def id_map(items, label):
    mapping = {item["id"]: index for index, item in enumerate(items)}
    if len(mapping) != len(items):
        raise ValueError(f"Duplicate {label} IDs.")
    return mapping


def validate(ticket):
    errors = list(VALIDATOR.iter_errors(ticket))
    if errors:
        error = errors[0]
        location = ".".join(map(str, error.absolute_path)) or "ticket"
        raise ValueError(f"{location}: {error.message}")
    if not lesson.clean_string(ticket["title"], 64):
        raise ValueError("Title must be printable text.")
    speakers = id_map(ticket["speakers"], "speaker")
    if len({speaker["voice_id"] for speaker in ticket["speakers"]}) != len(speakers):
        raise ValueError("Dialogue speakers must use distinct configured voices.")
    segments = id_map(ticket["segments"], "segment")
    for segment in ticket["segments"]:
        if segment["speaker"] not in speakers:
            raise ValueError(f"Segment {segment['id']} references unknown speaker {segment['speaker']}.")
        for field in ("text", "delivery", "translation"):
            if field in segment and (not segment[field].isprintable() or any(c in segment[field] for c in "<>")):
                raise ValueError(f"Segment {segment['id']} {field} must be plain printable text.")
    visuals = id_map(ticket["visuals"], "visual")
    cursor = 0
    for index, visual in enumerate(ticket["visuals"]):
        start = segments.get(visual["from_segment"])
        end = segments.get(visual["through_segment"])
        if start is None or end is None:
            raise ValueError(f"Visual {visual['id']} references an unknown segment.")
        if start != cursor or end < start:
            raise ValueError(f"Visual {visual['id']} must cover the next consecutive segment range.")
        cursor = end + 1
        if "reuse" in visual:
            if visuals.get(visual["reuse"], index) >= index:
                raise ValueError(f"Visual {visual['id']} must reuse an earlier visual ID.")
        elif not {"search_queries", "generation_prompt"} <= visual.keys():
            raise ValueError(f"Visual {visual['id']} needs search queries and a generation prompt.")
    if cursor != len(segments):
        raise ValueError("Visuals must cover every spoken segment.")


def speech_story(ticket):
    voices = {speaker["id"]: speaker["voice_id"] for speaker in ticket["speakers"]}
    return {
        "title": ticket["title"], "language": ticket["language"], "level": ticket["level"],
        "turns": [{**segment, "speaker": voices[segment["speaker"]]} for segment in ticket["segments"]],
    }
