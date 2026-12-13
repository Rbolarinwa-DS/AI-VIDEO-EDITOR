
import argparse
import json
import sys
import time
from pathlib import Path

from faster_whisper import WhisperModel


DEFAULT_MODEL = "base"
DEFAULT_COMPUTE_TYPE = "int8"


def transcribe_video(video_path, model_name="base", language=None):
    """Transcribe video audio and extract timestamped speech."""

    print("=" * 55)
    print("SPEECH INTELLIGENCE ANALYZER")
    print("=" * 55)
    print(f"Video: {video_path.name}")
    print(f"Model: {model_name}")
    print("Device: CPU (int8)")

    print("\nLoading speech recognition model...")

    model = WhisperModel(
        model_name,
        device="cpu",
        compute_type=DEFAULT_COMPUTE_TYPE,
        cpu_threads=2,
    )

    print("Model ready. Transcribing audio...")

    start_time = time.time()

    segments, info = model.transcribe(
        str(video_path),
        language=language,
        beam_size=3,
        word_timestamps=True,
        vad_filter=True,
        vad_parameters={"min_silence_duration_ms": 500},
    )

    speech_segments = []
    words = []

    for segment in segments:
        segment_data = {
            "start_seconds": round(segment.start, 3),
            "end_seconds": round(segment.end, 3),
            "duration_seconds": round(segment.end - segment.start, 3),
            "text": segment.text.strip(),
            "no_speech_probability": round(
                segment.no_speech_prob, 4
            ),
            "words": [],
        }

        if segment.words:
            for word in segment.words:
                word_data = {
                    "start_seconds": round(word.start, 3),
                    "end_seconds": round(word.end, 3),
                    "text": word.word.strip(),
                    "probability": round(word.probability, 4),
                }

                words.append(word_data)
                segment_data["words"].append(word_data)

        speech_segments.append(segment_data)

    # Identify pauses between consecutive speech segments.
    pauses = []

    for previous, current in zip(
        speech_segments, speech_segments[1:]
    ):
        gap = current["start_seconds"] - previous["end_seconds"]

        if gap >= 0.5:
            pauses.append({
                "start_seconds": previous["end_seconds"],
                "end_seconds": current["start_seconds"],
                "duration_seconds": round(gap, 3),
            })

    elapsed = round(time.time() - start_time, 2)

    full_text = " ".join(
        segment["text"] for segment in speech_segments
    )

    return {
        "model": model_name,
        "device": "cpu",
        "compute_type": DEFAULT_COMPUTE_TYPE,
        "language": info.language,
        "language_probability": round(
            info.language_probability, 4
        ),
        "audio_duration_seconds": round(
            info.duration, 3
        ),
        "transcription_time_seconds": elapsed,
        "full_text": full_text,
        "speech_segment_count": len(speech_segments),
        "word_count": len(words),
        "pause_count": len(pauses),
        "speech_segments": speech_segments,
        "words": words,
        "pauses": pauses,
    }


def main():
    parser = argparse.ArgumentParser(
        description="Timestamped speech transcription for videos."
    )

    parser.add_argument("video", help="Input video path.")
    parser.add_argument(
        "--model",
        default=DEFAULT_MODEL,
        choices=["tiny", "base", "small", "medium"],
    )
    parser.add_argument(
        "--language",
        default=None,
        help="Optional language code, e.g. en. Default: automatic detection.",
    )

    args = parser.parse_args()

    video_path = Path(args.video).resolve()

    if not video_path.is_file():
        print(f"ERROR: Video not found: {video_path}")
        sys.exit(1)

    output_dir = (
        Path(__file__).resolve().parent
        / "outputs"
        / video_path.stem
    )
    output_dir.mkdir(parents=True, exist_ok=True)

    try:
        analysis = transcribe_video(
            video_path,
            model_name=args.model,
            language=args.language,
        )

        report = {
            "video": video_path.name,
            "analysis": analysis,
        }

        report_path = output_dir / "speech_analysis.json"

        with report_path.open("w", encoding="utf-8") as file:
            json.dump(report, file, indent=4, ensure_ascii=False)

        print("\n" + "=" * 55)
        print("TRANSCRIPTION RESULTS")
        print("=" * 55)
        print(f"Language: {analysis['language']}")
        print(
            f"Language confidence: "
            f"{analysis['language_probability']:.2%}"
        )
        print(f"Speech segments: {analysis['speech_segment_count']}")
        print(f"Words: {analysis['word_count']}")
        print(f"Pauses: {analysis['pause_count']}")
        print(
            f"Processing time: "
            f"{analysis['transcription_time_seconds']} seconds"
        )

        print("\nTRANSCRIPT")
        print("-" * 40)
        print(analysis["full_text"] or "No speech detected.")

        print("\n" + "=" * 55)
        print("SPEECH ANALYSIS COMPLETE")
        print("=" * 55)
        print(f"Report: {report_path.resolve()}")

    except Exception as error:
        print(f"\nERROR: {error}")
        sys.exit(1)


if __name__ == "__main__":
    main()
