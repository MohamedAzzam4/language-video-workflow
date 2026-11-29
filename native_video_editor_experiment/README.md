# Native video editor experiment

The adapter converts a resolved lesson ticket and compiled timeline into a native OpenShot project. It reads the existing WAV and illustrations in place and checks their SHA-256 hashes. The timeline contains four tracks for narration, still illustrations, German text and English text. The native project owns any edits made after creation.

The experiment uses OpenShot 4.1.1 and the repository's existing Pillow dependency. Export runs in an offscreen OpenShot session. FFmpeg and FFprobe are used for verification.

## Reproduce on Windows

Run from the isolated worktree root. The original checkout must still contain the media. Change the two paths for another installation or checkout.

```powershell
$editor = "$env:LOCALAPPDATA/NativeVideoEditorExperiment/OpenShot/openshot-qt-cmd.exe"
$source = (Resolve-Path '../Language Videos Automation').Path
$experiment = 'native_video_editor_experiment'
$artifacts = "$experiment/artifacts"
$slide = "$source/slideshow_presentation_experiment"
$common = @('--style', "$slide/caption_style.json", '--source-root', $source,
            '--font-file', "$env:WINDIR/Fonts/arial.ttf")
New-Item -ItemType Directory -Force -Path $artifacts | Out-Null
python -m unittest native_video_editor_experiment.test_adapter
& $editor --version
```

Create and export the minimal compatibility fixture.

```powershell
python "$experiment/adapter.py" --openshot $editor create @common --ticket "$experiment/minimum.ticket.json" --timeline "$experiment/minimum.timeline.json" --project "$artifacts/minimum-rebuild.osp"
python "$experiment/adapter.py" --openshot $editor export --project "$artifacts/minimum-rebuild.osp" --master "$experiment/minimum.timeline.json" --video "$artifacts/minimum-rebuild.mp4"
```

Create the full lesson, apply the CLI acceptance edits to a separate copy, then export the saved copy.

```powershell
python "$experiment/adapter.py" --openshot $editor create @common --ticket "$slide/story_ticket.json" --timeline "$slide/compiled_timeline.json" --project "$artifacts/overthinking-rebuild.osp"
python "$experiment/acceptance_cli.py" $editor "$artifacts/overthinking-rebuild.osp" "$artifacts/overthinking-edit-rebuild.osp" "$slide/compiled_timeline.json"
python "$experiment/adapter.py" --openshot $editor export --project "$artifacts/overthinking-edit-rebuild.osp" --master "$slide/compiled_timeline.json" --video "$artifacts/overthinking-edit-rebuild.mp4"
```

Use the Nature fixtures with the same adapter. Omit the portrait and FPS flags for a 1920 × 1080 project at the compiled frame rate.

```powershell
python "$experiment/adapter.py" --openshot $editor create @common --ticket "$experiment/nature.ticket.json" --timeline "$experiment/nature.timeline.json" --project "$artifacts/nature-portrait-rebuild.osp" --portrait --fps 24
python "$experiment/adapter.py" --openshot $editor export --project "$artifacts/nature-portrait-rebuild.osp" --master "$experiment/nature.timeline.json" --video "$artifacts/nature-portrait-rebuild.mp4"
```

## Work with a saved project

Open the OSP through OpenShot's Open Project command or the CLI's session start with --project. The narration track is locked. To edit a translation in OpenShot, open the English text clip's Edit Style dialog. Adjust Box Width in the same dialog if the new line needs less or more space. If it wraps to a different number of lines, check the space above it and adjust the German clip's vertical position when needed. OpenShot's CLI can apply styles across one language track using edit bulk with a layer selector.

Run the adapter's export command with the current saved OSP and its original compiled timeline. The timeline is used to verify the narration hash and sample interval. The export reads the saved OSP, including later image, caption and timing edits. Create requires a fresh destination. Use a new name for a rebuild. Keep the source media at the referenced paths and keep each OSP with its accompanying OpenShot assets directory.

The original experiment's input files live under slideshow_presentation_experiment. The minimum fixture uses its first two captions and two original images with a nine-second in/out range on the same WAV. The 12-second Nature fixture uses two existing Nature illustrations and an excerpt of its existing German WAV. Four English translations were written for the fixture. The adapter reads both in the same input format. Rendered artifacts and native project copies are local under artifacts/.
