import os
import threading
from pathlib import Path

import numpy as np

SAMPLE_RATE = 16000
MIN_NEW_SECONDS = 3

_model = None
_model_lock = threading.Lock()


class Transcript:
    def __init__(self):
        self.text = ""
        self.samples_done = 0
        self._lock = threading.Lock()

    def read(self) -> str:
        with self._lock:
            return self.text

    def add_words(self, words: list[str], samples_done: int) -> None:
        with self._lock:
            extra = "".join(words).strip()
            if extra:
                self.text = f"{self.text} {extra}".strip()
            self.samples_done = samples_done


def model_name() -> str:
    return os.environ.get("STT_MODEL", "base").strip() or "base"


def _model_dir() -> Path:
    configured = os.environ.get("STT_CACHE", "").strip()
    path = Path(configured) if configured else Path(__file__).resolve().parent.parent / "data" / "models"
    path.mkdir(parents=True, exist_ok=True)
    return path


def get_model():
    global _model
    with _model_lock:
        if _model is None:
            from faster_whisper import WhisperModel

            _model = WhisperModel(
                model_name(),
                device="cpu",
                compute_type="int8",
                download_root=str(_model_dir()),
            )
        return _model


def load_mono_16k(path: Path) -> np.ndarray:
    import av

    container = av.open(str(path))
    try:
        stream = next((item for item in container.streams if item.type == "audio"), None)
        if stream is None:
            return np.zeros(0, dtype=np.float32)
        resampler = av.AudioResampler(format="flt", layout="mono", rate=SAMPLE_RATE)
        pieces = []
        for frame in container.decode(stream):
            pieces.extend(_samples(resampler.resample(frame)))
        pieces.extend(_samples(resampler.resample(None)))
    finally:
        container.close()
    if not pieces:
        return np.zeros(0, dtype=np.float32)
    return np.concatenate(pieces).astype(np.float32)


def extend_transcript(transcript: Transcript, audio: np.ndarray) -> str:
    with transcript._lock:
        start = transcript.samples_done
        current = transcript.text
    new_samples = len(audio) - start
    if new_samples < SAMPLE_RATE * MIN_NEW_SECONDS:
        return current
    overlap = SAMPLE_RATE
    slice_from = max(0, start - overlap)
    piece = _boost(audio[slice_from:])
    if len(piece) < SAMPLE_RATE:
        return current
    words = _words_after(piece, (start / SAMPLE_RATE) - (slice_from / SAMPLE_RATE))
    # Leave one second uncommitted so a word cut at the edge is heard again.
    committed = max(start, len(audio) - SAMPLE_RATE)
    transcript.add_words(words, committed)
    return transcript.read()


def _words_after(audio: np.ndarray, skip_seconds: float) -> list[str]:
    model = get_model()
    segments, _info = model.transcribe(
        audio,
        language="en",
        vad_filter=True,
        vad_parameters={"threshold": 0.3, "min_speech_duration_ms": 100, "speech_pad_ms": 400},
        word_timestamps=True,
        condition_on_previous_text=False,
    )
    words = []
    for segment in segments:
        timed = list(segment.words or [])
        if timed:
            for word in timed:
                if word.start >= skip_seconds - 0.05 and word.word.strip():
                    words.append(word.word)
            continue
        if segment.start >= skip_seconds - 0.05 and segment.text.strip():
            words.append(segment.text)
    return words


def _boost(audio: np.ndarray) -> np.ndarray:
    if audio.size == 0:
        return audio
    peak = float(np.max(np.abs(audio)))
    if peak < 0.01:
        return audio
    gain = min(8.0, 0.45 / peak)
    if gain <= 1:
        return audio
    return np.clip(audio * gain, -1.0, 1.0).astype(np.float32)


def _samples(frames) -> list[np.ndarray]:
    if frames is None:
        return []
    items = frames if isinstance(frames, list) else [frames]
    pieces = []
    for item in items:
        if item is None:
            continue
        pieces.append(np.asarray(item.to_ndarray()).reshape(-1))
    return pieces
