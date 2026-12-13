
import argparse
import json
import re
from collections import defaultdict
from pathlib import Path
from statistics import mean


BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "outputs"

LOW_CONFIDENCE = 0.35
MEDIUM_CONFIDENCE = 0.60


def normalize_word(word):
    return re.sub(r"[^a-z0-9']", "", word.lower())


def analyze_word_confidence(words):
    results = []

    for word in words:
        probability = word.get("probability")

        if probability is None:
            continue

        if probability < LOW_CONFIDENCE:
            level = "low"
        elif probability < MEDIUM_CONFIDENCE:
            level = "medium"
        else:
            level = "high"

        results.append({
            "text": word["text"],
            "start_seconds": word["start_seconds"],
            "end_seconds": word["end_seconds"],
            "probability": probability,
            "confidence_level": level
        })

    probabilities = [w["probability"] for w in results]

    return {
        "total_words": len(results),
        "average_probability": round(mean(probabilities), 4) if probabilities else None,
        "low_confidence_count": sum(
            w["confidence_level"] == "low" for w in results
        ),
        "medium_confidence_count": sum(
            w["confidence_level"] == "medium" for w in results
        ),
        "high_confidence_count": sum(
            w["confidence_level"] == "high" for w in results
        ),
        "low_confidence_words": [
            w for w in results if w["confidence_level"] == "low"
        ],
        "medium_confidence_words": [
            w for w in results if w["confidence_level"] == "medium"
        ]
    }


def find_repeated_phrases(words):
    tokens = []

    for word in words:
        normalized = normalize_word(word["text"])

        if normalized:
            tokens.append({
                "text": normalized,
                "original": word["text"],
                "start": word["start_seconds"],
                "end": word["end_seconds"]
            })

    repetitions = []

    # Look for repeated sequences of 2 to 6 words.
    for phrase_length in range(2, 7):
        occurrences = defaultdict(list)

        for i in range(len(tokens) - phrase_length + 1):
            phrase_tokens = tokens[i:i + phrase_length]
            phrase = " ".join(w["text"] for w in phrase_tokens)

            occurrences[phrase].append(i)

        for phrase, positions in occurrences.items():
            # Keep non-overlapping occurrences.
            selected = []
            last_end = -1

            for position in positions:
                if position >= last_end:
                    selected.append(position)
                    last_end = position + phrase_length

            minimum_repeats = 4 if phrase_length == 2 else 3

            if len(selected) < minimum_repeats:
                continue

            repetitions.append({
                "phrase": phrase,
                "word_count": phrase_length,
                "occurrence_count": len(selected),
                "occurrences": [
                    {
                        "start_seconds": tokens[pos]["start"],
                        "end_seconds": tokens[pos + phrase_length - 1]["end"]
                    }
                    for pos in selected
                ]
            })

    repetitions.sort(
        key=lambda item: (
            item["occurrence_count"],
            item["word_count"]
        ),
        reverse=True
    )

    return repetitions


def analyze_segments(segments):
    results = []

    for index, segment in enumerate(segments):
        words = segment.get("words", [])

        probabilities = [
            word["probability"]
            for word in words
            if isinstance(word.get("probability"), (int, float))
        ]

        average_probability = (
            mean(probabilities) if probabilities else None
        )

        low_count = sum(
            p < LOW_CONFIDENCE for p in probabilities
        )

        if average_probability is None:
            quality = "unknown"
        elif average_probability < LOW_CONFIDENCE:
            quality = "poor"
        elif average_probability < MEDIUM_CONFIDENCE:
            quality = "questionable"
        else:
            quality = "better"

        results.append({
            "segment_index": index,
            "start_seconds": segment["start_seconds"],
            "end_seconds": segment["end_seconds"],
            "text": segment["text"],
            "average_word_probability": (
                round(average_probability, 4)
                if average_probability is not None else None
            ),
            "low_confidence_word_count": low_count,
            "no_speech_probability": segment.get(
                "no_speech_probability"
            ),
            "quality": quality
        })

    return results


def calculate_overall_quality(word_report):
    total = word_report["total_words"]

    if total == 0:
        return "unknown"

    low_ratio = word_report["low_confidence_count"] / total
    average = word_report["average_probability"]

    if average < LOW_CONFIDENCE or low_ratio >= 0.50:
        return "poor"

    if average < MEDIUM_CONFIDENCE or low_ratio >= 0.25:
        return "questionable"

    return "better"


def analyze_transcript(input_path):
    with open(input_path, "r", encoding="utf-8") as file:
        data = json.load(file)

    analysis = data["analysis"]

    words = analysis["words"]
    segments = analysis["speech_segments"]

    word_report = analyze_word_confidence(words)
    segment_report = analyze_segments(segments)
    repeated_phrases = find_repeated_phrases(words)

    overall_quality = calculate_overall_quality(word_report)

    report = {
        "video": data.get("video", {}),
        "analysis": {
            "source_model": analysis.get("model"),
            "source_language": analysis.get("language"),
            "source_word_count": analysis.get("word_count"),
            "overall_quality": overall_quality,
            "word_confidence": word_report,
            "repeated_phrases": repeated_phrases,
            "segments": segment_report,
            "warnings": []
        }
    }

    if overall_quality in ("poor", "questionable"):
        report["analysis"]["warnings"].append(
            "Transcript contains substantial uncertainty. "
            "Do not use it as verified captions without review."
        )

    if repeated_phrases:
        report["analysis"]["warnings"].append(
            "Repeated phrases detected. They may be genuine repetition "
            "or recognition artifacts; review the corresponding audio."
        )

    return report


def main():
    parser = argparse.ArgumentParser(
        description="Analyze Whisper transcript quality."
    )

    parser.add_argument(
        "video",
        help="Video filename without extension, e.g. test_vid2"
    )

    args = parser.parse_args()

    input_path = OUTPUT_DIR / args.video / "speech_analysis.json"
    output_path = OUTPUT_DIR / args.video / "transcript_quality.json"

    if not input_path.exists():
        raise FileNotFoundError(
            f"Speech analysis report not found: {input_path}"
        )

    report = analyze_transcript(input_path)

    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=2, ensure_ascii=False)

    analysis = report["analysis"]
    confidence = analysis["word_confidence"]

    print("\n" + "=" * 55)
    print("TRANSCRIPT QUALITY ANALYSIS")
    print("=" * 55)

    print("Video:", args.video)
    print("Language:", analysis["source_language"])
    print("Overall quality:", analysis["overall_quality"])

    print("\nWORD CONFIDENCE")
    print("Total:", confidence["total_words"])
    print("Average:", confidence["average_probability"])
    print("Low:", confidence["low_confidence_count"])
    print("Medium:", confidence["medium_confidence_count"])
    print("High:", confidence["high_confidence_count"])

    print("\nREPEATED PHRASES")

    for phrase in analysis["repeated_phrases"][:10]:
        print(
            f"{phrase['phrase']} "
            f"({phrase['occurrence_count']} occurrences)"
        )

    print("\nWARNINGS")

    for warning in analysis["warnings"]:
        print("-", warning)

    print("\nReport saved:", output_path)


if __name__ == "__main__":
    main()
