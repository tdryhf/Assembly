# Render BUILT DIFFERENT on a free Google GPU, from your phone

Google Colab lends you a free graphics card (an NVIDIA T4) in the cloud. Your phone only shows the page. Blender runs
on Google's computer, and the frames and the finished film are saved to **your Google Drive**.

**Open the notebook:**
https://colab.research.google.com/github/tdryhf/Assembly/blob/ccr-75f9eb37-p8n7zc/built-different/colab/Render_BUILT_DIFFERENT.ipynb

## Before you start

- Use **Chrome**. If the page is cramped, tap Chrome's **⋮ → Desktop site**.
- Sign in with the Google account whose Drive should get the film. You need about **2 GB free** in that Drive.
- Put the phone **on charge**, and stop the screen turning off: **Settings → Display → Screen timeout → longest**.
  Or turn on **Stay awake** in Developer options, which keeps the screen on while charging.

## Steps

1. **Open the link.** If Colab warns *"This notebook was not authored by Google"*, tap **Run anyway**.
2. **Check that the runtime is a GPU:** **⋮ → Runtime → Change runtime type → T4 GPU → Save**. The notebook asks for
   one, so it's usually already set.
3. **Step 1 · Settings:** leave **Quality = hd**, which is 1080p and looks the same as final in about half the time.
   Choose **preview** (960×540, about 4× faster) if you're short on time.
4. **Tap ▶ on Step 2 · Set up.** A pop-up asks to connect Google Drive: tap **Connect to Google Drive**, pick your
   account and tap **Allow**. Then wait about 2 minutes. It ends with *"Ready. 0 of 1392 frames already rendered"*.
5. **Tap ▶ on Step 3 · Speed test** (optional, about 2 min). It prints how long one frame takes and an estimate for
   the whole film.
6. **Tap ▶ on Step 4 · Render.** A bold line shows the frame, the percentage and the hours left. Leave the tab open.
7. When it says **"All shots rendered"**, **tap ▶ on Step 5**. It makes the film and the PowerPoint, which takes about
   10–20 minutes.
8. **Get the results** in the Google Drive app → **BuiltDifferent → film**:
   - `built_different_hd.mp4`: the film, 1920×1080 with sound, 58 s, loops seamlessly.
   - `Class-8-I-Assembly-hd.pptx`: slide 1 is the film, full screen. It starts by itself and loops until you move on.

Instead of tapping each ▶, you can tap **⋮ → Runtime → Run all**. It runs steps 1–5 in order and makes the film at
the end.

## When it disconnects

Free Colab stops after a while: when it thinks nobody is watching, after about 12 hours at most, or when your daily
GPU time runs out (*"Cannot connect to GPU backend"*). **Nothing is lost.** Every finished frame is already in your
Drive.

To carry on, open the same link again and run steps 1, 2 and 4. Step 4 starts from the next unfinished frame.
If you changed **Quality**, choose the **same** one again. If there's no GPU, try again later, often the next day.

## How long?

Your phone isn't doing the work, so its speed doesn't matter. On the free T4 my rough guess is **8–12 hours for hd**
and **2–3 hours for preview**, usually spread over 2–3 sessions. Step 3 gives you the real figure. The smoky
factory opening (S01) is the slowest shot.

## Quick check without finishing

Run **Check progress** to see each shot's frame count. Run **Step 5** with *FILL_WITH_ANIMATIC* ticked to make a film
straight away: unfinished shots use the old animatic, so you can see the new shots in context.

## What's in your Drive

```
BuiltDifferent/
  renders/s01/hd/s01_hd.mp4 …     one video per finished shot (frames of the shot in progress are in png/)
  film/built_different_hd.mp4     the film
  film/Class-8-I-Assembly-hd.pptx the PowerPoint
```
Delete `BuiltDifferent/renders` once you have the film, if you want the space back.
