"""Voice questions: a recording (WhatsApp voice note, phone memo) turned into text on this computer with
faster-whisper (MIT), then read like typed text. Urdu speech comes out in Urdu script; the reader understands
English, Roman Urdu and common Urdu words for age, children, income and benefits."""

from __future__ import annotations


def transcribe(path: str, model: str = "small") -> str:
    try:
        from faster_whisper import WhisperModel
    except ImportError as e:
        raise SystemExit("voice needs faster-whisper: pip install faster-whisper") from e
    segs, _ = WhisperModel(model, compute_type="int8").transcribe(path, vad_filter=True)
    return " ".join(s.text.strip() for s in segs).strip()
