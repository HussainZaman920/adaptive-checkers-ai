# Adaptive Checkers AI System

A dual implementation of an AI checkers project: a Python/Pygame desktop game and a standalone browser simulation, accompanied by the semester report, demo video, and hardware photos.

## Project contents

- `desktop/checkers_ai.py` — Python/Pygame implementation.
- `simulation/checkers.html` — self-contained browser-based game and AI simulation.
- `docs/project-report.pdf` — semester project report.
- `media/project-demo.mp4` — project demonstration video.
- `media/team-showcase.JPG` — team with the completed project.
- `media/board-showcase.jpg` and `media/board-detail.jpg` — physical checkerboard and electronics.

## Demonstration media

[Watch or download the project demo](media/project-demo.mp4).

![Team and physical project showcase](media/team-showcase.JPG)

![Checkerboard hardware close-up](media/board-detail.jpg)

The Tinkercad project is [available here](https://www.tinkercad.com/things/dmtNxwxDJZV). The edit/share code from the supplied URL is intentionally omitted from this public-facing project link.

## Features described in the project

- Human vs. bot, Q-learning, and bot-vs-bot modes.
- Minimax search with alpha-beta pruning and configurable difficulty.
- A Q-learning agent with self-play training.
- Mandatory-jump rules, multi-jump captures, king promotion, undo, pause, and draw detection.
- Live game status, move history, and AI evaluation information.

## Run the desktop version

1. Install Python 3 and the dependency listed in `requirements.txt`.
2. Run:

   ```sh
   python desktop/checkers_ai.py
   ```

## Run the browser simulation

Open `simulation/checkers.html` in a modern browser. It is self-contained; an internet connection is only needed for the optional web fonts.

## Repository notes

The desktop app and web simulation are separate implementations. The supplied `checkers (2).html` was byte-identical to the group simulation, so this repository keeps one canonical copy. The separate `checkers_ai.py` supplied on the Desktop was empty and is omitted.
