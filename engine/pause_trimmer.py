
import argparse
import json
import shutil
import subprocess
from pathlib import Path


MIN_PAUSE_SECONDS = 1.0
PADDING_SECONDS = 0.25


def get_duration(ffprobe, source):
    result = subprocess.run(
        [
            ffprobe, "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(source)
        ],
        capture_output=True,
        text=True,
        check=True
    )
    return float(result.stdout.strip())


def find_silence_intervals(timeline):
    intervals = []

    for item in timeline:
        if not item.get("is_silent", False):
            continue

        start = float(item["start_seconds"])
        end = float(item["end_seconds"])

        if intervals and start <= intervals[-1][1] + 0.001:
            intervals[-1][1] = end
        else:
            intervals.append([start, end])

    return intervals


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("video", help="Original source video")
    args = parser.parse_args()

    source = Path(args.video).resolve()

    if not source.is_file():
        raise FileNotFoundError(source)

    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")

    if not ffmpeg or not ffprobe:
        raise RuntimeError("FFmpeg and FFprobe are required.")

    output_dir = Path("engine/outputs") / source.stem
    report_path = output_dir / "audio_analysis.json"

    if not report_path.exists():
        raise FileNotFoundError(report_path)

    report = json.loads(report_path.read_text(encoding="utf-8"))
    timeline = report["analysis"]["timeline"]

    duration = get_duration(ffprobe, source)

    detected = find_silence_intervals(timeline)

    candidates = [
        (start, end)
        for start, end in detected
        if end - start >= MIN_PAUSE_SECONDS
    ]

    cuts = []

    for start, end in candidates:
        cut_start = max(0.0, start + PADDING_SECONDS)
        cut_end = min(duration, end - PADDING_SECONDS)

        if cut_end > cut_start:
            cuts.append((cut_start, cut_end))

    # Build retained source ranges.
    keep_segments = []
    cursor = 0.0

    for cut_start, cut_end in cuts:
        if cut_start > cursor:
            keep_segments.append((cursor, cut_start))
        cursor = max(cursor, cut_end)

    if cursor < duration:
        keep_segments.append((cursor, duration))

    if not keep_segments:
        raise RuntimeError("No footage would remain after trimming.")

    removed_duration = sum(end - start for start, end in cuts)

    decisions = {
        "source": str(source),
        "output": str(
            (output_dir / "pause_trim_preview.mp4").resolve()
        ),
        "method": "RMS-based candidate pause trimming",
        "automatic_cuts": cuts,
        "minimum_pause_seconds": MIN_PAUSE_SECONDS,
        "padding_seconds": PADDING_SECONDS,
        "original_duration_seconds": duration,
        "estimated_removed_seconds": round(removed_duration, 3),
        "estimated_output_duration_seconds": round(
            duration - removed_duration, 3
        ),
        "segments": [
            {
                "source_start": round(start, 3),
                "source_end": round(end, 3),
                "action": "retain"
            }
            for start, end in keep_segments
        ],
        "requires_human_review": True
    }

    edl_path = output_dir / "pause_trim_edl.json"
    output_video = output_dir / "pause_trim_preview.mp4"

    edl_path.write_text(
        json.dumps(decisions, indent=2),
        encoding="utf-8"
    )

    filters = []

    for index, (start, end) in enumerate(keep_segments):
        filters.append(
            f"[0:v]trim=start={start:.6f}:end={end:.6f},"
            f"setpts=PTS-STARTPTS[v{index}]"
        )
        filters.append(
            f"[0:a]atrim=start={start:.6f}:end={end:.6f},"
            f"asetpts=PTS-STARTPTS[a{index}]"
        )

    inputs = "".join(
        f"[v{i}][a{i}]" for i in range(len(keep_segments))
    )

    filters.append(
        f"{inputs}concat=n={len(keep_segments)}:v=1:a=1[vout][aout]"
    )

    command = [
        ffmpeg, "-y",
        "-i", str(source),
        "-filter_complex", ";".join(filters),
        "-map", "[vout]",
        "-map", "[aout]",
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "20",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "192k",
        "-movflags", "+faststart",
        str(output_video)
    ]

    print("\nPAUSE TRIMMING")
    print("=" * 50)
    print(f"Original duration: {duration:.2f}s")
    print(f"Detected intervals: {len(detected)}")
    print(f"Eligible pauses: {len(candidates)}")
    print(f"Actual cuts: {len(cuts)}")

    for start, end in cuts:
        print(f"  Remove {start:.2f}s - {end:.2f}s")

    print(f"Estimated removed: {removed_duration:.2f}s")
    print("\nRendering preview...\n")

    subprocess.run(command, check=True)

    if not output_video.exists() or output_video.stat().st_size == 0:
        raise RuntimeError("Preview render failed.")

    print("\nPREVIEW COMPLETE")
    print(f"Video: {output_video.resolve()}")
    print(f"EDL: {edl_path.resolve()}")


if __name__ == "__main__":
    main()
