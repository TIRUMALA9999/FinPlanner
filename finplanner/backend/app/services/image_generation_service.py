import os
import random
import subprocess
import threading
from pathlib import Path
from uuid import uuid4

BACKEND_DIR = Path(__file__).resolve().parents[2]
DEFAULT_OUTPUT_DIR = BACKEND_DIR / "data" / "generated_images"
DEFAULT_MODEL = "RunPod/FLUX.2-klein-4B-mflux-4bit"

MAX_IMAGE_PROMPT_CHARS = 1000
IMAGE_WIDTH = 512
IMAGE_HEIGHT = 512
IMAGE_STEPS = 4
IMAGE_TIMEOUT_SECONDS = 180

_generation_lock = threading.Lock()


class ImageGenerationError(Exception):
    """Raised when local image generation cannot complete."""


def _output_dir() -> Path:
    configured_dir = os.getenv("GENERATED_IMAGE_DIR", "").strip()
    if configured_dir:
        return Path(configured_dir).expanduser()
    return DEFAULT_OUTPUT_DIR


def _mflux_command() -> str:
    configured_command = os.getenv("MFLUX_COMMAND", "").strip()
    if configured_command:
        return str(Path(configured_command).expanduser())

    return str(
        Path.home() / ".local" / "bin" / "mflux-generate-flux2"
    )


def _model_name() -> str:
    configured_model = os.getenv("IMAGE_MODEL", "").strip()
    return configured_model or DEFAULT_MODEL


def generate_image(prompt: str) -> dict:
    clean_prompt = " ".join(prompt.split()).strip()

    if not clean_prompt:
        raise ImageGenerationError(
            "Image prompt must not be empty."
        )

    if len(clean_prompt) > MAX_IMAGE_PROMPT_CHARS:
        raise ImageGenerationError(
            "Image prompt is too long. Keep it under 1000 characters."
        )

    command_path = Path(_mflux_command())
    if not command_path.is_file():
        raise ImageGenerationError(
            "The local image generation service is not installed."
        )

    output_dir = _output_dir()
    output_dir.mkdir(parents=True, exist_ok=True)

    media_id = uuid4().hex
    output_path = output_dir / (media_id + ".png")

    command = [
        str(command_path),
        "--model",
        _model_name(),
        "--prompt",
        clean_prompt,
        "--width",
        str(IMAGE_WIDTH),
        "--height",
        str(IMAGE_HEIGHT),
        "--steps",
        str(IMAGE_STEPS),
        "--seed",
        str(random.randint(0, 2**31 - 1)),
        "--output",
        str(output_path),
    ]

    try:
        with _generation_lock:
            subprocess.run(
                command,
                check=True,
                capture_output=True,
                text=True,
                timeout=IMAGE_TIMEOUT_SECONDS,
            )
    except subprocess.TimeoutExpired as exc:
        output_path.unlink(missing_ok=True)
        raise ImageGenerationError(
            "Image generation timed out. Please try again."
        ) from exc
    except (OSError, subprocess.CalledProcessError) as exc:
        output_path.unlink(missing_ok=True)
        raise ImageGenerationError(
            "Image generation failed. Please try again."
        ) from exc

    if not output_path.is_file():
        raise ImageGenerationError(
            "Image generation failed. Please try again."
        )

    return {
        "type": "image",
        "media_id": media_id,
        "url": "/api/agent/media/" + media_id,
        "mime_type": "image/png",
        "text": clean_prompt,
    }


def get_generated_image_path(media_id: str):
    if len(media_id) != 32:
        return None

    try:
        int(media_id, 16)
    except ValueError:
        return None

    path = _output_dir() / (media_id + ".png")
    if not path.is_file():
        return None

    return path