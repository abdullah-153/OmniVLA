# OmniVLA — Executable Design Patterns Demo

Standalone Python demonstration of **three GoF design patterns** used in the **OmniVLA** FYP (*A Localized Multi-Agent Framework for Universal UI Automation through Visual Demonstration and Skill-Based Retrieval*):

1. **Observer Pattern** (`observer/subject.py`, `observer/observers.py`, `observer/events.py`)
2. **Adapter Pattern** (`adapter/vision_adapter.py`)
3. **Facade Pattern** (`facade/omni_vla_facade.py`)

## Requirements

- Python 3.10+ (standard library only — no GPU, no CUDA, no ML models, no API keys, no external packages).

## How to Run

### Option 1: Desktop GUI (`tkinter` — recommended for live viva demo)

```bash
cd design_patterns_demo
python gui_demo.py
```

### Option 2: Terminal / CLI Demo

```bash
cd design_patterns_demo
python main.py
```

Or from the repository root:

```bash
python design_patterns_demo/gui_demo.py
python design_patterns_demo/main.py
```
