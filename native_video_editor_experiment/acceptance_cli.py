"""Exercise the OpenShot editor commands against a separate overthinking project."""
import json
from math import isclose
from pathlib import Path
import sys

from adapter import batch, cli, command, opened, read_json, verify_narration


def check(condition, failure):
    if not condition:
        raise RuntimeError(failure)


def run(exe, original, edited, timeline):
    if edited.exists():
        raise FileExistsError(edited)

    with opened(exe, original) as session:
        def call(*args):
            return cli(exe, *args, session=session)

        def apply(*operations):
            return next(batch(exe, session, operations))

        def set_clip(clip, **values):
            return command("clip.set", id=clip["id"], values=values)

        def remove(clip):
            return command("clip.remove", id=clip["id"])

        def place(file_id, position, duration):
            return command("clip.add", file_id=file_id, layer=tracks["Illustrations"],
                           position=position, end=duration)

        def rows(track):
            return sorted((row for row in call("clip", "list") if row["layer"] == tracks[track]),
                          key=lambda row: row["position"])

        def text(clip):
            return call("text", "get", clip["id"])["style"]

        def locked_tracks():
            return {name: rows(name) for name in ("Narration", "Deutsch", "English")}

        def complete_picture():
            cursor = 0
            for row in rows("Illustrations"):
                check(isclose(row["position"], cursor, abs_tol=1e-7), "Picture gap or overlap")
                cursor += row["duration"]
            check(isclose(cursor, timeline["frame_count"] / fps, abs_tol=1e-7),
                  "Picture does not cover the project")

        project = call("project", "get")
        tracks = {row["label"]: row["number"] for row in project["layers"]}
        fps = project["fps"]["num"] / project["fps"]["den"]
        fixed = locked_tracks()
        rows_before = rows("Illustrations")[1:]
        first, second, third, fourth, fifth, sixth = rows("Illustrations")[:6]
        english = fixed["English"][0]
        german = fixed["Deutsch"][0]
        german_style = text(german)
        evidence = {}

        def record(name, detail):
            evidence[name] = detail
            print(f"{name} {detail}", flush=True)

        apply(remove(first), place(sixth["file_id"], first["position"], first["duration"]))
        replacements = rows("Illustrations")
        check(replacements[0]["file_id"] == sixth["file_id"]
              and replacements[1:] == rows_before, "Unexpected illustration changed")
        check(locked_tracks() == fixed, "Replacement moved speech or captions")
        record("A", "Replaced first timeline illustration using an existing imported file")

        apply(set_clip(third, position=second["position"]),
              set_clip(second, position=second["position"] + third["duration"]))
        check([row["id"] for row in rows("Illustrations")[1:3]] == [third["id"], second["id"]],
              "Reorder failed")
        check(locked_tracks() == fixed, "Reorder moved speech or captions")
        complete_picture()
        record("B", "Swapped illustrations two and three without ripple")

        apply(remove(fourth), set_clip(second, end=second["end"] + fourth["duration"]))
        check(all(row["id"] != fourth["id"] for row in rows("Illustrations")), "Delete failed")
        check(locked_tracks() == fixed, "Deletion moved speech or captions")
        complete_picture()
        record("C", "Removed illustration four and extended its predecessor")

        at = fifth["position"] + 2
        result = apply(command("clip.split", "split", id=fifth["id"], at=at),
                       command("clip.set", "right", id={"$ref": "split.right.id"},
                               values={"position": at + 2, "start": 4}),
                       place(first["file_id"], at, 2))
        inserted = result[-1]
        check(locked_tracks() == fixed, "Insertion moved speech or captions")
        complete_picture()
        record("D", f"Inserted the original phone image for two seconds at {at:.3f}s")

        old = text(english)
        line = "Your screen lights up. A friend just wrote: “Okay.”"
        apply(command("text.set", id=english["id"], text=line, width=735))
        changed = text(english)
        check(changed["text"] == line and changed["width"] == 735 and changed["height"] == old["height"]
              and text(german) == german_style and locked_tracks()["Narration"] == fixed["Narration"],
              "English edit changed the German caption, narration, or intended text layout")
        record("E", f"English text saved with width {old['width']} → 735 px and height {changed['height']} px")

        second_english = fixed["English"][1]
        apply(command("text.set", id=second_english["id"], font_size=35, color="#F5D7AC"),
              set_clip(second_english, location_x=-0.025))
        styled = text(second_english)
        check(styled["font_size"] == 35 and styled["color"].lower() == "#fff5d7ac", "Local style did not apply")
        selection = json.dumps({"layer": tracks["English"], "text": True})
        operations = json.dumps([command("text.set", line_spacing=1.1)])
        result = call("edit", "bulk", "--select", selection, "--json", operations)
        check(len(result) == len(fixed["English"]) and text(english)["line_spacing"] == 1.1
              and text(german) == german_style, "Bulk style did not stay on the English track")
        call("history", "undo")
        check(text(english)["line_spacing"] == old["line_spacing"], "Bulk style undo failed")
        record("F", f"Changed size/color/position and applied then undid one style batch across {len(result)} English titles")

        new_start = english["position"] + 4 / fps
        apply(set_clip(english, position=new_start), set_clip(fifth, end=2 + 1 / fps),
              set_clip(inserted, position=at + 1 / fps, start=1 / fps))
        check(isclose(rows("English")[0]["position"], new_start)
              and rows("Deutsch") == fixed["Deutsch"] and rows("Narration") == fixed["Narration"],
              "Independent timing edit affected master audio or German")
        complete_picture()
        record("G", "Shifted an illustration boundary by one frame and only the first English title by four")

        call("history", "undo")
        check(isclose(rows("English")[0]["position"], english["position"]), "Undo did not restore caption timing")
        call("history", "redo")
        check(isclose(rows("English")[0]["position"], new_start), "Redo did not restore edited timing")
        complete_picture()
        record("H", "Undid and redid the image and caption timing edit as one native transaction")

        def frame_rows(clips):
            return {
                row["id"]: (row["file_id"], row["layer"],
                            *(round(row[key] * fps) for key in ("position", "start", "end")))
                for row in clips
            }

        expected = frame_rows(call("clip", "list"))
        call("project", "save", edited)
    verify_narration(edited, timeline)
    with opened(exe, edited) as session:
        reloaded = frame_rows(cli(exe, "clip", "list", session=session))
        check(reloaded == expected and cli(exe, "text", "get", english["id"], session=session)["style"]["text"] == line,
              "Saved edits did not survive reopening")
    record("I", "Closed the session, reopened the project and compared the persisted montage and English text")
    return evidence


if __name__ == "__main__":
    exe, original, edited, master = (Path(argument).resolve() for argument in sys.argv[1:])
    print(json.dumps(run(exe, original, edited, read_json(master)), ensure_ascii=False))
