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

New controls and gestures:
- +/- : increase/decrease brush thickness
- Pinch (thumb + index close) : while pinched, move vertically to change brush size interactively
- Smoothing: fingertip movement is smoothed using an exponential moving average for steadier lines
 - u : undo last stroke
 - y : redo last undone stroke

Note: strokes are stored as sequences of points; saving the canvas with 's' writes the composited image to `captures/`.

GUI controls (Tkinter)
- A small control window opens (if Tkinter is available) with buttons for colors, Eraser, Clear, Save, Undo and Redo, and a Brush size slider.
- If Tkinter isn't available, the app still runs and keyboard shortcuts still work.

Notes and next steps
- This is a minimal prototype using MediaPipe Hands for fingertip detection and OpenCV for drawing.
- Improvements: multi-hand support, smoothing, brush size slider, gesture-based color palette, UI with tkinter or PyQt.

Git / GitHub setup notes

- If you haven't pushed before, create a repository on GitHub and add it as a remote. In this project the remote is already set to:

	https://github.com/Vaish123-M/virtual-air-canvas.git

- Basic local workflow (PowerShell):

```powershell
git add .
git commit -m "describe your changes"
git push origin main
```

- Authentication options:
	- HTTPS with a Personal Access Token (PAT): generate a PAT in your GitHub account (with repo permissions) and use it when prompted for a password. On Windows you can cache credentials with the Git Credential Manager.
	- SSH: create an SSH keypair (ssh-keygen), add the public key to GitHub, then change remote URL to the SSH form:

```powershell
git remote set-url origin git@github.com:Vaish123-M/virtual-air-canvas.git
```

- If you need to set your commit identity locally:

```powershell
git config --local user.name "Your Name"
git config --local user.email "you@example.com"
```

