"""Make a deliberate German alignment stress fixture or compare its reference boundaries."""

import argparse
from pathlib import Path
import sys
import wave

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import visual_assets as assets


LINES = [
    ("Ja.", 1.05, 0.24),
    ("Ich warte noch. Ich warte noch.", 1.17, 1.55),
    ("Der große Einkaufswagen steht draußen, und ich möchte zwölf Äpfel für meine Großmutter kaufen.", 0.96, 0.18),
    ("Auf dem Zettel steht zum Beispiel: zwei Packungen Milch.", 1.31, 0.38),
    ("Ich warte noch.", 1.0, 0.25),
]


def create(output, model):
    from piper import PiperVoice, SynthesisConfig
    import numpy as np

    voice = PiperVoice.load(model)
    output.mkdir(parents=True, exist_ok=True)
    ticket = assets.load(Path(__file__).with_name("shopping.json"))
    ticket["segments"] = []
    rate = voice.config.sample_rate
    cursor = 0
    references = {}
    with wave.open(str(output / "fixture.wav"), "wb") as wav:
        wav.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        for index, (line, tempo, pause) in enumerate(LINES, 1):
            ident = f"s{index:02}"
            ticket["segments"].append(dict(id=ident, speaker="narrator", text=line, delivery="Speak the script clearly."))
            chunks = list(voice.synthesize(line, syn_config=SynthesisConfig(length_scale=tempo)))
            signal = np.concatenate([chunk.audio_int16_array for chunk in chunks])
            audible = np.flatnonzero(np.abs(signal.astype(np.int32)) >= 550)
            references[ident] = dict(start_ms=round(1000 * (cursor + int(audible[0])) / rate),
                                     end_ms=round(1000 * (cursor + int(audible[-1])) / rate), pause_seconds=pause)
            wav.writeframes(signal.astype("<i2").tobytes())
            silence = round(rate * pause)
            wav.writeframes(bytes(2 * silence))
            cursor += len(signal) + silence
    ticket["title"] = "Deutscher Hörtest mit Pausen und Wiederholungen"
    ticket["visuals"] = [{**ticket["visuals"][0], "through_segment": ticket["segments"][-1]["id"]}]
    assets.dump(output / "ticket.json", ticket)
    assets.dump(output / "reference.json", references)


def compare(output, alignment):
    reference = assets.load(output / "reference.json")
    aligned = assets.load(alignment)
    rate = aligned["sample_rate"]
    rows = []
    for segment in aligned["segments"]:
        ident = segment["id"]
        start = round(segment["start_sample"] * 1000 / rate)
        end = round(segment["end_sample"] * 1000 / rate)
        expected = reference[ident]
        rows.append(dict(id=ident, actual_start_ms=start, actual_end_ms=end, reference=expected,
                         start_error_ms=start - expected["start_ms"], end_error_ms=end - expected["end_ms"],
                         timed_words=len(segment["words"]), warnings=segment["warnings"]))
    assets.dump(output / "comparison.json", rows)
    for row in rows:
        print(row)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--voice", type=Path)
    modes.add_argument("--alignment", type=Path)
    args = parser.parse_args()
    if args.voice:
        create(args.output, args.voice)
    else:
        compare(args.output, args.alignment)


if __name__ == "__main__":
    main()
