
import argparse
import json
from pathlib import Path

import cv2
import numpy as np


def format_timestamp(seconds):
    minutes = int(seconds // 60)
    remaining = seconds % 60
    hours = int(minutes // 60)
    minutes %= 60
    return f"{hours:02}:{minutes:02}:{remaining:05.2f}"


def analyse_frame(frame):
    """Measure basic visual properties of a sampled frame."""

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    brightness = float(np.mean(gray))
    contrast = float(np.std(gray))

    sharpness = float(
        cv2.Laplacian(gray, cv2.CV_64F).var()
    )

    return {
        "brightness": round(brightness, 2),
        "contrast": round(contrast, 2),
        "sharpness": round(sharpness, 2),
    }



def create_contact_sheet(frame_records, output_path):
    """Create a contact sheet using the actual saved frame locations."""

    if not frame_records:
        raise RuntimeError("No frames available for contact sheet.")

    thumbnail_width = 240
    thumbnail_height = 300
    label_height = 35
    columns = 4
    rows = (len(frame_records) + columns - 1) // columns

    sheet = np.full(
        (
            rows * (thumbnail_height + label_height),
            columns * thumbnail_width,
            3,
        ),
        30,
        dtype=np.uint8,
    )

    loaded_frames = 0

    for index, record in enumerate(frame_records):

        # Resolve the saved frame relative to the contact sheet.
        image_path = output_path.parent / record["image"]

        image = cv2.imread(str(image_path))

        if image is None:
            print(f"WARNING: Could not read {image_path}")
            continue

        thumbnail = cv2.resize(
            image,
            (thumbnail_width, thumbnail_height),
        )

        row = index // columns
        column = index % columns

        x = column * thumbnail_width
        y = row * (thumbnail_height + label_height)

        sheet[
            y:y + thumbnail_height,
            x:x + thumbnail_width,
        ] = thumbnail

        label = (
            f"Frame {record['frame_number']} | "
            f"{record['timestamp']}"
        )

        cv2.putText(
            sheet,
            label,
            (x + 5, y + thumbnail_height + 23),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.48,
            (255, 255, 255),
            1,
            cv2.LINE_AA,
        )

        loaded_frames += 1

    if loaded_frames == 0:
        raise RuntimeError(
            "Contact sheet failed: no representative frames could be loaded."
        )

    if not cv2.imwrite(str(output_path), sheet):
        raise RuntimeError("Failed to save contact sheet.")

    print(f"Successfully added {loaded_frames} frames to contact sheet.")


def analyse_video(video_path, output_root, interval):
    video_path = Path(video_path)

    if not video_path.exists():
        raise FileNotFoundError(video_path)

    output_dir = output_root / video_path.stem
    frames_dir = output_dir / "temporal_frames"

    frames_dir.mkdir(parents=True, exist_ok=True)

    cap = cv2.VideoCapture(str(video_path))

    if not cap.isOpened():
        raise RuntimeError("Unable to open video.")

    fps = cap.get(cv2.CAP_PROP_FPS)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    if fps <= 0 or total_frames <= 0:
        cap.release()
        raise RuntimeError("Invalid video metadata.")

    duration = total_frames / fps

    print("=" * 55)
    print("TEMPORAL VIDEO ANALYZER")
    print("=" * 55)

    print(f"Video: {video_path.name}")
    print(f"Duration: {duration:.2f} seconds")
    print(f"Sampling interval: {interval} seconds")

    records = []
    previous_gray = None
    sample_number = 0

    timestamp = 0.0

    while timestamp < duration:
        cap.set(
            cv2.CAP_PROP_POS_MSEC,
            timestamp * 1000,
        )

        success, frame = cap.read()

        if not success:
            timestamp += interval
            continue

        sample_number += 1

        metrics = analyse_frame(frame)

        gray = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2GRAY,
        )

        visual_change = None

        if previous_gray is not None:
            resized_previous = cv2.resize(
                previous_gray,
                (160, 160),
            )

            resized_current = cv2.resize(
                gray,
                (160, 160),
            )

            difference = cv2.absdiff(
                resized_previous,
                resized_current,
            )

            visual_change = round(
                float(np.mean(difference) / 255),
                4,
            )

        filename = f"frame_{sample_number:04d}.jpg"
        frame_path = frames_dir / filename

        cv2.imwrite(str(frame_path), frame)

        record = {
            "frame_number": sample_number,
            "timestamp_seconds": round(timestamp, 3),
            "timestamp": format_timestamp(timestamp),
            "image": str(
                Path("temporal_frames") / filename
            ),
            "visual_change_from_previous_sample": visual_change,
            **metrics,
        }

        records.append(record)

        previous_gray = gray

        print(
            f"Sample {sample_number:03d} | "
            f"{format_timestamp(timestamp)} | "
            f"Brightness: {metrics['brightness']:.1f} | "
            f"Sharpness: {metrics['sharpness']:.1f}"
        )

        timestamp += interval

    cap.release()

    print("\nCreating contact sheet...")

    contact_sheet = output_dir / "contact_sheet.jpg"

    create_contact_sheet(
        records,
        contact_sheet,
    )

    report = {
        "engine": "Temporal Video Analyzer",
        "version": "1.0.0",
        "source": str(video_path.resolve()),
        "duration_seconds": round(duration, 3),
        "sampling_interval_seconds": interval,
        "total_samples": len(records),
        "samples": records,
    }

    report_path = output_dir / "temporal_analysis.json"

    with report_path.open("w", encoding="utf-8") as file:
        json.dump(
            report,
            file,
            indent=4,
            ensure_ascii=False,
        )

    print("\n" + "=" * 55)
    print("TEMPORAL ANALYSIS COMPLETE")
    print("=" * 55)

    print(f"Samples: {len(records)}")
    print(f"Report: {report_path.resolve()}")
    print(f"Contact sheet: {contact_sheet.resolve()}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()

    parser.add_argument("video", type=Path)

    parser.add_argument(
        "--interval",
        type=float,
        default=2.0,
        help="Seconds between sampled frames.",
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=Path("outputs"),
    )

    args = parser.parse_args()

    if args.interval <= 0:
        parser.error("Interval must be greater than zero.")

    try:
        analyse_video(
            args.video,
            args.output,
            args.interval,
        )
    except Exception as error:
        print(f"ERROR: {error}")
        raise SystemExit(1)
