
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np


SAMPLE_RATE = 16000
WINDOW_SECONDS = 0.5
SILENCE_THRESHOLD_DB = -45.0
MIN_SILENCE_SECONDS = 0.5


def run_command(command):
    """Run an external command and return its output."""
    result = subprocess.run(
        command,
        capture_output=True,
        text=False,
    )

    if result.returncode != 0:
        error = result.stderr.decode("utf-8", errors="replace")
        raise RuntimeError(error.strip() or "External command failed.")

    return result.stdout


def get_audio_metadata(video_path):
    """Read video and audio stream metadata using ffprobe."""
    ffprobe = shutil.which("ffprobe")

    if not ffprobe:
        raise RuntimeError(
            "ffprobe was not found. Check your FFmpeg installation and PATH."
        )

    output = run_command([
        ffprobe,
        "-v", "error",
        "-show_entries",
        "format=duration,size:stream=codec_type,codec_name,sample_rate,channels,channel_layout",
        "-of", "json",
        str(video_path),
    ])

    data = json.loads(output.decode("utf-8"))

    audio_streams = [
        stream for stream in data.get("streams", [])
        if stream.get("codec_type") == "audio"
    ]

    if not audio_streams:
        raise RuntimeError("This video has no audio stream.")

    audio = audio_streams[0]

    return {
        "codec": audio.get("codec_name"),
        "sample_rate": audio.get("sample_rate"),
        "channels": audio.get("channels"),
        "channel_layout": audio.get("channel_layout"),
        "duration_seconds": float(
            data.get("format", {}).get("duration", 0)
        ),
    }


def extract_audio(video_path):
    """Decode audio into mono, 16 kHz, signed 16-bit PCM."""
    ffmpeg = shutil.which("ffmpeg")

    if not ffmpeg:
        raise RuntimeError("FFmpeg executable was not found.")

    print("\nExtracting audio...")

    raw_audio = run_command([
        ffmpeg,
        "-hide_banner",
        "-loglevel", "error",
        "-i", str(video_path),
        "-map", "0:a:0",
        "-vn",
        "-ac", "1",
        "-ar", str(SAMPLE_RATE),
        "-f", "s16le",
        "pipe:1",
    ])

    audio = np.frombuffer(raw_audio, dtype="<i2").astype(np.float32)

    if audio.size == 0:
        raise RuntimeError("Audio extraction returned no samples.")

    # Convert signed 16-bit PCM to the range -1.0 to 1.0.
    audio /= 32768.0

    print(f"Extracted {audio.size:,} audio samples.")

    return audio


def to_db(value):
    """Convert a linear amplitude value to decibels."""
    return float(20 * np.log10(max(float(value), 1e-12)))


def analyze_audio(audio):
    """Calculate audio levels and identify silence intervals."""
    samples_per_window = int(SAMPLE_RATE * WINDOW_SECONDS)

    timeline = []
    silence_candidates = []

    total_samples = len(audio)

    for start in range(0, total_samples, samples_per_window):
        end = min(start + samples_per_window, total_samples)
        segment = audio[start:end]

        if segment.size == 0:
            continue

        rms = float(np.sqrt(np.mean(np.square(segment))))
        peak = float(np.max(np.abs(segment)))

        start_time = start / SAMPLE_RATE
        end_time = end / SAMPLE_RATE

        rms_db = to_db(rms)
        peak_db = to_db(peak)

        is_silent = rms_db < SILENCE_THRESHOLD_DB

        timeline.append({
            "start_seconds": round(start_time, 3),
            "end_seconds": round(end_time, 3),
            "rms": round(rms, 6),
            "rms_dbfs": round(rms_db, 2),
            "sample_peak_dbfs": round(peak_db, 2),
            "is_silent": is_silent,
        })

        if is_silent:
            silence_candidates.append({
                "start_seconds": start_time,
                "end_seconds": end_time,
            })

    # Merge consecutive silent windows into continuous intervals.
    silence_segments = []

    for candidate in silence_candidates:
        if (
            silence_segments
            and candidate["start_seconds"]
            <= silence_segments[-1]["end_seconds"] + 0.001
        ):
            silence_segments[-1]["end_seconds"] = (
                candidate["end_seconds"]
            )
        else:
            silence_segments.append(candidate.copy())

    silence_segments = [
        {
            "start_seconds": round(item["start_seconds"], 3),
            "end_seconds": round(item["end_seconds"], 3),
            "duration_seconds": round(
                item["end_seconds"] - item["start_seconds"], 3
            ),
        }
        for item in silence_segments
        if (
            item["end_seconds"] - item["start_seconds"]
            >= MIN_SILENCE_SECONDS
        )
    ]

    overall_rms = float(np.sqrt(np.mean(np.square(audio))))
    overall_peak = float(np.max(np.abs(audio)))

    return {
        "duration_seconds": round(total_samples / SAMPLE_RATE, 3),
        "overall_rms": round(overall_rms, 6),
        "overall_rms_dbfs": round(to_db(overall_rms), 2),
        "sample_peak_dbfs": round(to_db(overall_peak), 2),
        "silence_threshold_dbfs": SILENCE_THRESHOLD_DB,
        "window_seconds": WINDOW_SECONDS,
        "timeline": timeline,
        "silence_segments": silence_segments,
    }


def main():
    parser = argparse.ArgumentParser(
        description="Audio intelligence analyzer for video files."
    )

    parser.add_argument(
        "video",
        help="Path to the input video."
    )

    args = parser.parse_args()

    video_path = Path(args.video).resolve()

    if not video_path.exists():
        print(f"ERROR: Video not found: {video_path}")
        sys.exit(1)

    output_dir = Path("outputs") / video_path.stem
    output_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 55)
    print("AUDIO INTELLIGENCE ANALYZER")
    print("=" * 55)

    print(f"Video: {video_path.name}")

    try:
        metadata = get_audio_metadata(video_path)

        print("\nAUDIO METADATA")
        print("-" * 40)
        print(f"Codec: {metadata['codec']}")
        print(f"Sample rate: {metadata['sample_rate']} Hz")
        print(f"Channels: {metadata['channels']}")
        print(f"Layout: {metadata['channel_layout']}")
        print(f"Duration: {metadata['duration_seconds']:.2f}s")

        audio = extract_audio(video_path)
        analysis = analyze_audio(audio)

        report = {
            "video": video_path.name,
            "audio_metadata": metadata,
            "analysis": analysis,
        }

        report_path = output_dir / "audio_analysis.json"

        with report_path.open("w", encoding="utf-8") as file:
            json.dump(report, file, indent=4)

        print("\nAUDIO ANALYSIS")
        print("-" * 40)
        print(
            f"Overall RMS: "
            f"{analysis['overall_rms_dbfs']:.2f} dBFS"
        )
        print(
            f"Sample peak: "
            f"{analysis['sample_peak_dbfs']:.2f} dBFS"
        )
        print(f"Timeline windows: {len(analysis['timeline'])}")
        print(f"Silence segments: {len(analysis['silence_segments'])}")

        print("\nSILENCE DETECTION")
        print("-" * 40)

        if analysis["silence_segments"]:
            for index, silence in enumerate(
                analysis["silence_segments"], start=1
            ):
                print(
                    f"{index:03d} | "
                    f"{silence['start_seconds']:.2f}s - "
                    f"{silence['end_seconds']:.2f}s | "
                    f"{silence['duration_seconds']:.2f}s"
                )
        else:
            print("No qualifying silence intervals detected.")

        print("\n" + "=" * 55)
        print("AUDIO ANALYSIS COMPLETE")
        print("=" * 55)
        print(f"Report: {report_path.resolve()}")

    except Exception as error:
        print(f"\nERROR: {error}")
        sys.exit(1)


if __name__ == "__main__":
    main()
