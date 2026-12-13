
import argparse
import json
import sys
from pathlib import Path

import cv2
from scenedetect import ContentDetector, detect


def get_video_metadata(video_path: Path) -> dict:
    """Extract basic technical metadata from a video."""

    cap = cv2.VideoCapture(str(video_path))

    if not cap.isOpened():
        raise RuntimeError(f"Could not open video: {video_path}")

    fps = cap.get(cv2.CAP_PROP_FPS)
    frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    duration = frame_count / fps if fps > 0 else 0

    metadata = {
        "filename": video_path.name,
        "file_size_mb": round(video_path.stat().st_size / (1024 * 1024), 2),
        "width": width,
        "height": height,
        "resolution": f"{width}x{height}",
        "fps": round(fps, 3),
        "frame_count": frame_count,
        "duration_seconds": round(duration, 3),
    }

    cap.release()
    return metadata


def format_timestamp(seconds: float) -> str:
    """Convert seconds into HH:MM:SS.mmm format."""

    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    remaining = seconds % 60

    return f"{hours:02}:{minutes:02}:{remaining:06.3f}"


def extract_representative_frame(
    video_path: Path,
    timestamp: float,
    output_path: Path,
) -> bool:
    """Extract a frame at a given timestamp."""

    cap = cv2.VideoCapture(str(video_path))

    if not cap.isOpened():
        return False

    cap.set(cv2.CAP_PROP_POS_MSEC, timestamp * 1000)
    success, frame = cap.read()

    if success:
        success = cv2.imwrite(str(output_path), frame)

    cap.release()
    return bool(success)


def analyze_scenes(
    video_path: Path,
    output_dir: Path,
    threshold: float = 27.0,
    min_scene_seconds: float = 0.5,
) -> list:
    """Detect scenes, with a fallback for videos without detected cuts."""

    print("\n[2/3] Detecting scene boundaries...")

    cap = cv2.VideoCapture(str(video_path))

    if not cap.isOpened():
        raise RuntimeError(f"Could not open video: {video_path}")

    fps = cap.get(cv2.CAP_PROP_FPS)
    frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    cap.release()

    if fps <= 0 or frame_count <= 0:
        raise RuntimeError("Invalid video FPS or frame count.")

    duration = frame_count / fps
    min_scene_frames = max(1, round(fps * min_scene_seconds))

    detected_scenes = detect(
        str(video_path),
        ContentDetector(
            threshold=threshold,
            min_scene_len=min_scene_frames,
        ),
    )

    frames_dir = output_dir / "scene_frames"
    frames_dir.mkdir(parents=True, exist_ok=True)

    scenes = []

    # No detected cuts means we treat the entire video
    # as one continuous scene.
    if not detected_scenes:
        print(
            "No strong scene changes detected. "
            "Using the entire video as one scene."
        )

        frame_path = frames_dir / "scene_001.jpg"
        midpoint = duration / 2

        frame_extracted = extract_representative_frame(
            video_path,
            midpoint,
            frame_path,
        )

        return [{
            "scene_number": 1,
            "start_seconds": 0.0,
            "end_seconds": round(duration, 3),
            "start_timestamp": format_timestamp(0),
            "end_timestamp": format_timestamp(duration),
            "duration_seconds": round(duration, 3),
            "representative_frame": (
                str(Path("scene_frames") / "scene_001.jpg")
                if frame_extracted
                else None
            ),
            "detection_method": "single_scene_fallback",
        }]

    print(f"Detected {len(detected_scenes)} scenes.")

    print("\n[3/3] Extracting representative frames...")

    for index, (start, end) in enumerate(detected_scenes, start=1):

        # Current PySceneDetect API
        start_seconds = start.seconds
        end_seconds = end.seconds

        scene_duration = max(0, end_seconds - start_seconds)
        midpoint = start_seconds + scene_duration / 2

        frame_filename = f"scene_{index:03d}.jpg"
        frame_path = frames_dir / frame_filename

        frame_extracted = extract_representative_frame(
            video_path,
            midpoint,
            frame_path,
        )

        scenes.append({
            "scene_number": index,
            "start_seconds": round(start_seconds, 3),
            "end_seconds": round(end_seconds, 3),
            "start_timestamp": format_timestamp(start_seconds),
            "end_timestamp": format_timestamp(end_seconds),
            "duration_seconds": round(scene_duration, 3),
            "representative_frame": (
                str(Path("scene_frames") / frame_filename)
                if frame_extracted
                else None
            ),
            "detection_method": "content_detection",
        })

        print(
            f"Scene {index:03d}: "
            f"{format_timestamp(start_seconds)} -> "
            f"{format_timestamp(end_seconds)} "
            f"({scene_duration:.2f}s)"
        )

    return scenes



def run_analysis(
    video_path: Path,
    output_root: Path,
    threshold: float,
) -> dict:

    if not video_path.exists():
        raise FileNotFoundError(f"Video not found: {video_path}")

    if not video_path.is_file():
        raise ValueError("The supplied path is not a file.")

    output_dir = output_root / video_path.stem
    output_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 55)
    print("VIDEO INTELLIGENCE ENGINE v1")
    print("=" * 55)

    print("\n[1/3] Reading video metadata...")

    metadata = get_video_metadata(video_path)

    print(json.dumps(metadata, indent=2))

    scenes = analyze_scenes(
        video_path=video_path,
        output_dir=output_dir,
        threshold=threshold,
    )

    print("\n[3/3] Building analysis report...")

    report = {
        "engine": "Video Intelligence Engine",
        "version": "1.0.0",
        "source": str(video_path.resolve()),
        "metadata": metadata,
        "scene_analysis": {
            "total_scenes": len(scenes),
            "average_scene_duration_seconds": (
                round(
                    sum(s["duration_seconds"] for s in scenes)
                    / len(scenes),
                    3,
                )
                if scenes
                else 0
            ),
            "scenes": scenes,
        },
    }

    report_path = output_dir / "analysis.json"

    with report_path.open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=4, ensure_ascii=False)

    print("\n" + "=" * 55)
    print("ANALYSIS COMPLETE")
    print("=" * 55)

    print(f"Total scenes: {len(scenes)}")
    print(f"Report: {report_path.resolve()}")
    print(f"Frames: {(output_dir / 'scene_frames').resolve()}")

    return report


def main():
    parser = argparse.ArgumentParser(
        description="Analyse video metadata and scene boundaries."
    )

    parser.add_argument(
        "video",
        type=Path,
        help="Path to the source video.",
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=Path("outputs"),
        help="Directory for analysis results.",
    )

    parser.add_argument(
        "--threshold",
        type=float,
        default=27.0,
        help="Scene detection sensitivity. Lower values detect more cuts.",
    )

    args = parser.parse_args()

    try:
        run_analysis(
            video_path=args.video,
            output_root=args.output,
            threshold=args.threshold,
        )
    except Exception as error:
        print(f"\nANALYSIS FAILED: {error}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
