# Virtual Air Canvas

Simple interactive app that turns your index fingertip into a virtual pen using your webcam.

Requirements
- Windows, Python 3.8+
- Webcam

Setup (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Run

```powershell
python virtual_air_canvas.py
```

Controls while running:
- c : clear canvas
- s : save canvas to captures/ as PNG
- 1,2,3,4 : change color
- e : toggle eraser
- q or ESC : quit

Notes and next steps
- This is a minimal prototype using MediaPipe Hands for fingertip detection and OpenCV for drawing.
- Improvements: multi-hand support, smoothing, brush size slider, gesture-based color palette, UI with tkinter or PyQt.
