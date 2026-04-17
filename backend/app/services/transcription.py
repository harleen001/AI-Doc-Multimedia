"""Transcription service using OpenAI Whisper for audio/video files."""
import os
import tempfile
from typing import List, Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)


def extract_audio_from_video(video_path: str) -> str:
    """Extract audio from a video file using MoviePy. Returns path to temp audio file."""
    try:
        from moviepy.editor import VideoFileClip
        with VideoFileClip(video_path) as clip:
            temp_audio = tempfile.NamedTemporaryFile(suffix=".mp3", delete=False)
            temp_audio.close()
            clip.audio.write_audiofile(temp_audio.name, logger=None)
            return temp_audio.name
    except Exception as e:
        logger.error(f"Failed to extract audio from video {video_path}: {e}")
        raise


def transcribe_audio(audio_path: str, model_name: str = "base") -> Dict[str, Any]:
    """
    Transcribe audio using OpenAI Whisper.
    Returns dict with 'text', 'segments' (list of {start, end, text}).
    """
    try:
        import whisper
        model = whisper.load_model(model_name)
        result = model.transcribe(audio_path, verbose=False)
        segments = [
            {
                "start": seg["start"],
                "end": seg["end"],
                "text": seg["text"].strip(),
            }
            for seg in result.get("segments", [])
        ]
        return {
            "text": result.get("text", "").strip(),
            "segments": segments,
            "duration": result.get("segments", [{}])[-1].get("end", 0) if segments else 0,
        }
    except Exception as e:
        logger.error(f"Whisper transcription failed for {audio_path}: {e}")
        raise


def transcribe_video(video_path: str, model_name: str = "base") -> Dict[str, Any]:
    """Extract audio from video and transcribe it."""
    audio_path = None
    try:
        audio_path = extract_audio_from_video(video_path)
        result = transcribe_audio(audio_path, model_name)
        return result
    finally:
        if audio_path and os.path.exists(audio_path):
            os.unlink(audio_path)


def get_media_duration(file_path: str, file_type: str) -> Optional[float]:
    """Get duration in seconds for audio/video files."""
    try:
        if file_type == "mp4":
            from moviepy.editor import VideoFileClip
            with VideoFileClip(file_path) as clip:
                return clip.duration
        elif file_type == "mp3":
            import whisper
            import numpy as np
            audio = whisper.load_audio(file_path)
            return len(audio) / whisper.audio.SAMPLE_RATE
    except Exception as e:
        logger.warning(f"Could not get duration for {file_path}: {e}")
        return None
