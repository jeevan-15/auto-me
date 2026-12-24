"""Local Kokoro narration, word timings, captions, ambient music and loudness mastering."""
import json
import re
import subprocess

import numpy as np
import soundfile as sf

import config

SR = 24000


class Voice:
    def __init__(self):
        from kokoro_onnx import Kokoro
        model = config.MODEL_DIR / "kokoro-v1.0.onnx"
        voices = config.MODEL_DIR / "voices-v1.0.bin"
        if not model.exists() or not voices.exists():
            raise SystemExit(f"Voice model missing in {config.MODEL_DIR}. Run: python download_models.py")
        self.kokoro = Kokoro(str(model), str(voices))
        self.cache = {}

    def sentence(self, text: str, speed: float) -> np.ndarray:
        key = (text, round(speed, 3))
        if key not in self.cache:
            for attempt in range(3):
                try:
                    audio, rate = self.kokoro.create(text, voice=config.VOICE, speed=speed, lang=config.VOICE_LANG)
                    if rate != SR or len(audio) == 0:
                        raise RuntimeError("unexpected TTS output")
                    break
                except Exception as exc:
                    if attempt == 2:
                        raise RuntimeError(f"TTS failed on: {text[:80]!r}: {exc}") from exc
            self.cache[key] = np.asarray(audio, dtype=np.float32)
        return self.cache[key]


def split_sentences(text: str) -> list:
    parts = [p.strip() for p in re.split(r"(?<=[.!?])\s+", text.strip()) if p.strip()]
    out = []
    for part in parts:  # keep chunks short: better prosody and tighter caption sync
        words = part.split()
        while len(words) > 34:
            cut = next((i + 1 for i in range(30, 12, -1) if words[i].endswith((",", ";", ":"))), 26)
            out.append(" ".join(words[:cut]))
            words = words[cut:]
        out.append(" ".join(words))
    return out


def _word_weight(word: str) -> float:
    letters = len(re.sub(r"[^A-Za-z0-9]", "", word))
    digits = len(re.findall(r"\d", word))
    pause = 3.0 if word.endswith((",", ";", ":", "\u2014")) else 0.0
    return 2.0 + letters + 3.0 * digits + pause


def narrate(voice: Voice, scenes: list, speed: float) -> tuple:
    """scenes = [[(text, shot_type), ...], ...]. Returns (audio, beat_spans, scene_starts, words)."""
    chunks, spans, scene_starts, words, position = [], [], [], [], 0

    def silence(seconds):
        nonlocal position
        chunks.append(np.zeros(int(seconds * SR), dtype=np.float32))
        position += len(chunks[-1])

    for beats in scenes:
        scene_starts.append(position / SR)
        for b, (text, kind) in enumerate(beats):
            beat_start = position / SR
            if kind in ("twist", "myth") and position:
                silence(config.DRAMA_PAUSE)
            sentences = split_sentences(text)
            for i, sentence in enumerate(sentences):
                audio = voice.sentence(sentence, speed)
                start, duration = position / SR, len(audio) / SR
                tokens = sentence.split()
                weights = np.array([_word_weight(t) for t in tokens])
                edges = start + duration * np.concatenate([[0], np.cumsum(weights) / weights.sum()])
                words.extend((float(edges[j]), float(edges[j + 1]), t) for j, t in enumerate(tokens))
                chunks.append(audio)
                position += len(audio)
                if i < len(sentences) - 1:
                    silence(config.SENTENCE_PAUSE)
            silence(config.SCENE_PAUSE if b == len(beats) - 1 else config.BEAT_PAUSE)
            spans.append((beat_start, position / SR))
    return np.concatenate(chunks), spans, scene_starts, words


def envelope(audio: np.ndarray, fps: int) -> np.ndarray:
    """Loudness per video frame (0..1); drives Dr. Hugh's mouth and bounce."""
    step = SR / fps
    n = int(len(audio) / step) + 1
    env = np.array([np.sqrt(np.mean(audio[int(i * step):int((i + 1) * step)] ** 2))
                    if int(i * step) < len(audio) else 0.0 for i in range(n)])
    return np.clip(env / (np.percentile(env, 92) + 1e-9), 0, 1)


# ------------------------------------------------------------------ captions
def _stamp(t: float) -> str:
    cs = int(round(t * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def _safe(word: str) -> str:
    return word.replace("\\", "/").replace("{", "(").replace("}", ")")


def write_ass(words: list, path) -> None:
    """Kinetic captions: small word groups, the spoken word pops in colour."""
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {config.WIDTH}
PlayResY: {config.HEIGHT}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{config.CAPTION_FONT},68,&H00FAF2EC,&H00FFFFFF,&H00160A07,&H80000000,-1,0,0,0,100,100,0,0,1,5,2,2,120,120,40,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    groups, current = [], []
    for word in words:
        if current and (len(current) >= 5 or sum(len(w[2]) + 1 for w in current) + len(word[2]) > 32
                        or current[-1][2].endswith((".", "?", "!")) or word[0] - current[-1][1] > 0.2):
            groups.append(current)
            current = []
        current.append(word)
    if current:
        groups.append(current)
    lines = []
    for g, group in enumerate(groups):
        group_end = group[-1][1] + 0.12
        if g + 1 < len(groups):
            group_end = min(group_end, groups[g + 1][0][0])
        for i, (start, _, _) in enumerate(group):
            end = group[i + 1][0] if i + 1 < len(group) else group_end
            text = " ".join(
                (r"{\c&H5CD6FF&\fscx114\fscy114}" + _safe(w[2]) + r"{\r}") if j == i else _safe(w[2])
                for j, w in enumerate(group))
            lines.append(f"Dialogue: 0,{_stamp(start)},{_stamp(end)},Cap,,0,0,0,,{text}")
    path.write_text(header + "\n".join(lines) + "\n", encoding="utf-8")


# ------------------------------------------------------------------ music and sound effects
def _add(out, start, sound):
    i = max(0, int(start * SR))
    end = min(len(out), i + len(sound))
    if end > i:
        out[i:end] += sound[: end - i].astype(np.float32)


def _pluck(freq, length=0.5, decay=9.0):
    t = np.arange(int(length * SR)) / SR
    tone = np.sin(2 * np.pi * freq * t) + 0.35 * np.sin(2 * np.pi * freq * 3.98 * t) * np.exp(-18 * t)
    return tone * np.exp(-decay * t) * np.clip(t * 300, 0, 1)


def playful_track(seconds: float, seed: int) -> np.ndarray:
    """An original bouncy marimba loop, generated here so there is nothing to license."""
    rng = np.random.default_rng(seed)
    out = np.zeros(int(seconds * SR), dtype=np.float32)
    beat = 60 / float(rng.integers(100, 116))
    root = 220.0 * 2 ** (int(rng.integers(-3, 4)) / 12)
    scale = [0, 2, 4, 7, 9, 12, 14, 16]
    chords = [[0, -3, 5, 7], [0, 5, -3, 7], [0, 7, 9, 5]][int(rng.integers(3))]
    patterns = [[int(rng.integers(len(scale))) if rng.random() > 0.3 else None for _ in range(8)] for _ in range(4)]
    bar = 0
    while bar * beat * 4 < seconds:
        start = bar * beat * 4
        chord = chords[bar % 4]
        for eighth, note in enumerate(patterns[(bar // 2) % 4]):
            if note is not None and (bar // 8) % 4 != 3:  # drop the melody now and then to breathe
                _add(out, start + eighth * beat / 2, 0.55 * _pluck(root * 2 ** ((scale[note] + chord) / 12)))
        for k, offset in enumerate((0, 7, 0, 7)):
            _add(out, start + k * beat, 0.8 * _pluck(root / 2 * 2 ** ((chord + offset) / 12), 0.4, 7))
            tick = rng.standard_normal(int(0.05 * SR)) * np.exp(-np.arange(int(0.05 * SR)) / SR * 90)
            _add(out, start + k * beat + beat / 2, 0.12 * np.diff(tick, prepend=0))
        bar += 1
    return out / (np.abs(out).max() + 1e-9)


def _sweep(f0, f1, length, decay=0.0):
    t = np.arange(int(length * SR)) / SR
    phase = 2 * np.pi * np.cumsum(np.linspace(f0, f1, len(t))) / SR
    return np.sin(phase) * np.exp(-decay * t) * np.clip(t * 200, 0, 1) * np.clip((length - t) * 60, 0, 1)


def effect(name: str, seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    if name == "pop":
        return _sweep(900, 250, 0.09, 30)
    if name == "whoosh":
        n = int(0.28 * SR)
        noise = np.convolve(rng.standard_normal(n), np.ones(12) / 12, "same")
        return noise * np.sin(np.linspace(0, np.pi, n)) ** 2 * 1.4
    if name == "boing":
        t = np.arange(int(0.5 * SR)) / SR
        freq = 180 + 140 * np.exp(-4 * t) * np.sin(2 * np.pi * 14 * t)
        return np.sin(2 * np.pi * np.cumsum(freq) / SR) * np.exp(-5 * t)
    if name == "scratch":
        return np.concatenate([_sweep(1400, 200, 0.14), _sweep(200, 900, 0.1)]) * 0.7
    if name == "ding":
        return _pluck(1320, 0.9, 5) + 0.5 * _pluck(1980, 0.9, 7)
    if name == "drum":
        return np.concatenate([_sweep(160, 50, 0.16, 16), _sweep(160, 50, 0.16, 16), _sweep(120, 40, 0.5, 7)])
    return np.zeros(1)


def effects_track(seconds: float, events: list) -> np.ndarray:
    out = np.zeros(int(seconds * SR), dtype=np.float32)
    for i, (moment, name) in enumerate(events):
        _add(out, moment, effect(name, i) * 0.8)
    return out


def _run(cmd: list) -> str:
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg failed: {result.stderr[-2000:]}")
    return result.stderr


def master(voice_audio: np.ndarray, music: np.ndarray, effects: np.ndarray, work) -> str:
    """Duck music under the voice, then two-pass loudness normalise to -14 LUFS."""
    sf.write(work / "voice.wav", voice_audio, SR)
    sf.write(work / "music.wav", music * 0.15, SR)
    sf.write(work / "sfx.wav", effects * 0.22, SR)
    _run(["ffmpeg", "-y", "-i", str(work / "voice.wav"), "-i", str(work / "music.wav"), "-i", str(work / "sfx.wav"),
          "-filter_complex",
          "[0:a]highpass=f=60,acompressor=threshold=-18dB:ratio=2.5:attack=8:release=180,asplit=2[v][key];"
          "[1:a][key]sidechaincompress=threshold=0.03:ratio=5:attack=40:release=600[m];"
          "[v][m][2:a]amix=inputs=3:duration=first:normalize=0[out]",
          "-map", "[out]", "-ar", "48000", str(work / "mix.wav")])
    target = "loudnorm=I=-14:TP=-1.5:LRA=11"
    log = _run(["ffmpeg", "-hide_banner", "-i", str(work / "mix.wav"), "-af", target + ":print_format=json",
                "-f", "null", "-"])
    stats = json.loads(log[log.rindex("{"):log.rindex("}") + 1])
    second = (f"{target}:measured_I={stats['input_i']}:measured_TP={stats['input_tp']}:"
              f"measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}:"
              f"offset={stats['target_offset']}:linear=true")
    _run(["ffmpeg", "-y", "-i", str(work / "mix.wav"), "-af", second, "-ar", "48000", "-ac", "2",
          str(work / "normalised.wav")])
    # loudnorm can land a little off target; trim the remainder with a peak-limited gain
    log = _run(["ffmpeg", "-hide_banner", "-i", str(work / "normalised.wav"), "-af", "ebur128", "-f", "null", "-"])
    measured = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", log)[-1])
    gain = max(-6.0, min(6.0, -14.0 - measured))
    _run(["ffmpeg", "-y", "-i", str(work / "normalised.wav"), "-af",
          f"volume={gain:.2f}dB,alimiter=limit=0.84:level=false", "-ar", "48000", str(work / "final_audio.wav")])
    return str(work / "final_audio.wav")
