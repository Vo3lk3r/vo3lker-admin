from __future__ import annotations

import shutil
import time
from pathlib import Path

import numpy as np
from moviepy.audio.AudioClip import AudioArrayClip
from moviepy.editor import AudioFileClip, CompositeAudioClip, ImageClip, concatenate_videoclips
from moviepy.video.fx.crop import crop
from PIL import Image

from youtube_factory.visuals.engine import render_slide_image

# Compatibility shim for Pillow>=10 with older moviepy resize code paths.
if not hasattr(Image, "ANTIALIAS") and hasattr(Image, "Resampling"):
    Image.ANTIALIAS = Image.Resampling.LANCZOS


def render_video_from_timeline(
    timeline: list[dict[str, float | str]],
    audio_path: Path,
    output_path: Path,
    width: int,
    height: int,
    fps: int = 30,
    style: str = "mystery_shock",
    with_music: bool = True,
) -> float:
    tmp = output_path.parent / "_frames"
    tmp.mkdir(parents=True, exist_ok=True)
    clips = []
    for idx, seg in enumerate(timeline):
        start = float(seg["start"])
        end = float(seg["end"])
        text = str(seg["text"])
        duration = max(0.5, end - start)
        frame = tmp / f"slide_{idx:03d}_{width}x{height}.png"
        progress = (idx + 1) / max(1, len(timeline))
        render_slide_image(
            frame,
            text=text,
            width=width,
            height=height,
            progress=progress,
            style=style,
            template_variant=idx,
        )
        clips.append(ImageClip(str(frame)).set_duration(duration))

    video = concatenate_videoclips(clips, method="compose")
    voice = AudioFileClip(str(audio_path))
    audio_mix: CompositeAudioClip | AudioFileClip
    bg_clip: AudioArrayClip | None = None
    if with_music:
        sr = 44100
        n = max(1, int((voice.duration or 0.0) * sr))
        t = np.linspace(0.0, float(voice.duration or 0.0), n, endpoint=False)
        base = 0.02 * np.sin(2 * np.pi * 110.0 * t) + 0.012 * np.sin(2 * np.pi * 220.0 * t)
        arr = np.stack([base, base], axis=1).astype(np.float32)
        bg_clip = AudioArrayClip(arr, fps=sr).set_duration(float(voice.duration or 0.0))
        audio_mix = CompositeAudioClip([bg_clip, voice.volumex(1.0)])
    else:
        audio_mix = voice
    video = video.set_audio(audio_mix)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    temp_audio = output_path.with_name(f"{output_path.stem}.{int(time.time() * 1000)}.tmp.m4a")
    video.write_videofile(
        str(output_path),
        fps=fps,
        codec="libx264",
        audio_codec="aac",
        temp_audiofile=str(temp_audio),
        remove_temp=True,
        verbose=False,
        logger=None,
    )
    duration = float(video.duration or 0.0)
    video.close()
    if isinstance(audio_mix, CompositeAudioClip):
        audio_mix.close()
    voice.close()
    if bg_clip is not None:
        bg_clip.close()
    for c in clips:
        c.close()
    shutil.rmtree(tmp, ignore_errors=True)
    return duration


def render_vertical_from_horizontal(
    source_path: Path,
    output_path: Path,
    width: int = 1080,
    height: int = 1920,
    fps: int = 30,
) -> float:
    from moviepy.editor import VideoFileClip

    video = VideoFileClip(str(source_path))
    resized = video.resize(height=height)
    if resized.w > width:
        final = crop(resized, width=width, height=height, x_center=resized.w / 2, y_center=resized.h / 2)
    else:
        final = resized.resize(width=width)
    temp_audio = output_path.with_name(f"{output_path.stem}.{int(time.time() * 1000)}.tmp.m4a")
    final.write_videofile(
        str(output_path),
        fps=fps,
        codec="libx264",
        audio_codec="aac",
        temp_audiofile=str(temp_audio),
        remove_temp=True,
        verbose=False,
        logger=None,
    )
    duration = float(final.duration or 0.0)
    final.close()
    if final is not resized:
        resized.close()
    video.close()
    return duration
