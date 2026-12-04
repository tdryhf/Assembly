"""
ff.py : where ffmpeg is, for the tools that encode or read video.
FFMPEG=/path/to/ffmpeg wins, then ffmpeg on the PATH, then the copy that comes with `pip install imageio-ffmpeg`
(that is how RENDER_ON_PC.bat gets one on Windows without installing ffmpeg).
"""
import os, re, shutil, subprocess

_exe = None

def ffmpeg():
    global _exe
    if _exe is None:
        _exe = os.environ.get('FFMPEG') or shutil.which('ffmpeg')
        if not _exe:
            try:
                import imageio_ffmpeg
                _exe = imageio_ffmpeg.get_ffmpeg_exe()
            except ImportError:
                raise SystemExit('ffmpeg not found: install ffmpeg, or `pip install imageio-ffmpeg`, or set FFMPEG')
    return _exe

def duration(video):
    """the video's length in seconds, from ffmpeg's own report (no ffprobe needed)"""
    err = subprocess.run([ffmpeg(), '-hide_banner', '-i', video], capture_output=True, text=True, errors='replace').stderr
    m = re.search(r'Duration: (\d+):(\d+):([\d.]+)', err)
    if not m: raise SystemExit('cannot read the length of ' + video + '\n' + err[-1000:])
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
