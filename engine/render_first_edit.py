
import argparse
import json
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path


def run():
    parser = argparse.ArgumentParser(
        description="Create the first rendered AI video edit."
    )
    parser.add_argument("video", help="Path to the source video")
    parser.add_argument("--crf", type=int, default=20)
    args = parser.parse_args()

    source = Path(args.video).resolve()

    if not source.is_file():
        raise FileNotFoundError(f"Video not found: {source}")

    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")

    if not ffmpeg or not ffprobe:
        raise RuntimeError("FFmpeg and FFprobe must be available on PATH.")

    output_dir = Path("engine/outputs") / source.stem
    output_dir.mkdir(parents=True, exist_ok=True)

    output_video = output_dir / "first_edit.mp4"
    edl_path = output_dir / "edit_decision_list.json"

    # Conservative first edit:
    # Preserve all footage, timing, and original audio.
    # Apply only subtle, controlled visual enhancement.
    edit_decisions = {
        "project": source.stem,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "source": str(source),
        "output": str(output_video.resolve()),
        "editing_mode": "conservative_visual_enhancement",
        "source_duration_preserved": True,
        "automatic_cuts": False,
        "audio_preserved": True,
        "segments": [
            {
                "source_start": 0,
                "source_end": None,
                "action": "retain",
                "reason": "Preserve the complete original footage."
            }
        ],
        "video_filters": (
            "eq=contrast=1.04:saturation=1.05:brightness=0.005,"
            "unsharp=5:5:0.3:5:5:0.0"
        ),
        "audio_action": "re-encode to AAC without intentional processing"
    }

    edl_path.write_text(
        json.dumps(edit_decisions, indent=2),
        encoding="utf-8"
    )

    command = [
        ffmpeg,
        "-y",
        "-i", str(source),
        "-map", "0:v:0",
        "-map", "0:a?",
        "-vf", edit_decisions["video_filters"],
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", str(args.crf),
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "192k",
        "-movflags", "+faststart",
        str(output_video)
    ]

    print("\nFIRST EDIT RENDER")
    print("=" * 50)
    print(f"Source: {source}")
    print(f"Output: {output_video}")
    print("Editing: subtle visual enhancement")
    print("Cuts: none")
    print("Original audio: preserved")
    print("\nRendering...\n")

    subprocess.run(command, check=True)

    if not output_video.exists() or output_video.stat().st_size == 0:
        raise RuntimeError("Render failed: output file is missing or empty.")

    print("\nRENDER COMPLETE")
    print("=" * 50)
    print(f"Video: {output_video.resolve()}")
    print(f"EDL: {edl_path.resolve()}")
    print(f"Output size: {output_video.stat().st_size / 1024 / 1024:.2f} MB")


if __name__ == "__main__":
    run()
