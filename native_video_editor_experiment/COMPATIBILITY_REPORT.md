# OpenShot compatibility report

## Installed build

The Windows x64 release reported OpenShot 4.1.1 through its console executable. Saved projects identify libopenshot 1.1.1. The installer matched the GitHub release SHA-256. The initial per-user installation rolled back when it tried to create the machine-wide OSP file association. The successful per-user retry disabled the optional file association, firewall rule and desktop shortcut. Projects can be opened from OpenShot or with its executable. [OpenShot 4.1.1 release](https://github.com/OpenShot/openshot-qt/releases/tag/v4.1.1)

Context7 resolved the OpenShot user guide but returned no matching pages for the Agent CLI or native text commands. Command syntax and capability decisions were checked against the official guide, the pinned 4.1.1 source and the installed executable. [Agent CLI](https://www.openshot.org/static/files/user-guide/agent_cli.html) · [OpenShot 4.1.1 source](https://github.com/OpenShot/openshot-qt/tree/v4.1.1/src/classes/agent)

## Phase 0

| Capability | Result | Evidence |
| --- | --- | --- |
| Native project creation and reopen | PASS | The installed CLI saved an empty .osp and then saved the two-image fixture as [minimum.osp](artifacts/minimum.osp). The OpenShot editor opened it with source images, WAV and native text in Project Files. [Actual editor timeline](artifacts/minimum-timeline.png) |
| Media import and still timing | PASS | The fixture has two 4.5-second image clips, one master WAV clip and two independently placed title pairs. Its headless export has 270 frames at 30 FPS. [Minimum export](artifacts/minimum.mp4) |
| Editable bilingual text and separate styles | PASS | The 4.1 native text system stores the words and style in the project as QtTextReader assets. German is 42 px and white, English is 32 px and warm beige. The first English text was edited directly in the editor. [Native text dialog](artifacts/minimum-caption-editor.png) · [Editor after the change](artifacts/minimum-caption-after.png) · [OpenShot text guide](https://www.openshot.org/files/user-guide/titles.html) |
| Compact translucent backgrounds | PASS | The adapter sizes the initial box width. OpenShot resizes box height as text wraps. The editor's Box Width control shrank the revised English caption from 996 px to 735 px with its text on one line. Both boxes have 76% opacity and rounded corners. The prior render's shared panel is represented by two fitted boxes so the titles can be edited separately. [Native text dialog](artifacts/minimum-caption-editor.png) · [Rendered caption](artifacts/minimum-rendered.png) |
| Named tracks and narration lock | PASS | The installed CLI listed existing layers. There is no track creation, rename or lock command in 4.1.1. The adapter keeps four layers from OpenShot's blank project and sets their native label and lock fields after saving. These fields were checked in an editor-saved blank project and in OpenShot's reopened project output. [Full native timeline image](artifacts/overthinking-timeline.png) |
| Windows CLI and offscreen export | PASS | On Windows use openshot-qt-cmd.exe --cli. Offscreen Qt without a font directory could not find Arial. QT_QPA_FONTDIR pointing to Windows Fonts exposed it to both the headless editor and its export worker. The resulting MP4 contains both text styles. [Minimum export](artifacts/minimum.mp4) · [Agent CLI Windows and export guide](https://www.openshot.org/static/files/user-guide/agent_cli.html) |
| Global styles | PASS | The CLI applied line spacing to every title on the English layer in one bulk edit and undid that edit. OpenShot documents Copy and Paste Text Style in the GUI. [Text & Titles](https://www.openshot.org/files/user-guide/titles.html) · [CLI acceptance log](artifacts/acceptance-cli.log) |

Native OpenShot owns all readers, text, previews, edit history, session save/reopen and MP4 rendering. The adapter maps frame timings, measures initial text widths, places the two languages, labels the existing tracks and verifies the narration source. The source code for the native text reader shows a fixed box width and height fitted to content. [Editor text implementation](https://github.com/OpenShot/openshot-qt/blob/v4.1.1/src/classes/direct_text.py) · [Text renderer](https://github.com/OpenShot/libopenshot/blob/v1.1.1/src/QtTextReader.cpp)

The primary candidate met the minimal gate. Evaluation continued with OpenShot. The fallback editors were outside the scope once OpenShot's native text and export were demonstrated.
