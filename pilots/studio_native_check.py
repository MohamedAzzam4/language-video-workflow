"""Verify a saved native edit exports as-is, then build a distinct editable revision."""

import argparse
from pathlib import Path
from time import monotonic, sleep

from native_video_editor_experiment import adapter
from pilots.studio_integration import seed
from studio_production import Projects
from studio_media import file_hash
from visual_assets import load


def wait(projects, ident):
    deadline = monotonic() + 300
    while ident in projects.jobs and monotonic() < deadline:
        sleep(0.25)
    folder, state = projects.get(ident)
    assert state["status"] == "completed", state.get("error")
    return folder, state


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--openshot", type=Path, required=True)
    args = parser.parse_args()
    projects = Projects(args.root, openshot=args.openshot)
    try:
        ident = seed(projects, args.source, "nature", ["native"])
        projects.start(ident)
        folder, state = wait(projects, ident)
        osp = folder / state["results"]["native"]["file"]
        master = load(osp.parent / "timeline.json")
        before = file_hash(osp)
        edited = "This caption was saved directly in OpenShot."
        with adapter.opened(args.openshot, osp) as session:
            native = adapter.cli(args.openshot, "project", "get", session=session)
            target = next(layer["number"] for layer in native["layers"] if layer["label"] == "en-US")
            clips = adapter.cli(args.openshot, "clip", "list", session=session)
            first = min((row for row in clips if row["layer"] == target), key=lambda row: row["position"])
            list(adapter.batch(args.openshot, session, [
                adapter.command("text.set", id=first["id"], text=edited, width=880)]))
            adapter.cli(args.openshot, "project", "save", osp, "--overwrite", session=session)
        adapter.verify_narration(osp, master)
        after = file_hash(osp)
        assert after != before
        projects.start(ident, "native_export")
        _, state = wait(projects, ident)
        assert state["results"]["native_export"]["input"] == file_hash(osp) == after
        assert state["results"]["native"]["file"] == osp.relative_to(folder).as_posix()
        projects.start(ident, "rebuild")
        _, state = wait(projects, ident)
        assert state["results"]["native"]["file"] != osp.relative_to(folder).as_posix()
        assert file_hash(osp) == after
        assert state["audio"]["sha256"] == master["audio"]["sha256"]
        print((folder / state["results"]["native_export"]["file"]).as_posix())
        print(osp.as_posix())
    finally:
        projects.close()


if __name__ == "__main__":
    main()
