# Acceptance tests

The minimal GUI test was completed before the direction to use only the CLI. The full-project edit used the supported OpenShot CLI against a fresh copy of the saved OSP. The GUI-specific full-project results below remain BLOCKED under that direction. All tested editing operations used OpenShot's commands.

| Test | Full GUI | CLI | Evidence |
| --- | --- | --- | --- |
| A. Replace an illustration | BLOCKED | PASS | The first image was replaced with the already imported image from slot six. Every other image and all caption and narration clip metadata matched the baseline. |
| B. Reorder illustrations | BLOCKED | PASS | The second and third images swapped. The picture still covered the full duration and the other tracks matched the baseline. |
| C. Delete and cover a gap | BLOCKED | PASS | The fourth image was removed and its predecessor extended. The picture check found consecutive frame spans. |
| D. Insert an illustration | BLOCKED | PASS | The original phone image was inserted at 60.267 s for two seconds. A later one-frame adjustment left it at 60.300 s. Narration and caption metadata matched before and after the insertion. |
| E. Edit an English translation | BLOCKED | PASS | The first translation became “Your screen lights up. A friend just wrote: ‘Okay.’” The box narrowed from 996 to 735 px. The 62 px height, German style and narration were unchanged. The same operation passed in the minimal GUI project. |
| F. Change style | BLOCKED | PASS | The second English title was enlarged to 35 px, changed to #F5D7AC and moved left. One edit bulk changed line spacing across 61 English texts. One undo restored the prior style without changing German. |
| G. Adjust timing | BLOCKED | PASS | The first English caption moved four frames later. The inserted image boundary shifted one frame. The German and audio tracks matched the baseline. |
| H. Undo and redo | BLOCKED | PASS | Undo and redo restored the expected original and modified first English cue start and image coverage. |
| I. Save and reopen | BLOCKED | PASS | A new session read the saved montage and revised English words. The verified narration source survived OpenShot's EOF frame rounding. |
| J. Export edited project | BLOCKED | PASS | The native saved edit was the input to an offscreen H.264/AAC export. Decoded comparisons check the replacement image, revised text and unchanged narration. |

Read the [CLI acceptance log](artifacts/acceptance-cli.log) and [automated media verification](artifacts/verification.json) alongside the [full edited project](artifacts/overthinking-cli-edited.osp) and [full edited export](artifacts/overthinking-cli-edited.mp4).

The [minimal GUI edit](artifacts/minimum-gui.osp) preserves the independently editable English text and German caption. The [actual GUI text dialog](artifacts/minimum-caption-editor.png) shows the new words and width. The [minimal edited export](artifacts/minimum-gui.mp4) was rendered through the CLI from that GUI-saved OSP.
