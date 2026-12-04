# Render BUILT DIFFERENT on a PC with an NVIDIA card (RTX 3060 Ti or similar)

This is the fastest way to render the film. The graphics card does the work, and there are no time limits or
disconnects as there are on Colab. You double-click one file. It renders every shot, then makes the film and the
PowerPoint.

## You need

- **Windows 10 or 11** and an **NVIDIA RTX card**. A 3060 Ti is plenty. Rendering each shot at 1080p used 2.4–3.4 GB in
  total, and about 5 GB for the shattering die (S12). The card has 8 GB, so close games and other heavy programs
  while it renders.
- An **up-to-date NVIDIA driver**: NVIDIA app → Drivers, or nvidia.com/drivers. Restart afterwards.
- **Blender 5.2**: https://www.blender.org/download/lts/ (5.2 LTS). The installer is fine, and so is the portable ZIP.
- About **15 GB of free disk**, and the internet the first time. The first run fetches about 100 MB of helpers.

## Steps

1. **Download the project:**
   https://github.com/tdryhf/Assembly/archive/refs/heads/ccr-75f9eb37-p8n7zc.zip
   Right-click it → **Extract All…**, and pick a short folder such as `C:\BD`.
2. Open `C:\BD\Assembly-ccr-75f9eb37-p8n7zc\built-different` and **double-click `RENDER_ON_PC.bat`**.
   If Windows says *"Windows protected your PC"*, click **More info → Run anyway**.
3. A black window opens. It finds Blender, fetches the helpers the first time, and starts rendering.
   Look for **`render device: OPTIX … RTX 3060 Ti`**, which means the card is doing the work. Each line then shows the
   frame, how much of the film is done and **about how many hours are left**.
4. **Leave it running.** The PC won't go to sleep while the window is open, though the screen may turn off.
5. When every shot is rendered, it makes the film and the PowerPoint and opens the folder:
   - `renders\film\built_different_hd.mp4`: the film, 1920×1080 with sound, 58 s.
   - `Class-8-I-Assembly-hd.pptx`: slide 1 is the film, full screen. It starts by itself and loops.

**To stop, close the window.** Double-click the file again later and it carries on from the next unfinished frame.

## Other qualities, or only some shots

Click the folder's address bar, type `cmd` and press Enter, then type one of these:

```
RENDER_ON_PC.bat final          the original 1080p setting, about twice as slow as hd
RENDER_ON_PC.bat preview        960×540, about 4× faster than hd
RENDER_ON_PC.bat hd s17 s18     only those shots; the film uses the old animatic for the rest
```

## How long?

I haven't timed it on a 3060 Ti. My rough expectation is **3–6 hours for hd**, while Colab's free T4 is guessed at
8–12. After a few frames the window shows the real time left. The smoky factory opening (S01) is one of the slowest
shots.

## If something goes wrong

- **`render device: CPU … WARNING`**: Blender isn't using the card. Update the NVIDIA driver, restart and run it again.
- **"Blender 5.2 was not found"**: drag `blender.exe` into the window and press Enter.
- **It stopped with an error**: double-click it again. It carries on, and a frame that was cut off is rendered again.
