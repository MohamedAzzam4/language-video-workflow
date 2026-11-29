"""Seed fixture projects from the existing experiment checkout and run Studio production."""

import argparse
import json
from pathlib import Path
import tempfile
import wave

from slideshow_presentation_experiment.render import apply_alignment_review
from studio_contract import ROOT, read
import studio_media as media
from studio_production import Projects
from visual_assets import dump, load


def seed(projects, source, name, outputs, *, review=False, fresh_alignment=False):
    text = (ROOT / f"studio_examples/{name}.json").read_text(encoding="utf-8")
    ticket = read(text)
    ident = projects.create(text, outputs, portrait=name == "nature", review=review)
    folder, state = projects.get(ident)
    if name == "overthinking":
        original = source / "slideshow_presentation_experiment/narration.wav"
        alignment = load(source / "output/slideshow-presentation/alignment.json")
        apply_alignment_review(alignment)
        images = load(source / "slideshow_presentation_experiment/compiled_timeline.json")["visual_track"]
    else:
        original = source / "output/final-pilots/nature/audio.wav"
        alignment = load(source / "output/final-pilots/nature/alignment.json")
        images = load(ROOT / "native_video_editor_experiment/nature.timeline.json")["visual_track"]
        # The archived native acceptance fixture used the first twelve seconds of the recording.
        with tempfile.TemporaryDirectory() as directory:
            excerpt = Path(directory) / "excerpt.wav"
            with wave.open(str(original), "rb") as audio, wave.open(str(excerpt), "wb") as output:
                assert media.file_hash(original) == alignment["wav_sha256"]
                alignment["samples"] = 12 * alignment["sample_rate"]
                output.setparams(audio.getparams())
                output.writeframes(audio.readframes(12 * audio.getframerate()))
            original_bytes = excerpt.read_bytes()
        alignment["segments"] = alignment["segments"][:len(ticket["segments"])]
        alignment["source_parent_sha256"] = alignment["wav_sha256"]
        alignment["wav_sha256"] = media.digest(original_bytes)
    if name == "overthinking":
        original_bytes = original.read_bytes()
        assert media.digest(original_bytes) == alignment["wav_sha256"]
    projects.import_audio(folder, state, original_bytes, ".wav")
    if not fresh_alignment:
        alignment["original"] = state["audio"]["file"]
        alignment["source"] = "Archived real alignment from the source experiment"
        media.atomic_bytes(folder / "audio.wav", original_bytes)
        dump(folder / "alignment.json", alignment)
        key = media.identity([state["audio"]["sha256"], ticket["language"],
                              [(s["id"], s["text"]) for s in ticket["segments"]]])
        state["alignment"] = dict(input=key, data=media.record(folder, folder / "alignment.json"),
                                  wav=media.record(folder, folder / "audio.wav"))
    for scene in images:
        path = source / scene["image"]
        assert media.file_hash(path) == scene["sha256"], path
        projects.select(folder, state, scene["id"], media.save_image(
            folder, path.read_bytes(), source="experiment", original_name=path.name))
    return ident


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--openshot", type=Path)
    parser.add_argument("--name", choices=("overthinking", "nature"), required=True)
    parser.add_argument("--outputs", nargs="+", choices=("fast", "native"), required=True)
    parser.add_argument("--review", action="store_true")
    parser.add_argument("--fresh-alignment", action="store_true")
    args = parser.parse_args()
    projects = Projects(args.root, openshot=args.openshot)
    try:
        ident = seed(projects, args.source, args.name, args.outputs, review=args.review,
                     fresh_alignment=args.fresh_alignment)
        print(ident, flush=True)
        projects.start(ident)
    finally:
        projects.close()
    folder, state = projects.get(ident)
    print(json.dumps({key: state[key] for key in ("status", "results", "error")}, ensure_ascii=False))
    print(folder)
    if state["status"] not in {"completed", "waiting_for_review"}:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
