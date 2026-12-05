"""Voice (edge-tts, male), clean BGM (synthesized, copyright-free), noise-free mix."""
import asyncio
import subprocess
import wave

import numpy as np
import edge_tts

SR = 48000
TONES = {"serious": (-6, -4), "energetic": (6, 2), "storytelling": (-2, -1)}  # rate %, pitch Hz


def _ff(args):
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError("ffmpeg error: " + r.stderr)


def _read(path):
    with wave.open(str(path)) as w:
        assert w.getnchannels() == 1 and w.getframerate() == SR
        return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768


def _write(path, arr):
    data = (np.clip(arr, -1, 1) * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())


async def _tts_all(lines, voice, rate, pitch, workdir):
    sem = asyncio.Semaphore(5)

    async def one(i, text):
        mp3 = workdir / f"line{i}.mp3"
        async with sem:
            for k in range(5):
                try:
                    await edge_tts.Communicate(text, voice, rate=rate, pitch=pitch).save(str(mp3))
                    if mp3.stat().st_size > 1000:
                        return mp3
                except Exception:
                    await asyncio.sleep(2 + 2 * k)
        raise RuntimeError(f"TTS fail: line {i}")

    return await asyncio.gather(*[one(i, t) for i, t in enumerate(lines)])


def _trim(x):
    idx = np.where(np.abs(x) > 0.012)[0]
    if len(idx) == 0:
        return x
    a = max(0, idx[0] - int(0.02 * SR))
    b = min(len(x), idx[-1] + int(0.04 * SR))
    y = x[a:b].copy()
    f = int(0.008 * SR)  # tiny fades => no clicks/pops
    y[:f] *= np.linspace(0, 1, f)
    y[-f:] *= np.linspace(1, 0, f)
    return y


def _words(text, start, end):
    ws = text.split()
    weights = [len(w) + 1.5 for w in ws]
    tot, t, out = sum(weights), start, []
    for w, wt in zip(ws, weights):
        d = (end - start) * wt / tot
        out.append({"w": w, "start": round(t, 3), "end": round(t + d, 3)})
        t += d
    return out


def build_voice(lines, gaps, tone, cfg, workdir):
    base_rate, pitch = TONES[tone]
    lead = 0.3
    for bump in (0, 8, 16):
        rate = f"{base_rate + bump:+d}%"
        mp3s = asyncio.run(_tts_all(lines, cfg["voice"], rate, f"{pitch:+d}Hz", workdir))
        clips = []
        for i, mp3 in enumerate(mp3s):
            wav = workdir / f"line{i}.wav"
            _ff(["-i", str(mp3), "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", str(wav)])
            clips.append(_trim(_read(wav)))
        cursor, spans = lead, []
        for c, g in zip(clips, gaps):
            d = len(c) / SR
            spans.append((cursor, cursor + d))
            cursor += d + g
        total = cursor - gaps[-1] + 0.9
        print(f"[tts] rate {rate}: {total:.1f}s")
        if total <= cfg["max_sec"]:
            break
    buf = np.zeros(int(total * SR) + SR, dtype=np.float32)
    for c, (s0, _) in zip(clips, spans):
        i = int(s0 * SR)
        buf[i:i + len(c)] += c
    buf = buf[:int(total * SR)]
    raw = workdir / "voice_raw.wav"
    _write(raw, buf)
    voice = workdir / "voice.wav"
    # hiss/noise control: high-pass, gentle denoise, low-pass, compress, loudness normalize
    _ff(["-i", str(raw), "-af",
         "highpass=f=80,afftdn=nr=10:nf=-45,lowpass=f=11000,"
         "acompressor=threshold=-18dB:ratio=3:attack=10:release=120,"
         "loudnorm=I=-16:TP=-1.5:LRA=9", "-ar", str(SR), "-ac", "1", str(voice)])
    return voice, spans, total


def _hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


PROGS = {
    "serious": [(57, 60, 64), (53, 57, 60), (48, 52, 55), (55, 59, 62)],
    "storytelling": [(48, 52, 55), (55, 59, 62), (57, 60, 64), (53, 57, 60)],
    "energetic": [(52, 55, 59), (48, 52, 55), (55, 59, 62), (50, 54, 57)],
}


def synth_music(dur, tone, path):
    """Soft pad (+ light kick/pluck for energetic). Pure sine waves => no hiss, no copyright."""
    n = int(dur * SR)
    out = np.zeros(n + int(7 * SR))
    prog, seg, ov = PROGS[tone], 4.0, 1.0
    k = 0
    while k * seg < dur:
        chord = prog[k % len(prog)]
        m = int((seg + ov) * SR)
        tt = np.arange(m) / SR
        env = np.minimum(1, tt / 1.0) * np.minimum(1, (seg + ov - tt) / 1.0)
        sig = np.zeros(m)
        for note in chord:
            f = _hz(note)
            sig += np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(2 * np.pi * 2 * f * tt) \
                + 0.6 * np.sin(2 * np.pi * f * 1.004 * tt)
        sig += 1.2 * np.sin(2 * np.pi * _hz(chord[0] - 12) * tt)
        s0 = int(k * seg * SR)
        out[s0:s0 + m] += sig * env
        k += 1
    out = out[:n]
    t = np.arange(n) / SR
    out *= 0.9 + 0.1 * np.sin(2 * np.pi * 0.15 * t)
    out = out / (np.max(np.abs(out)) + 1e-9) * 0.4
    if tone == "energetic":
        beat = 60.0 / 104
        bt = 0.0
        step = 0
        while bt < dur:
            L = int(0.3 * SR)
            i = int(bt * SR)
            if i + L < n:
                tk = np.arange(L) / SR
                out[i:i + L] += np.sin(2 * np.pi * 60 * tk) * np.exp(-tk * 14) * 0.35
            if step % 2 == 1:
                chord = prog[int(bt // seg) % len(prog)]
                f = _hz(chord[(step // 2) % 3] + 12)
                L2 = int(0.4 * SR)
                if i + L2 < n:
                    tk = np.arange(L2) / SR
                    out[i:i + L2] += np.sin(2 * np.pi * f * tk) * np.exp(-tk * 7) * 0.08
            bt += beat / 2
            step += 1
    fi, fo = int(1.5 * SR), int(2.0 * SR)
    out[:fi] *= np.linspace(0, 1, fi)
    out[-fo:] *= np.linspace(1, 0, fo)
    _write(path, out * 0.9)


def _process(raw, workdir, light):
    voice = workdir / "voice.wav"
    if light:  # Gemini voice already clean: sirf rumble hatao + loudness
        af = "highpass=f=70,loudnorm=I=-16:TP=-1.5:LRA=9"
    else:
        af = ("highpass=f=80,afftdn=nr=10:nf=-45,lowpass=f=11000,"
              "acompressor=threshold=-18dB:ratio=3:attack=10:release=120,loudnorm=I=-16:TP=-1.5:LRA=9")
    _ff(["-i", str(raw), "-af", af, "-ar", str(SR), "-ac", "1", str(voice)])
    return voice


def make_audio(lines, gaps, tone, cfg, workdir, scenes_meta=None):
    import os
    voice = spans = total = None
    if scenes_meta and os.getenv("GEMINI_API_KEY") and cfg.get("tts_engine", "gemini") == "gemini":
        try:
            from .tts_gemini import build_voice_gemini
            raw, spans, total = build_voice_gemini(scenes_meta, len(lines), tone, cfg, workdir, cfg["max_sec"])
            voice = _process(raw, workdir, light=True)
            print("[tts] Gemini voice use hui")
        except Exception as ex:
            print("[tts] Gemini fail, edge-tts fallback:", str(ex)[:300])
            voice = None
    if voice is None:
        voice, spans, total = build_voice(lines, gaps, tone, cfg, workdir)
    music = workdir / "music.wav"
    synth_music(total, tone, music)
    mix = workdir / "mix.wav"
    # BGM halka + voice ke waqt auto-duck; final loudness normalize
    flt = ("[0:a]asplit=2[v1][v2];[1:a]volume=0.5[m];"
           "[m][v1]sidechaincompress=threshold=0.04:ratio=10:attack=15:release=350[duck];"
           "[v2][duck]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[out]")
    _ff(["-i", str(voice), "-i", str(music), "-filter_complex", flt, "-map", "[out]",
         "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(mix)])
    return mix, spans, total


def word_timings(text, start, end):
    return _words(text, start, end)
