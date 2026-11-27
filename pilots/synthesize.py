"""Generate explicitly imported, free local Piper speech for the pilots."""

import argparse
import json
from pathlib import Path
import wave

from piper import PiperVoice, SynthesisConfig


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ticket", type=Path)
    parser.add_argument("voice", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--length-scale", type=float, default=1)
    parser.add_argument("--speaker-id", type=int)
    args = parser.parse_args()
    ticket = json.loads(args.ticket.read_text(encoding="utf-8-sig"))
    voice = PiperVoice.load(args.voice)
    text = " ".join(segment["text"] for segment in ticket["segments"])
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(args.output), "wb") as audio:
        voice.synthesize_wav(text, audio, syn_config=SynthesisConfig(length_scale=args.length_scale,
                                                                     speaker_id=args.speaker_id))
    with wave.open(str(args.output), "rb") as audio:
        print(f"{args.output}: {audio.getnframes() / audio.getframerate():.3f}s")


if __name__ == "__main__":
    main()
