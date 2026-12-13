
import argparse
import json
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "outputs"


def load_json(path):
    if not path.exists():
        raise FileNotFoundError(f"Required analysis report missing: {path}")

    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def find_active_items(items, start, end, start_key="start_seconds",
                      end_key="end_seconds"):
    """Return intervals overlapping a requested time range."""
    return [
        item for item in items
        if item.get(start_key, 0) < end
        and item.get(end_key, 0) > start
    ]


def build_timeline(duration, temporal, audio, speech, quality):
    samples = temporal.get("samples", [])
    audio_windows = audio.get("timeline", [])
    silence_segments = audio.get("silence_segments", [])
    speech_segments = speech.get("speech_segments", [])
    quality_segments = quality.get("segments", [])

    timeline = []

    for sample in samples:
        timestamp = sample.get("timestamp_seconds")

        if timestamp is None:
            timestamp = sample.get("time_seconds")

        if timestamp is None:
            continue

        window = temporal.get("sampling_interval_seconds", 2.0)
        start = max(0.0, timestamp)
        end = min(duration, timestamp + window)

        active_audio = find_active_items(
            audio_windows, start, end
        )

        active_silence = find_active_items(
            silence_segments, start, end
        )

        active_speech = find_active_items(
            speech_segments, start, end
        )

        active_quality = find_active_items(
            quality_segments, start, end
        )

        timeline.append({
            "start_seconds": round(start, 3),
            "end_seconds": round(end, 3),
            "visual_observation": sample,
            "audio_observations": active_audio,
            "silence_intervals": active_silence,
            "speech": active_speech,
            "transcript_quality": active_quality
        })

    return timeline


def build_editing_opportunities(
    scenes, audio, quality, speech
):
    opportunities = []

    for scene in scenes:
        duration = scene.get("duration_seconds", 0)

        if duration >= 30:
            opportunities.append({
                "type": "long_scene_review",
                "start_seconds": scene.get("start_seconds"),
                "end_seconds": scene.get("end_seconds"),
                "reason": (
                    "Long continuous scene. Review for internal "
                    "pacing opportunities; do not assume it needs cutting."
                ),
                "priority": "medium"
            })

    for silence in audio.get("silence_segments", []):
        duration = (
            silence.get("end_seconds", 0)
            - silence.get("start_seconds", 0)
        )

        if duration >= 1.0:
            opportunities.append({
                "type": "silence_review",
                "start_seconds": silence.get("start_seconds"),
                "end_seconds": silence.get("end_seconds"),
                "reason": (
                    "Low audio energy detected. Check whether this "
                    "is intentional silence, a pause, or missing audio."
                ),
                "priority": "medium"
            })

    for segment in quality.get("segments", []):
        if segment.get("quality") in ("poor", "questionable"):
            opportunities.append({
                "type": "transcript_review",
                "start_seconds": segment.get("start_seconds"),
                "end_seconds": segment.get("end_seconds"),
                "reason": (
                    "Speech recognition confidence is low. "
                    "Review before generating captions."
                ),
                "priority": "high"
            })

    if speech.get("word_count", 0) == 0:
        opportunities.append({
            "type": "speech_analysis_warning",
            "start_seconds": 0,
            "end_seconds": None,
            "reason": "No recognized words were found.",
            "priority": "high"
        })

    return sorted(
        opportunities,
        key=lambda x: (
            {"high": 0, "medium": 1, "low": 2}.get(
                x["priority"], 3
            ),
            x.get("start_seconds") or 0
        )
    )


def analyze_video(video_name):
    video_dir = OUTPUT_DIR / video_name

    visual = load_json(video_dir / "analysis.json")
    temporal = load_json(video_dir / "temporal_analysis.json")
    audio_report = load_json(video_dir / "audio_analysis.json")
    speech_report = load_json(video_dir / "speech_analysis.json")
    quality_report = load_json(video_dir / "transcript_quality.json")

    metadata = visual["metadata"]
    scenes = visual["scene_analysis"]["scenes"]

    temporal_analysis = temporal

    audio = audio_report["analysis"]
    speech = speech_report["analysis"]
    quality = quality_report["analysis"]

    duration = metadata["duration_seconds"]

    timeline = build_timeline(
        duration,
        temporal_analysis,
        audio,
        speech,
        quality
    )

    opportunities = build_editing_opportunities(
        scenes,
        audio,
        quality,
        speech
    )

    report = {
        "engine": "Unified Video Intelligence Engine",
        "version": "1.0.0",
        "video": {
            "filename": metadata["filename"],
            "duration_seconds": duration,
            "resolution": metadata["resolution"],
            "fps": metadata["fps"],
            "file_size_mb": metadata["file_size_mb"]
        },
        "scene_analysis": {
            "total_scenes": len(scenes),
            "scenes": scenes
        },
        "visual_analysis": {
            "sampling_interval_seconds":
                temporal.get("sampling_interval_seconds"),
            "total_samples": temporal.get("total_samples"),
            "samples": temporal.get("samples", [])
        },
        "audio_analysis": {
            "metadata": audio_report.get("audio_metadata", {}),
            "overall_rms_dbfs": audio.get("overall_rms_dbfs"),
            "sample_peak_dbfs": audio.get("sample_peak_dbfs"),
            "silence_segments": audio.get("silence_segments", []),
            "timeline": audio.get("timeline", [])
        },
        "speech_analysis": {
            "language": speech.get("language"),
            "word_count": speech.get("word_count"),
            "full_text": speech.get("full_text"),
            "segments": speech.get("speech_segments", []),
            "words": speech.get("words", [])
        },
        "transcript_quality": {
            "overall_quality": quality.get("overall_quality"),
            "word_confidence": quality.get("word_confidence"),
            "repeated_phrases": quality.get("repeated_phrases"),
            "warnings": quality.get("warnings", [])
        },
        "timeline": timeline,
        "editing_opportunities": opportunities
    }

    return report


def main():
    parser = argparse.ArgumentParser(
        description="Build unified video intelligence."
    )
    parser.add_argument(
        "video",
        help="Video filename without extension"
    )

    args = parser.parse_args()

    report = analyze_video(args.video)

    output_path = (
        OUTPUT_DIR / args.video / "video_intelligence.json"
    )

    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=2, ensure_ascii=False)

    print("\n" + "=" * 55)
    print("UNIFIED VIDEO INTELLIGENCE")
    print("=" * 55)

    print("Video:", report["video"]["filename"])
    print("Duration:", report["video"]["duration_seconds"])
    print("Scenes:", report["scene_analysis"]["total_scenes"])
    print("Visual samples:", report["visual_analysis"]["total_samples"])
    print("Speech words:", report["speech_analysis"]["word_count"])
    print(
        "Transcript quality:",
        report["transcript_quality"]["overall_quality"]
    )
    print(
        "Editing opportunities:",
        len(report["editing_opportunities"])
    )
    print("Timeline entries:", len(report["timeline"]))

    print("\nReport saved:", output_path)


if __name__ == "__main__":
    main()
