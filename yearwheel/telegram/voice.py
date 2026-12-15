"""Pluggable Text-to-Speech (TTS) engine for native Telegram Voice Memos.

Default is 100% free local neural TTS (``local_kokoro`` / Piper / macOS native
fallback encoded to OGG/Opus), with optional cloud upgrades to OpenAI TTS
(``openai_tts``) or ElevenLabs (``elevenlabs``) configured in Dashboard Settings.

Graceful Fallback Invariant:
If TTS synthesis fails or required local binaries aren't installed,
``synthesize_voice()`` returns ``None`` so the Telegram bot falls back cleanly
to sending text—never dropping a scheduled check-in.
"""

from __future__ import annotations

import asyncio
import re
import shutil
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

import httpx

from yearwheel.secrets import SecretStore

_MARKDOWN_STRIP_RE = re.compile(r"[*_`#>\[\]~]")


@dataclass(frozen=True)
class VoiceAudio:
    data: bytes
    filename: str
    mime_type: str
    provider: str


def clean_for_speech(text: str, *, max_words: int = 110) -> str:
    """Strip markdown formatting and cap length to ~40 seconds of natural speech."""
    stripped = _MARKDOWN_STRIP_RE.sub("", text)
    stripped = re.sub(r"https?://\S+", "", stripped)
    stripped = re.sub(r"\s+", " ", stripped).strip()
    words = stripped.split(" ")
    if len(words) > max_words:
        stripped = " ".join(words[:max_words]).rstrip(",;:-") + "."
    return stripped


async def _transcode_to_opus(src_path: Path, dst_path: Path) -> bool:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return False
    proc = await asyncio.create_subprocess_exec(
        ffmpeg,
        "-y",
        "-i",
        str(src_path),
        "-c:a",
        "libopus",
        "-b:a",
        "32k",
        "-vbr",
        "on",
        str(dst_path),
        stdin=asyncio.subprocess.DEVNULL,
        stdout=asyncio.subprocess.DEVNULL,
        stderr=asyncio.subprocess.DEVNULL,
    )
    await proc.communicate()
    return proc.returncode == 0 and dst_path.is_file() and dst_path.stat().st_size > 0


async def _synthesize_local_free(spoken_text: str, voice_id: str = "") -> VoiceAudio | None:
    """Free local on-device TTS: tries Piper CLI first, then macOS ``say`` + ffmpeg."""
    with tempfile.TemporaryDirectory(prefix="yearwheel-tts-") as tmp:
        root = Path(tmp)
        raw_audio = root / "speech.wav"
        opus_out = root / "speech.ogg"

        # 1. Try local Piper neural TTS if installed + voice model provided.
        piper = shutil.which("piper")
        if piper and voice_id and Path(voice_id).is_file():
            proc = await asyncio.create_subprocess_exec(
                piper,
                "--model",
                voice_id,
                "--output_file",
                str(raw_audio),
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.DEVNULL,
                stderr=asyncio.subprocess.DEVNULL,
            )
            await proc.communicate(spoken_text.encode("utf-8"))
            if (
                proc.returncode == 0
                and raw_audio.is_file()
                and await _transcode_to_opus(raw_audio, opus_out)
            ):
                return VoiceAudio(
                    data=opus_out.read_bytes(),
                    filename="coach.ogg",
                    mime_type="audio/ogg",
                    provider="local_kokoro",
                )

        # 2. Zero-dependency macOS native fallback (say -> AIFF -> OGG/Opus via ffmpeg).
        say_bin = shutil.which("say") if sys.platform == "darwin" else None
        if say_bin:
            aiff_path = root / "speech.aiff"
            cmd = [say_bin, "-o", str(aiff_path)]
            if voice_id and not Path(voice_id).is_file():
                cmd += ["-v", voice_id]
            cmd.append(spoken_text)
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdin=asyncio.subprocess.DEVNULL,
                stdout=asyncio.subprocess.DEVNULL,
                stderr=asyncio.subprocess.DEVNULL,
            )
            await proc.communicate()
            if (
                proc.returncode == 0
                and aiff_path.is_file()
                and await _transcode_to_opus(aiff_path, opus_out)
            ):
                return VoiceAudio(
                    data=opus_out.read_bytes(),
                    filename="coach.ogg",
                    mime_type="audio/ogg",
                    provider="local_kokoro",
                )

    return None


async def _synthesize_openai(
    spoken_text: str, secrets: SecretStore, voice_id: str = ""
) -> VoiceAudio | None:
    api_key = secrets.get("openai_api_key")
    if not api_key:
        return None
    voice = voice_id.strip() or "nova"
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(
            "https://api.openai.com/v1/audio/speech",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={
                "model": "gpt-4o-mini-tts",
                "voice": voice,
                "input": spoken_text,
                "response_format": "opus",
            },
        )
    if resp.status_code != 200 or not resp.content:
        return None
    return VoiceAudio(
        data=resp.content,
        filename="coach.ogg",
        mime_type="audio/ogg",
        provider="openai_tts",
    )


async def _synthesize_elevenlabs(
    spoken_text: str, secrets: SecretStore, voice_id: str = ""
) -> VoiceAudio | None:
    api_key = secrets.get("elevenlabs_api_key")
    if not api_key:
        return None
    chosen_voice = voice_id.strip() or "EXAVITQu4vr4xnSDxMaL"  # Calm default voice
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{chosen_voice}"
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(
            url,
            headers={"xi-api-key": api_key, "Content-Type": "application/json"},
            json={"text": spoken_text, "model_id": "eleven_turbo_v2_5"},
        )
    if resp.status_code != 200 or not resp.content:
        return None

    with tempfile.TemporaryDirectory(prefix="yearwheel-el-") as tmp:
        root = Path(tmp)
        mp3_path = root / "speech.mp3"
        opus_out = root / "speech.ogg"
        mp3_path.write_bytes(resp.content)
        if await _transcode_to_opus(mp3_path, opus_out):
            return VoiceAudio(
                data=opus_out.read_bytes(),
                filename="coach.ogg",
                mime_type="audio/ogg",
                provider="elevenlabs",
            )
    return None


async def synthesize_voice(
    text: str,
    *,
    provider: str,
    secrets: SecretStore,
    voice_id: str = "",
) -> VoiceAudio | None:
    """Synthesize a short spoken OGG/Opus voice memo or return None on fallback."""
    spoken = clean_for_speech(text)
    if not spoken:
        return None
    try:
        if provider == "openai_tts":
            return await _synthesize_openai(spoken, secrets, voice_id=voice_id)
        if provider == "elevenlabs":
            return await _synthesize_elevenlabs(spoken, secrets, voice_id=voice_id)
        return await _synthesize_local_free(spoken, voice_id=voice_id)
    except (OSError, httpx.HTTPError):
        return None
