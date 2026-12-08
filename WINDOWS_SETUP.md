# Running the simulation on Windows

Everything here is for a Windows 10 or Windows 11 PC. Nothing in the project
is Linux-only, but Python itself has to be installed the right way, and one
checkbox in the installer decides whether the window will open at all.

Total time: about ten minutes, most of it the download.

---

## 1. Install Python

Download the installer from <https://www.python.org/downloads/windows/>.
Use **Python 3.12 or newer**. (3.9 is the oldest version the code will run
on, but the newer installers are better behaved.)

When the installer opens, two things matter:

1. Tick **Add python.exe to PATH** at the bottom of the first screen.
   Without it, `python` will not be a recognised command.
2. Click **Customize installation** and make sure **tcl/tk and IDLE** stays
   ticked. That is Tkinter — the toolkit the simulation window is built
   from. It is ticked by default; do not untick it to save space.

Then **Install Now** and let it finish.

> The Microsoft Store version of Python also works, but it sandboxes file
> access in ways that confuse virtual environments. The python.org
> installer is the one to use.

Check it worked. Open **PowerShell** (Start menu → type `powershell`) and
run:

```powershell
py --version
py -c "import tkinter; print('tkinter ok')"
```

You should see a version number and `tkinter ok`. If the second command
fails, see [Problems](#problems) below.

---

## 2. Get the project

If you have Git:

```powershell
cd $HOME\Documents
git clone <the repository URL>
cd Physics102L
```

If you do not have Git, download the repository as a ZIP from GitHub
(green **Code** button → **Download ZIP**), right-click it →
**Extract All**, and `cd` into the extracted folder.

> Keep the folder somewhere plain, like `Documents\Physics102L`. Putting it
> inside a synced OneDrive folder sometimes makes Python fail to write its
> cache files while OneDrive has them locked.

---

## 3. Create the environment and install the libraries

From inside the project folder:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Your prompt should now start with `(.venv)`. That means the libraries
install into this project instead of your whole system.

If `Activate.ps1` is blocked with *"running scripts is disabled on this
system"*, allow it for this one window only:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\Scripts\Activate.ps1
```

Or use Command Prompt instead of PowerShell, where the file to run is
`.venv\Scripts\activate.bat`.

---

## 4. Run it

```powershell
python optics_simulation.py
```

The window opens on **Screen 2** with the ray diagram live. Drag the
**OBJECT DISTANCE** slider and watch the image move.

Two more commands, both of which work without opening a window:

```powershell
python optics_validation.py      # the seven physics tests, in the terminal
python make_optics_figures.py    # regenerates everything in figures_optics\
```

`optics_validation.py` prints `OVERALL: ALL TESTS PASSED` when the physics
is intact. Run it after you change anything in `optics_physics.py`.

---

## Every time you come back to the project

Only step 4 — plus activating the environment first:

```powershell
cd $HOME\Documents\Physics102L
.venv\Scripts\Activate.ps1
python optics_simulation.py
```

---

## Problems

**`python` is not recognized as an internal or external command**
PATH was not set during installation. Re-run the installer, choose
**Modify**, and tick *Add python.exe to PATH*. Then close and reopen
PowerShell — an open terminal keeps the old PATH.

**`ModuleNotFoundError: No module named 'tkinter'`**
Tcl/Tk was left out of the installation. Re-run the installer → **Modify**
→ tick **tcl/tk and IDLE** → **Next** → **Install**. No other step will fix
this; `pip install tkinter` does not exist, because Tkinter ships with
Python rather than from PyPI.

**`ModuleNotFoundError: No module named 'numpy'` or `'matplotlib'`**
The environment is not active, or step 3 was skipped. Check that your
prompt shows `(.venv)`, then re-run the `pip install` line.

**The first run takes 10–20 seconds and then works normally afterwards**
Matplotlib is building its font cache. Expected, once per machine.

**Text looks slightly soft or blurry**
Windows scales windows from programs that do not declare themselves
display-scaling aware, and Python's Tkinter does not. The layout is
correct, only the pixels are stretched. If it bothers you: right-click
`python.exe` → **Properties** → **Compatibility** → **Change high DPI
settings** → tick *Override high DPI scaling behaviour*, **Scaling
performed by: Application**.

**The window is too tall for my laptop screen**
It should not be — the window is capped to your screen size, the ray
diagram shrinks to fit, and the panels underneath grow a scrollbar when
they run out of room. If something is still cut off, say so and include
your screen resolution (Settings → System → Display), because that is a
layout bug worth fixing rather than working around.

**Windows Defender SmartScreen warns about the Python installer**
Normal for a freshly downloaded executable. Check the file came from
python.org, then **More info** → **Run anyway**.

---

## What is Windows-specific in the code

Almost nothing, and that is on purpose:

| Concern | How it is handled |
|---|---|
| Fonts | DejaVu does not exist on Windows. `resolve_fonts()` in `optics_simulation.py` picks the first family the machine actually has — Segoe UI and Consolas on Windows — instead of letting Tk substitute a proportional face and break the report's columns. |
| Screen size | `fit_to_screen()` caps the window to the display; the diagram expands into whatever space the controls leave, and the control panels scroll if the screen is short. |
| Mouse wheel | Windows reports a wheel delta, X11 reports buttons 4 and 5. `ScrollColumn._wheel` accepts both. |
| File paths | Every path is built with `os.path.join`, so backslashes are never assumed either way. |
| Text encoding | All source and all output is plain ASCII, so no console code-page problems. |

**Not yet verified on Windows hardware.** The project was developed and
tested on Linux; the items above are written to Microsoft's documented
behaviour but nobody has run the window on Windows yet. Whoever does it
first: please report back, and attach a screenshot of Screen 2.
