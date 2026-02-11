from __future__ import annotations

import shutil
from pathlib import Path

from moviepy.editor import AudioFileClip, ImageClip, concatenate_videoclips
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
        render_slide_image(frame, text=text, width=width, height=height, progress=progress, style=style)
        clips.append(ImageClip(str(frame)).set_duration(duration))

    video = concatenate_videoclips(clips, method="compose")
    audio = AudioFileClip(str(audio_path))
    video = video.set_audio(audio)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    video.write_videofile(
        str(output_path),
        fps=fps,
        codec="libx264",
        audio_codec="aac",
        temp_audiofile=str(output_path.with_suffix(".tmp.m4a")),
        remove_temp=True,
        verbose=False,
        logger=None,
    )
    duration = float(video.duration or 0.0)
    video.close()
    audio.close()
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
    final.write_videofile(
        str(output_path),
        fps=fps,
        codec="libx264",
        audio_codec="aac",
        temp_audiofile=str(output_path.with_suffix(".tmp.m4a")),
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
