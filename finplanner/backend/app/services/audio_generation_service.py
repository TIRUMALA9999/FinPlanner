import os
import threading
import wave
from pathlib import Path
from uuid import uuid4

BACKEND_DIR = Path(__file__).resolve().parents[2]

DEFAULT_VOICE_PATH = (
    BACKEND_DIR / "models" / "piper" / "en_US-lessac-medium.onnx"
)
DEFAULT_OUTPUT_DIR = BACKEND_DIR / "data" / "generated_audio"

MAX_AUDIO_TEXT_CHARS = 1000

_voice = None
_voice_lock = threading.Lock()
_generation_lock = threading.Lock()


class AudioGenerationError(Exception):
    """Raised when local audio generation cannot complete."""


def _voice_path() -> Path:
    configured_path = os.getenv("PIPER_VOICE_PATH", "").strip()
    if configured_path:
        return Path(configured_path).expanduser()
    return DEFAULT_VOICE_PATH


def _output_dir() -> Path:
    configured_dir = os.getenv("GENERATED_AUDIO_DIR", "").strip()
    if configured_dir:
        return Path(configured_dir).expanduser()
    return DEFAULT_OUTPUT_DIR


def _load_voice():
    global _voice

    if _voice is not None:
        return _voice

    with _voice_lock:
        if _voice is not None:
            return _voice

        voice_path = _voice_path()
        config_path = Path(str(voice_path) + ".json")

        if not voice_path.is_file() or not config_path.is_file():
            raise AudioGenerationError(
                "The local voice model is not installed on the server."
            )

        try:
            from piper import PiperVoice
        except ImportError as exc:
            raise AudioGenerationError(
                "The local text-to-speech package is not installed."
            ) from exc

        try:
            _voice = PiperVoice.load(str(voice_path))
        except Exception as exc:
            raise AudioGenerationError(
                "The local voice model could not be loaded."
            ) from exc

        return _voice


def generate_audio(text: str) -> dict:
    clean_text = " ".join(text.split()).strip()

    if not clean_text:
        raise AudioGenerationError(
            "Audio text must not be empty."
        )

    if len(clean_text) > MAX_AUDIO_TEXT_CHARS:
        raise AudioGenerationError(
            "Audio text is too long. Keep it under 1000 characters."
        )

    output_dir = _output_dir()
    output_dir.mkdir(parents=True, exist_ok=True)

    media_id = uuid4().hex
    output_path = output_dir / (media_id + ".wav")
    temporary_path = output_dir / (media_id + ".tmp.wav")

    try:
        voice = _load_voice()
        with _generation_lock, wave.open(
            str(temporary_path),
            "wb",
        ) as wav_file:
            voice.synthesize_wav(clean_text, wav_file)
        temporary_path.replace(output_path)
    except AudioGenerationError:
        temporary_path.unlink(missing_ok=True)
        raise
    except Exception as exc:
        temporary_path.unlink(missing_ok=True)
        raise AudioGenerationError(
            "Audio generation failed. Please try again."
        ) from exc

    return {
        "type": "audio",
        "media_id": media_id,
        "url": "/api/agent/media/" + media_id,
        "mime_type": "audio/wav",
        "text": clean_text,
    }


def get_generated_audio_path(media_id: str):
    if len(media_id) != 32:
        return None

    try:
        int(media_id, 16)
    except ValueError:
        return None

    path = _output_dir() / (media_id + ".wav")
    if not path.is_file():
        return None

    return path