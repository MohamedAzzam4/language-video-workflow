"""Portable external image review interchange."""

from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from jsonschema import Draft202012Validator

from studio_contract import ROOT
from studio_media import identity, valid
from visual_assets import load

SCHEMA = ROOT / "REVIEW_SCHEMA.json"
INSTRUCTIONS = """Review each illustration against its lesson excerpt and shared style.
Suggest a replacement image-generation prompt only where a scene needs improvement.
Return JSON matching REVIEW_SCHEMA.json. Copy the review ID, scene ID and image hash
exactly. Do not suggest changes to the narration, timing, translation or other scenes.
"""


def context(projects, folder, state, ticket):
    segments = {row["id"]: index for index, row in enumerate(ticket["segments"])}
    scenes = []
    for scene in ticket["visuals"]:
        asset = projects.selected(state, scene["id"])
        if not valid(folder, asset):
            raise ValueError(f"Scene {scene['id']} has no valid image.")
        left, right = (segments[scene[key]] for key in ("from_segment", "through_segment"))
        excerpt = ticket["segments"][left:right + 1]
        scenes.append(dict(scene_id=scene["id"], image_sha256=asset["sha256"], description=scene["description"],
                           prompt=asset.get("prompt") or scene.get("generation_prompt"),
                           narration=[row["text"] for row in excerpt],
                           translation=[state["translations"].get(row["id"], row["translation"]) for row in excerpt],
                           image=f"images/{scene['id']}{Path(asset['file']).suffix}"))
    payload = dict(title=ticket["title"], language=ticket["language"], translation_language=ticket["translation_language"],
                   level=ticket["level"], style=ticket["style_guidance"], characters=ticket.get("character_guidance"),
                   scenes=scenes)
    return {"review_id": identity([state["id"], payload]), **payload}


def package(projects, folder, state, ticket):
    snapshot = context(projects, folder, state, ticket)
    import json
    buffer = BytesIO()
    with ZipFile(buffer, "w", ZIP_DEFLATED) as archive:
        archive.writestr("review.json", json.dumps(snapshot, indent=2, ensure_ascii=False))
        archive.writestr("REVIEW_SCHEMA.json", SCHEMA.read_bytes())
        archive.writestr("REVIEW_INSTRUCTIONS.txt", INSTRUCTIONS)
        for scene in snapshot["scenes"]:
            asset = projects.selected(state, scene["scene_id"])
            archive.write(folder / asset["file"], scene["image"])
    buffer.seek(0)
    return buffer


def corrections(projects, folder, state, ticket, proposal):
    error = next(Draft202012Validator(load(SCHEMA)).iter_errors(proposal), None)
    if error:
        raise ValueError(f"Invalid review correction: {error.json_path}. Check the review schema.")
    snapshot = context(projects, folder, state, ticket)
    if snapshot["review_id"] != proposal["review_id"]:
        raise ValueError("This review is stale. Export a fresh review package for the current illustrations.")
    current = {scene["scene_id"]: scene["image_sha256"] for scene in snapshot["scenes"]}
    updates = {}
    for row in proposal["corrections"]:
        ident = row["scene_id"]
        if ident in updates or current.get(ident) != row["image_sha256"] or not row["prompt"].strip():
            raise ValueError(f"Invalid review scene {ident}: duplicate, unknown or stale.")
        if ident in state["jobs"]:
            raise ValueError(f"Scene {ident} still has a ComfyUI job to reconcile.")
        updates[ident] = row["prompt"]
    return updates
