"""Stage B engine (D42): speech recognition with faster-whisper ("base", int8, CPU, greedy decoding).

Imported only when `VERICLAIM_ASR=whisper`, so the rest of the project never needs the library. The model is
downloaded once by faster-whisper into its local cache; after that no network is used. Decoding is greedy
(`beam_size=1`, temperature 0), so the same audio gives the same text on the same machine.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

MODEL_SIZE = "base"
COMPUTE_TYPE = "int8"
LANGUAGE = "en"  # the synthetic statements are English; set to None for automatic detection


@lru_cache(maxsize=1)
def _model():
    from faster_whisper import WhisperModel
    return WhisperModel(MODEL_SIZE, device="cpu", compute_type=COMPUTE_TYPE)


def whisper_transcriber(path: Path) -> str:
    """The text Whisper hears in an audio file."""
    segments, _info = _model().transcribe(str(path), language=LANGUAGE, beam_size=1, temperature=0.0,
                                          condition_on_previous_text=False)
    return " ".join(segment.text.strip() for segment in segments).strip()


whisper_transcriber.engine = f"whisper-{MODEL_SIZE}-{COMPUTE_TYPE}"  # type: ignore[attr-defined]
