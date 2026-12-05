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
    "serious": [(57, 60, 64), (53, 57, 60), (48, 52, 55), (55, 59, 62)],      # Am F C G
    "storytelling": [(48, 52, 55), (55, 59, 62), (57, 60, 64), (53, 57, 60)],  # C G Am F
    "energetic": [(52, 55, 59), (48, 52, 55), (55, 59, 62), (50, 54, 57)],    # Em C G D
}
BPM = {"serious": 84, "storytelling": 96, "energetic": 112}


def _add(buf, start_s, sig, gain=1.0):
    i = int(start_s * SR)
    if i < 0 or i >= len(buf):
        return
    n = min(len(sig), len(buf) - i)
    buf[i:i + n] += sig[:n] * gain


def _env(n, decay):
    return np.exp(-np.arange(n) / SR * decay)


def _hp(x):  # simple high-pass (difference)
    y = np.empty_like(x)
    y[0] = 0
    y[1:] = x[1:] - x[:-1]
    return y


def _lp(x, k):  # moving-average low-pass
    return np.convolve(x, np.ones(k) / k, mode="same")


def synth_music(dur, tone, path, seed=7):
    """Catchy beat: kick + clap + soft hat + bass + pad + pluck arp. Sab sine/short noise => copyright-free, voice ke niche duck hota hai."""
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    out = np.zeros(n + 6 * SR)
    prog, bpm = PROGS[tone], BPM[tone]
    beat = 60.0 / bpm
    bar = beat * 4
    # pad (soft)
    k, seg = 0, bar
    while k * seg < dur:
        chord = prog[k % len(prog)]
        m = int((seg + 0.6) * SR)
        tt = np.arange(m) / SR
        env = np.minimum(1, tt / 0.5) * np.minimum(1, (seg + 0.6 - tt) / 0.6)
        sig = sum(np.sin(2 * np.pi * _hz(nt) * tt) + 0.5 * np.sin(2 * np.pi * _hz(nt) * 1.003 * tt) for nt in chord)
        _add(out, k * seg, sig * env, 0.10)
        k += 1
    t = 0.0
    step = 0  # 16th-note steps
    sixt = beat / 4
    while t < dur:
        bar_i = int(t // bar) % len(prog)
        chord = prog[bar_i]
        s16 = step % 16
        # kick: beats 1,3 (serious/story) / every beat (energetic)
        if (s16 % 8 == 0) or (tone == "energetic" and s16 % 4 == 0):
            L = int(0.28 * SR)
            tk = np.arange(L) / SR
            freq = 48 + 90 * np.exp(-tk * 28)
            ph = 2 * np.pi * np.cumsum(freq) / SR
            _add(out, t, np.sin(ph) * np.exp(-tk * 11), 0.55)
        # clap on 2 and 4
        if s16 in (4, 12):
            L = int(0.16 * SR)
            _add(out, t, _hp(rng.standard_normal(L)) * _env(L, 22), 0.07)
        # soft hat on off-8ths
        if s16 % 4 == 2:
            L = int(0.05 * SR)
            _add(out, t, _hp(rng.standard_normal(L)) * _env(L, 80), 0.035)
        # bass: root on 1 and the "and" of 3
        if s16 in (0, 10):
            L = int(0.45 * SR)
            tb = np.arange(L) / SR
            _add(out, t, np.sin(2 * np.pi * _hz(chord[0] - 24) * tb) * _env(L, 5) * 1.0, 0.30)
        # pluck arp (16ths pattern on chord tones)
        if tone != "serious" or s16 % 2 == 0:
            if s16 % 2 == 0 or tone == "energetic":
                nt = chord[[0, 1, 2, 1][(s16 // 2) % 4]] + 12
                L = int(0.35 * SR)
                tp = np.arange(L) / SR
                sig = np.sin(2 * np.pi * _hz(nt) * tp) + 0.3 * np.sin(2 * np.pi * _hz(nt) * 2 * tp)
                _add(out, t, sig * _env(L, 9), 0.055)
        t += sixt
        step += 1
    out = out[:n]
    out = out / (np.max(np.abs(out)) + 1e-9) * 0.5
    fi, fo = int(1.2 * SR), int(2.0 * SR)
    out[:fi] *= np.linspace(0, 1, fi)
    out[-fo:] *= np.linspace(1, 0, fo)
    _write(path, out)


def _sfx(kind):
    rng = np.random.default_rng(3)
    if kind == "whoosh":
        L = int(0.42 * SR)
        x = rng.standard_normal(L)
        env = np.sin(np.linspace(0, np.pi, L)) ** 2
        return _lp(_hp(x) * env, 14) * 0.9
    if kind == "pop":
        L = int(0.12 * SR)
        tt = np.arange(L) / SR
        f = 260 + 700 * np.exp(-tt * 45)
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(L, 38) * 0.8
    if kind == "click":
        L = int(0.05 * SR)
        tt = np.arange(L) / SR
        return (np.sin(2 * np.pi * 1900 * tt) * _env(L, 110) + 0.4 * _hp(rng.standard_normal(L)) * _env(L, 220)) * 0.7
    if kind == "boom":
        L = int(0.9 * SR)
        tt = np.arange(L) / SR
        f = 40 + 110 * np.exp(-tt * 9)
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(L, 4.5) * 1.0
    if kind == "ding":
        L = int(0.7 * SR)
        tt = np.arange(L) / SR
        return (np.sin(2 * np.pi * 1318 * tt) + 0.6 * np.sin(2 * np.pi * 1976 * tt)) * _env(L, 6) * 0.5
    raise ValueError(kind)


def synth_sfx(dur, events, path):
    """events: [(time_sec, kind)] -> sfx track."""
    buf = np.zeros(int(dur * SR) + SR)
    cache = {}
    for ts, kind in events:
        if kind not in cache:
            cache[kind] = _sfx(kind)
        _add(buf, ts, cache[kind], 0.5)
    _write(path, buf[:int(dur * SR)] / max(1.0, float(np.max(np.abs(buf))) / 0.9))


def _process(raw, workdir, light):
    voice = workdir / "voice.wav"
    if light:  # Gemini voice already clean: sirf rumble hatao + loudness
        af = "highpass=f=70,loudnorm=I=-16:TP=-1.5:LRA=9"
    else:
        af = ("highpass=f=80,afftdn=nr=10:nf=-45,lowpass=f=11000,"
              "acompressor=threshold=-18dB:ratio=3:attack=10:release=120,loudnorm=I=-16:TP=-1.5:LRA=9")
    _ff(["-i", str(raw), "-af", af, "-ar", str(SR), "-ac", "1", str(voice)])
    return voice


def make_audio(lines, gaps, tone, cfg, workdir, scenes_meta=None, sfx_events=None):
    import os
    voice = spans = total = None
    if scenes_meta and os.getenv("GEMINI_API_KEY") and cfg.get("tts_engine", "gemini") == "gemini":
        try:
            from .tts_gemini import build_voice_gemini
            raw, spans, total = build_voice_gemini(scenes_meta, len(lines), tone, cfg, workdir, cfg["max_sec"])
            voice = _process(raw, workdir, light=True)
            print("[tts] Gemini voice use hui")
        except Exception as ex:
            if cfg.get("strict_voice", True):
                raise RuntimeError("Gemini voice fail (strict_voice=true, isliye voice badli nahi gayi): " + str(ex)[:300])
            print("[tts] Gemini fail, edge-tts fallback:", str(ex)[:300])
            voice = None
    if voice is None:
        voice, spans, total = build_voice(lines, gaps, tone, cfg, workdir)
    music = workdir / "music.wav"
    synth_music(total, tone, music)
    sfx = workdir / "sfx.wav"
    ev = sfx_events(spans, total) if callable(sfx_events) else (sfx_events or [])
    synth_sfx(total, ev, sfx)
    mix = workdir / "mix.wav"
    # BGM voice ke waqt auto-duck; SFX duck nahi hote; final loudness normalize
    flt = ("[0:a]asplit=2[v1][v2];[1:a]volume=0.55[m];"
           "[m][v1]sidechaincompress=threshold=0.04:ratio=10:attack=15:release=350[duck];"
           "[2:a]volume=0.8[s];"
           "[v2][duck][s]amix=inputs=3:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[out]")
    _ff(["-i", str(voice), "-i", str(music), "-i", str(sfx), "-filter_complex", flt, "-map", "[out]",
         "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(mix)])
    return mix, spans, total


def word_timings(text, start, end):
    return _words(text, start, end)
