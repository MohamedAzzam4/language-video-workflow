"""Compile audio sample positions into one deterministic media schedule."""

import visual_assets as assets


def compile_timeline(ticket, alignment, selection, *, fps=30, width=1920, height=1080,
                     composition="auto", font_size=52, preferred_duration=10, highlight=False):
    if (type(fps) is not int or not 12 <= fps <= 60
            or any(type(n) is not int or n % 2 or not 320 <= n <= 3840 for n in (width, height))
            or not 16 <= font_size <= 90 or not 8 <= preferred_duration <= 12
            or composition not in ("auto", "cover", "contain", "blur")):
        raise ValueError("Invalid render configuration.")
    rate, samples = alignment["sample_rate"], alignment["samples"]

    def frame(sample):
        return (sample * fps + rate - 1) // rate

    def millis(sample):
        return (sample * 1000 + rate // 2) // rate

    captions = []
    total = frame(samples)
    previous = 0
    if len(ticket["segments"]) != len(alignment["segments"]):
        raise ValueError("Alignment does not cover the ticket.")
    for spoken, timed in zip(ticket["segments"], alignment["segments"]):
        ident = spoken["id"]
        start, end = timed["start_sample"], timed["end_sample"]
        if timed["id"] != ident or not previous <= start < end <= samples:
            raise ValueError(f"Segment {ident}: alignment interval is invalid.")
        words = []
        for word in timed["words"]:
            left, right = max(start, word["start_sample"]), min(end, word["end_sample"])
            if left < right:
                words.append(dict(text=word["text"], start_ms=millis(left), end_ms=millis(right),
                                  start_frame=frame(left), end_frame=frame(right)))
        captions.append(dict(segment=ident, speaker=spoken["speaker"], text=spoken["text"],
                             translation=spoken.get("translation"), start_ms=millis(start), end_ms=millis(end),
                             start_frame=frame(start), end_frame=frame(end), words=words,
                             warnings=timed.get("warnings", [])))
        previous = end
    mapping = {item["segment"]: item for item in captions}
    boundaries = [0, *(mapping[v["from_segment"]]["start_frame"] for v in ticket["visuals"][1:]), total]
    visuals, notes = [], []
    for index, visual in enumerate(ticket["visuals"]):
        start, end = boundaries[index:index + 2]
        frames = end - start
        ident = visual["id"]
        if frames < 1:
            raise ValueError(f"Visual {ident}: no frames at this FPS. Group its segment with an adjacent visual.")
        transition = visual["transition"]
        if (not index and transition == "crossfade") or frames < 2 * fps:
            transition = "cut"
        if index and selection[ident]["sha256"] == visuals[-1]["sha256"]:
            transition = "cut"
        if frames < 2 * fps:
            notes.append(f"{ident} is shorter than 2 seconds. Motion and transition were suppressed.")
        elif frames > (preferred_duration + 4) * fps:
            notes.append(f"{ident} lasts {frames / fps:.1f}s to preserve its semantic range.")
        visuals.append(dict(id=ident, image=selection[ident]["file"], sha256=selection[ident]["sha256"],
                            start_frame=start, end_frame=end, start_ms=(start * 1000 + fps // 2) // fps,
                            end_ms=(end * 1000 + fps // 2) // fps, focal_point=visual.get("focal_point", [0.5, 0.5]),
                            motion=visual["motion"] if frames >= 2 * fps else "static", transition=transition,
                            transition_frames=min(fps // 3, frames // 5) if transition != "cut" else 0))
    return dict(version=1, seed=ticket["seed"], fps=fps, width=width, height=height, duration_ms=millis(samples),
                frame_count=total, audio=dict(file="audio.wav", sha256=alignment["wav_sha256"],
                                              start_sample=0, end_sample=samples, sample_rate=rate),
                visual_track=visuals, caption_track=captions, composition=composition, font_size=font_size,
                highlight=highlight, preferred_image_seconds=preferred_duration, notes=notes)
