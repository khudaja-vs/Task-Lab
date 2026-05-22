# TaskLabs - Smart Persistent Task Manager

A CLI task manager with **automatic urgency-based sorting** that persists data between runs.

## ✨ Killer Feature: Smart Urgency Scoring

Tasks are automatically sorted by an **urgency score** that combines:
- **Priority** (High > Medium > Low)
- **Age** (older tasks get a slight bump to prevent stagnation)

This means you always see what needs attention most, not just random order or simple priority.

## 🚀 How to Run

### Prerequisites
- Python 3.7 or higher (should be pre-installed on most systems)

### One-Command Run
```bash
python tasklabs.py
```

If your machine uses `python3` instead of `python`, run:

```bash
python3 tasklabs.py
```

The app stores tasks in `tasks.json` automatically in the same folder.
