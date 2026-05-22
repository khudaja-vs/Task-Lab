# TaskLabs - Smart Persistent Task Manager

A CLI task manager with **automatic urgency-based sorting** that persists data between runs.

## ✨ Killer Feature: Smart Urgency Scoring

Tasks are automatically sorted by an **urgency score** that combines:
- **Priority** (High > Medium > Low)
- **Age** (older tasks get a slight bump to prevent stagnation)

This means you always see what needs attention most, not just random order or simple priority.

## 🚀 How to Run

### Prerequisites
- Python 3.7 or higher

### Run the web app
```bash
python tasklabs_web.py
```

Open your browser to:

```text
http://127.0.0.1:8000
```

### Optional CLI mode
You can still run the terminal version as well:

```bash
python tasklabs.py
```

The app stores tasks in `tasks.json` automatically in the same folder.
