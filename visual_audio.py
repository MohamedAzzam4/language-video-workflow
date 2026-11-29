"""Keep narration intact and align the original transcript to the recording."""

import math
from pathlib import Path
import shutil
import subprocess
import tempfile
import wave

import lesson
import visual_assets as assets
import visual_story


ALIGNMENT_VERSION = 1
IMPORT_FORMATS = {".wav": "wav", ".mp3": "mp3", ".m4a": "mov", ".aac": "aac",
                  ".ogg": "ogg", ".flac": "flac", ".webm": "matroska"}


def aligned_segments(recording, ticket, samples, *, model="base"):
    try:
        import stable_whisper
    except ImportError as exc:
        raise ValueError('Install local alignment as described in README: stable-ts==2.19.1.') from exc
    try:
        segments = lesson.whisper_segments(stable_whisper, recording, visual_story.speech_story(ticket), model=model)
    except ValueError as exc:
        raise ValueError(f"{exc} Affected script range: {ticket['segments'][0]['id']}–{ticket['segments'][-1]['id']}.") from exc

    previous_end = 0
    output = []
    for original, segment in zip(ticket["segments"], segments):
        words = segment.words or []
        timings = []
        skipped = 0
        bad_words = []
        for word in words:
            if (not all(math.isfinite(value) for value in (word.start, word.end))
                    or word.end <= word.start or word.start < 0 or not word.word.strip()):
                skipped += 1
                bad_words.append(word.word.strip())
                continue
            start, end = round(word.start * lesson.RATE), min(samples, round(word.end * lesson.RATE))
            if end <= start:
                skipped += 1
                bad_words.append(word.word.strip())
                continue
            timings.append(dict(text=word.word.strip(), start_sample=start, end_sample=end))
        ident = original["id"]
        if not timings or skipped / max(1, len(words)) > 0.25:
            raise ValueError(f"Segment {ident} has insufficient alignment. Check its speech against the ticket.")
        start, end = timings[0]["start_sample"], timings[-1]["end_sample"]
        if start < previous_end - lesson.RATE // 10 or end <= max(previous_end, start):
            raise ValueError(f"Segment {ident} has an invalid or overlapping speech interval.")
        start = max(previous_end, start)
        probabilities = [word.probability for word in words if word.probability is not None]
        warnings = []
        if skipped:
            warnings.append(f"{skipped} words have no reliable time: {', '.join(bad_words)}.")
        if probabilities and sum(probabilities) / len(probabilities) < 0.45:
            warnings.append("Low mean word probability. Review this sentence against the audio.")
        if warnings:
            timings = []
        output.append(dict(id=ident, start_sample=start, end_sample=end, words=timings, warnings=warnings))
        previous_end = end
    return output


def prepare(ticket, folder, audio=None, *, demo=False, key=None, model=lesson.TTS_MODEL, routes=None, progress=print,
            alignment_model="base", keep_source=False):
    folder.mkdir(parents=True, exist_ok=True)
    story = visual_story.speech_story(ticket)
    target = folder / "audio.wav"
    origin = None
    progress("Audio import or generation")
    if audio is not None:
        audio = Path(audio)
        data = audio.read_bytes()
        suffix = audio.suffix.lower()
        if suffix not in IMPORT_FORMATS or not data:
            raise ValueError("Use a nonempty WAV, MP3, M4A, AAC, OGG, FLAC or WebM recording.")
        origin = audio if keep_source else folder / f"original-{assets.digest(data)[:24]}{suffix}"
        if not origin.is_file():
            with tempfile.NamedTemporaryFile(dir=folder, delete=False) as file:
                temporary = Path(file.name)
                file.write(data)
            temporary.replace(origin)
        signature = assets.digest(data)
    elif demo:
        signature = "demo-tone"
    else:
        if not key and routes is None and not any(folder.glob("speech-*.wav")):
            raise ValueError("Import audio or configure Gemini speech credentials.")
        origin, pcm = lesson.speech_track(story, folder, key, model, routes=routes)
        signature = assets.digest(pcm)
    identity = [ALIGNMENT_VERSION, signature, ticket["language"], ticket["segments"]]
    state = folder / "alignment.json"
    if state.is_file() and target.is_file():
        saved = assets.load(state)
        if (saved.get("identity") == identity
                and saved.get("wav_sha256") == assets.digest(target.read_bytes())):
            return saved
    with tempfile.TemporaryDirectory(dir=folder, prefix=".audio-") as directory:
        progress("Audio alignment")
        wav = Path(directory) / "audio.wav"
        analysis = Path(directory) / "align.wav"
        if demo and audio is None:
            pcm, intervals = lesson.demo_track(story["turns"])
            with wave.open(str(wav), "wb") as track:
                track.setparams((1, 2, lesson.RATE, 0, "NONE", "not compressed"))
                track.writeframes(pcm)
            samples = len(pcm) // 2
            alignment = [dict(id=s["id"], start_sample=start, end_sample=end, words=[], warnings=[])
                         for s, (start, end) in zip(ticket["segments"], intervals)]
        else:
            if audio is None or suffix == ".wav":
                shutil.copyfile(origin, wav)
            else:
                subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-protocol_whitelist", "file,pipe",
                                "-f", IMPORT_FORMATS[suffix], "-i", str(origin), "-vn", "-map", "0:a:0",
                                "-c:a", "pcm_s16le", str(wav)], check=True)
            subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-f", "wav", "-i", str(wav), "-vn", "-map", "0:a:0",
                            "-ac", "1", "-ar", str(lesson.RATE), "-c:a", "pcm_s16le", str(analysis)], check=True)
            samples = len(lesson.read_pcm(analysis.read_bytes())) // 2
            alignment = aligned_segments(analysis, ticket, samples, model=alignment_model)
        wav_sha256 = assets.digest(wav.read_bytes())
        wav.replace(target)
    result = dict(identity=identity, original=origin.name if origin else None, samples=samples,
                  sample_rate=lesson.RATE, wav_sha256=wav_sha256, segments=alignment)
    assets.dump(state, result)
    return result
