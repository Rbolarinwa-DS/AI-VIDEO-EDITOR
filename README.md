# AI Video Editor 🎬

### Understand footage, decide the edit, render the result.

**AI Video Editor is a multimodal video-editing engine. It analyzes a video's visuals, speech and audio, combines the evidence into a single timeline, proposes edits, and executes them with FFmpeg: captions, audio enhancement and pause removal.**

<p align="center">
  <a href="https://github.com/Rbolarinwa-DS/AI-VIDEO-EDITOR">
    <img src="https://img.shields.io/badge/GitHub-AI--VIDEO--EDITOR-181717?style=for-the-badge&logo=github&logoColor=white" alt="GitHub repository" />
  </a>
  <img src="https://img.shields.io/badge/Status-Prototype%20V1-F59E0B?style=for-the-badge" alt="Prototype V1" />
</p>

<p align="center">
  <a href="#system-architecture">Architecture</a> ·
  <a href="#key-features">Features</a> ·
  <a href="#prototype-evaluation">Evaluation</a> ·
  <a href="#roadmap">Roadmap</a> ·
  <a href="https://github.com/Rbolarinwa-DS">GitHub Profile</a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/PyTorch-Deep%20Learning-EE4C2C?logo=pytorch&logoColor=white" alt="PyTorch" />
  <img src="https://img.shields.io/badge/FFmpeg-Video%20Processing-007808?logo=ffmpeg&logoColor=white" alt="FFmpeg" />
  <img src="https://img.shields.io/badge/Vision-Qwen3--VL--4B-6366F1" alt="Qwen3-VL" />
  <img src="https://img.shields.io/badge/Speech-Faster--Whisper-111827" alt="Faster-Whisper" />
  <img src="https://img.shields.io/badge/GPU-NVIDIA%20T4-76B900?logo=nvidia&logoColor=white" alt="NVIDIA T4" />
</p>

> **Note:** This is an experimental prototype, not a finished commercial video editor. Outputs are evaluated by eye, and quality varies across videos. See [Limitations](#limitations).

---

## Table of Contents

- [Project Overview](#project-overview)
- [The Problem](#the-problem)
- [Project Objectives](#project-objectives)
- [Key Features](#key-features)
- [How It Works](#how-it-works)
- [System Architecture](#system-architecture)
- [Technology Stack](#technology-stack)
- [Prototype Evaluation](#prototype-evaluation)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
- [Limitations](#limitations)
- [Current Project Status](#current-project-status)
- [Roadmap](#roadmap)
- [Engineering Principles](#engineering-principles)
- [Author](#author)

---

## Project Overview

AI Video Editor goes beyond timeline-based editing and one-click effects. The aim is a system that understands what is in a video, interprets editing instructions, finds the important moments, and then carries out real edits programmatically.

Instead of relying on one model, it combines specialized pretrained models, audio processing, computer vision, temporal analysis, and custom editing logic. Each stage produces structured evidence (JSON timelines and decisions), and a decision engine turns that evidence into edit proposals.

**The project combines:**

- **Vision-language understanding** of sampled frames with Qwen3-VL-4B-Instruct
- **Speech recognition** with Faster-Whisper, including word-level timestamps and confidences
- **Audio intelligence** (energy, RMS levels, quiet intervals, clipping)
- **Audio-visual alignment** into one shared timeline
- **An evidence-based decision engine** that proposes edits
- **FFmpeg execution** of captions, audio enhancement, and pause removal

The long-term vision is an editor where you upload a video, write a natural-language instruction, optionally supply a reference video, and receive an intelligently edited result.

---

## The Problem

Editing a video well takes time, skill, and money. Creators pay for clipping services and editing tools, or spend hours on repetitive work: cutting dead air, captioning, balancing audio, and finding the moments worth keeping.

Most automated tools apply fixed effects without understanding the footage. This project explores the other approach: understand the video first, gather evidence from what is seen and heard, then decide what to edit.

## Project Objectives

1. Understand video content across vision, speech, and audio
2. Combine these signals into one aligned timeline
3. Generate structured, evidence-backed editing proposals
4. Execute real edits, not just describe them
5. Use pretrained and open-source models instead of training a foundation model
6. Build incrementally, starting with a functional editing "brain" before any user-facing application
7. Keep human control in mind: previews, approvals, and reversible edits

---

## Key Features

### Implemented in V1

- **Video ingestion and preprocessing:** extracts duration, resolution, frame rate, codecs, audio sample rate and file size, samples representative frames, and prepares the audio.
- **Speech recognition:** timestamped segments, word-level timestamps, and word confidence, saved as JSON. Transcription is treated as evidence, not ground truth.
- **Visual intelligence:** Qwen3-VL analyzes sampled frames in temporal batches and detects subjects, gestures, visual events, composition changes, and possible editing opportunities. Results are consolidated into a global visual timeline to cut duplicates.
- **Audio intelligence:** audio energy, RMS levels, quiet intervals, possible clipping, and speech activity.
- **Audio-visual alignment:** transcription, audio analysis, and visual events merged into one timeline.
- **Editing decision engine:** produces structured proposals (captions, visual highlights, editing opportunities, audio review recommendations). It proposes rather than auto-executing every idea, because an opportunity should not become an edit without enough evidence.
- **Automatic caption rendering:** timestamped captions, ASS subtitle generation, styling, and FFmpeg rendering to an exported video.
- **Audio enhancement:** FFmpeg-based noise reduction, dynamic range compression, and loudness normalization, with the original video stream preserved.
- **Intelligent pause removal:** silence detection combined with transcription evidence, so quiet sections are not removed blindly. The system separates detected intervals from accepted cuts.

### In progress

- **Smart reframing:** a layout-based baseline for portrait and landscape conversion (background scaling, cropping, blur, foreground placement). Evaluation is pending, and it does not yet track subjects.

---

## How It Works

Each stage has a single responsibility.

1. **Ingest:** read the video, extract metadata, sample frames, and prepare the audio.
2. **Transcribe:** Faster-Whisper produces timestamped, word-level transcription.
3. **See:** Qwen3-VL analyzes frame batches, and the results become a global visual timeline.
4. **Listen:** the audio module measures energy, quiet intervals, and clipping.
5. **Align:** speech, audio, and visual events are merged into one timeline.
6. **Decide:** the decision engine produces structured editing proposals.
7. **Execute:** FFmpeg renders captions, enhances audio, and trims pauses.
8. **Output:** the edited video and the JSON artifacts are saved.

---

## System Architecture

```mermaid
flowchart TD
    A[Input Video] --> B[Video Ingestion]

    B --> C[Frame Sampling]
    B --> D[Audio Extraction]

    C --> E[Vision Model - Qwen3-VL]
    D --> F[Speech Recognition - Faster-Whisper]
    D --> G[Audio Intelligence]

    E --> H[Global Visual Timeline]

    H --> I[Audio-Visual Alignment]
    F --> I
    G --> I

    I --> J[Editing Decision Engine]

    J --> K[Editing Proposals]

    K --> L[Caption Rendering]
    K --> M[Audio Enhancement]
    K --> N[Pause Removal]
    K --> O[Smart Reframing - in progress]

    L --> P[FFmpeg Processing]
    M --> P
    N --> P
    O --> P

    P --> Q[Final Video]
```

*Logical overview. Each component can be replaced or extended without rebuilding the rest of the pipeline.*

### Responsibilities

| Component | Responsibility |
|---|---|
| Video ingestion | Extract metadata, frames, and audio |
| Qwen3-VL | Understand sampled frames: subjects, events, composition |
| Faster-Whisper | Transcribe speech with word-level timestamps and confidence |
| Audio intelligence | Measure energy, RMS, quiet intervals, and clipping |
| Audio-visual alignment | Merge all signals onto one timeline |
| Decision engine | Turn aligned evidence into structured edit proposals |
| Caption renderer | Generate ASS subtitles and burn them in |
| Audio enhancer | Apply noise reduction, compression, and loudness normalization |
| Pause remover | Accept or reject cuts using silence and transcript evidence |
| FFmpeg | Execute all video and audio processing |

---

## Technology Stack

| Layer | Technology | Purpose |
|---|---|---|
| Language | Python | Pipeline and orchestration |
| Deep learning | PyTorch | Model inference |
| Visual intelligence | Qwen3-VL-4B-Instruct | Frame understanding |
| Speech recognition | Faster-Whisper | Transcription |
| Audio and video | FFmpeg | Processing and rendering |
| Numerical processing | NumPy | Signal and array handling |
| Data format | JSON | Timelines, decisions, and analysis |
| Development environment | Kaggle Notebooks | GPU access |
| GPU | NVIDIA Tesla T4 | Visual-model inference |

The design uses pretrained models and open-source tools instead of training a foundation model from scratch.

---

## Prototype Evaluation

The first prototype was tested on a single 136.3-second portrait video.

**Test video**

| Property | Value |
|---|---|
| Resolution | 1080 × 1920 |
| Frame rate | 30 FPS |
| Duration | 136.3 seconds |
| Video codec | H.264 |
| Audio codec | AAC |
| File size | About 35.94 MB |

**Pipeline results**

| Stage | Result |
|---|---|
| Frame extraction | Completed |
| Speech transcription | 57 segments |
| Visual analysis | 136 frames analyzed |
| Global visual timeline | 48 events |
| Audio-visual alignment | 48 visual events aligned |
| Editing proposals | 135 decisions |
| Caption rendering | Successful |
| Audio enhancement | Successful |
| Pause removal | Successful |

**Manual output evaluation**

| Feature | Score |
|---|---|
| Caption rendering | 65/100 |
| Pause removal | 85/100 |
| Audio enhancement | Accepted as a reasonable first implementation |

These are subjective evaluations of the rendered outputs, not standardized benchmarks. Results come from one test video and should not be treated as general performance.

---

## Project Structure

```text
AI-VIDEO-EDITOR/
├── engine/
│   └── video_intelligence.py          # Video analysis pipeline
├── test_vid2_analysis/
│   ├── audio_analysis.json            # Audio intelligence output
│   ├── speech_analysis.json           # Speech recognition output
│   └── transcript_quality.json        # Transcript quality checks
└── README.md
```

The repository contains additional files beyond those listed. The artifacts generated depend on which pipeline stages have been run.

---

## Getting Started

### Prerequisites

- Python 3.11 or a compatible environment
- FFmpeg, available on your system PATH
- PyTorch, installed for your hardware
- An NVIDIA GPU is recommended for the vision model

### Installation

```bash
git clone https://github.com/Rbolarinwa-DS/AI-VIDEO-EDITOR.git
cd AI-VIDEO-EDITOR
pip install faster-whisper numpy
```

Install PyTorch to match your environment, and make sure FFmpeg is installed.

### Development environment

The prototype is developed in **Kaggle Notebooks** with a T4 GPU, which avoids needing expensive local hardware. The local machine is used for lightweight development and testing.

### Audio decoding compatibility

If Faster-Whisper fails because of an incompatible PyAV version, decode the audio with FFmpeg yourself and pass the resulting NumPy array to the transcription model. This avoids the affected PyAV decoding path.

---

## Limitations

This is an experimental prototype, not a finished video editor.

1. Visual event detection can produce repetitive suggestions.
2. The system does not yet reliably connect spoken content with on-screen reactions.
3. Speech transcription can contain wrong words or timestamps.
4. Editing proposals are not yet ranked by real editing value.
5. Pause removal can leave noticeable transitions at cut points.
6. Caption timing and presentation need refinement.
7. Reframing does not provide robust subject tracking.
8. The system has not been validated across diverse video genres.
9. Reference-video understanding and natural-language instructions are not fully implemented.
10. Automated quality evaluation of the output is still missing.

---

## Current Project Status

| Area | Status |
|---|---|
| Video ingestion and frame extraction | Implemented |
| Speech transcription | Implemented |
| Visual intelligence and timeline | Implemented |
| Audio intelligence | Implemented |
| Audio-visual alignment | Implemented |
| Editing decision engine | V1 implemented, proposes only |
| Caption rendering | V1 implemented, needs refinement |
| Audio enhancement | V1 implemented |
| Pause removal | V1 implemented |
| Smart reframing | Baseline built, evaluation pending |
| Natural-language instructions | Planned |
| Reference-video analysis | Planned |
| User-facing application | Planned |
| License | Not yet specified |

This table describes the documented state of the project, not a live test of every module.

---

## Roadmap

### Phase 1: Functional editing brain

- [x] Video ingestion and frame extraction
- [x] Speech transcription
- [x] Visual intelligence and global timeline
- [x] Audio intelligence
- [x] Audio-visual alignment
- [x] Editing decision engine V1
- [x] Caption rendering V1
- [x] Audio enhancement V1
- [x] Pause removal V1
- [ ] Smart reframing V1 evaluation

### Phase 2: Editing intelligence

- [ ] Natural-language instruction interpretation
- [ ] Better prioritization of editing decisions
- [ ] Context-aware cuts
- [ ] Improved pacing and transitions
- [ ] Color correction and stabilization
- [ ] Thumbnail generation
- [ ] Reference-video analysis
- [ ] Stronger multimodal reasoning

### Phase 3: Autonomous editing

- [ ] Generate complete structured editing plans
- [ ] Execute multiple edits in one workflow
- [ ] Evaluate rendered outputs and detect mistakes
- [ ] Automatically revise poor results
- [ ] Preserve original files and keep edits reversible

### Phase 4: General-purpose video editing

- [ ] Talking-head videos
- [ ] Vlogs and travel videos
- [ ] Gaming and commentary
- [ ] Promotional and marketing videos
- [ ] Reaction videos
- [ ] Short-form social content

### Phase 5: User-facing application

- [ ] Video upload and YouTube URL ingestion
- [ ] Reference-video upload
- [ ] Natural-language editing interface
- [ ] Preview, approve, reject, and modify suggestions
- [ ] Rendering, export, and project history

---

## Engineering Principles

1. **Model specialization over model dependence:** each model does what it is best at.
2. **Evidence-driven editing:** decisions rest on audio, visual, temporal, and user-provided evidence.
3. **Execution matters:** a system that only describes edits is not enough, so it must perform them.
4. **Human control:** previews, approvals, and reversible edits are part of the long-term design.
5. **Continuous evaluation:** rendered videos must be watched, because technical success does not mean a good edit.
6. **Generalization:** the system must work across video types, not just one test video.

---

## Author

**Built by Rahman-Bolarinwa**, Machine Learning Engineer and Data Scientist, building practical AI systems from research to deployment.

- GitHub: [@Rbolarinwa-DS](https://github.com/Rbolarinwa-DS)
- Repository: [AI-VIDEO-EDITOR](https://github.com/Rbolarinwa-DS/AI-VIDEO-EDITOR)

---

## License

No license has been specified yet. All third-party models, libraries, and assets remain subject to their own licenses.

---

<p align="center">
  <strong>AI Video Editor</strong><br />
  Making video editing something you describe, not something you do by hand.
</p>