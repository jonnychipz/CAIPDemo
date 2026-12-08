#!/usr/bin/env python3
"""Trusted Agents voice-over: records the pitch narration with Microsoft's natural neural voices and embeds it in the page.

Two narrators, one consistent experience (see VOICE-AND-SPEAKER-COACH.md):
  ava     en-US-AvaNeural     female, expressive and caring   Edge lists it as "Microsoft Ava Online (Natural)"
  andrew  en-US-AndrewNeural  male, warm and confident         Edge lists it as "Microsoft Andrew Online (Natural)"

The renderer writes the narration script into the page:
  <script type="application/json" id="ta-voice-script">{"v":2,"defaultLens":"biz","defaultVoice":"ava","voices":[...],"segments":[{"k":"key","t":"text","lens":"biz"}]}</script>
This script records each segment once per narrator and embeds one block per narrator:
  <script type="application/json" id="ta-voice-clips-ava">{"v":2,"voice":"ava","name":"en-US-AvaNeural","clips":{"key":{"d":12.4,"a":"<base64 mp3>","s":[[startMs,endMs,charStart,charEnd],...]}}}</script>
"s" holds the sentence timings the speaker coach uses to follow along (teleprompter, captions). Recordings play the same in
Edge, Chrome, Safari and Teams, even where the browser has no speech voices. A segment without a recording uses the same
narrator live where the browser has that natural voice (Edge), otherwise silent captions: never another or a robotic voice.

Recording backends (--backend, or the TA_VOICE_BACKEND environment variable; auto tries them in this order):
  azure  Azure AI Speech in your tenant: AZURE_SPEECH_KEY (or SPEECH_KEY) plus AZURE_SPEECH_REGION (or SPEECH_REGION). Recommended for
         real account content: the narration text stays in your Azure subscription. (No sentence timings; the player estimates them.)
  edge   the edge-tts package (pip install edge-tts): the public Microsoft Edge read-aloud service, the same voices Edge reads aloud
         with, with sentence timings. Fine for fictional samples; use azure for real customer content where policy requires it.
  cache  reuse recordings made earlier on this machine and record nothing new.
Every report states the coverage per narrator ("22 of 22 parts"); parts without a recording play live in Edge or as captions.

Usage:
  python -B <this script> page.html [--out voiced.html] [--voice both|ava|andrew] [--lens biz] [--rate +0%]
  python -B <this script> page.html --check     report segments, words, minutes, recorded narrators and estimated size
  python -B <this script> page.html --strip [--voice andrew]   remove recordings (all, or one narrator); the script stays
Exit codes: 0 done, 2 the page has no narration script, 3 nothing could be recorded (page left unchanged).
Renderers import it too: speech_text(), script_tag(), voice_html(), parse_voices(), CLIPS_BLOCK_RE, VOICES.
"""
import sys

sys.dont_write_bytecode = True

import argparse
import asyncio
import base64
import hashlib
import json
import os
import re
import tempfile
import time
import urllib.error
import urllib.request
from xml.sax.saxutils import escape as _xml_escape

VOICES = {
    "ava": {"id": "ava", "name": "en-US-AvaNeural", "label": "Ava", "gender": "female", "style": "Expressive, caring and friendly",
            "edge": "Microsoft Ava Online (Natural)"},
    "andrew": {"id": "andrew", "name": "en-US-AndrewNeural", "label": "Andrew", "gender": "male", "style": "Warm, confident and authentic",
               "edge": "Microsoft Andrew Online (Natural)"},
}
VOICE_ORDER = ["ava", "andrew"]
DEFAULT_VOICE_ID = "ava"
DEFAULT_VOICE = VOICES[DEFAULT_VOICE_ID]["name"]
VOICE_LABEL = "Microsoft neural voice"
MP3_BPS = 48000  # audio-24khz-48kbitrate-mono-mp3, what both backends return
SCRIPT_ID = "ta-voice-script"
CLIPS_ID = "ta-voice-clips"
_SCRIPT_RE = re.compile(r'<script type="application/json" id="%s">(.*?)</script>' % SCRIPT_ID, re.S)
# every recording block: v1 (id="ta-voice-clips") and v2 (id="ta-voice-clips-<voice>"); scanners must skip these
CLIPS_BLOCK_RE = re.compile(r'\n?<script type="application/json" id="ta-voice-clips(?:-[a-z0-9]+)?">.*?</script>', re.S)
_CLIPS_RE = CLIPS_BLOCK_RE

# Read-aloud fixes: stage directions out, symbols and short forms spoken the way a presenter says them
_SAY = [
    (r"\[(?:Click|click|Build|build)\s*\d+\]", " "), (r"\[[^\]]{0,40}\]", " "), (r"\((?:pause|beat|click|wait)[^)]*\)", " "),
    (r"https?://\S+", " "), (r"\*\*|__|`", ""), (r"\s*[\u00b7\u2022|]\s*", ", "), (r"\s+[\u2014\u2013]\s+", ", "),
    (r"\u2192|->", " to "), (r"\u2190|<-", " from "), (r"\s*&\s*", " and "), (r"\be\.g\.", "for example"), (r"\bi\.e\.", "that is"),
    (r"\bvs\.?(?=\s)", "versus"), (r"\bM365\b", "Microsoft 365"), (r"\bA2A\b", "agent to agent"), (r"\bN\s*[x\u00d7]\s*M\b", "N by M"),
    (r"(\d)\s*[x\u00d7]\b", r"\1 times"), (r"\bRLS\b", "row-level security"), (r"\bOLS\b", "object-level security"),
    (r"\bFinOps\b", "Fin Ops"), (r"\bSLA\b", "S L A"), (r"\bKPIs\b", "K P Is"), (r"\bKPI\b", "K P I"),
    (r"\bMCP\b", "M C P"), (r"\bAKS\b", "A K S"), (r"\bPHI\b", "P H I"), (r"\bSaaS\b", "sass"), (r"\bAgentCore\b", "Agent Core"),
    (r"\bGenAI\b", "gen A I"), (r"\bSQL\b", "sequel"),
    (r"#(\d)", r"number \1"), (r"\s{2,}", " "), (r"\s+([,.;:!?])", r"\1"), (r",\s*,", ","), (r"^[,\s]+", ""),
]


def speech_text(text):
    """Plain spoken text from a talk track: no click markers, stage directions, markup or symbols."""
    t = re.sub(r"<[^>]+>", " ", str(text or ""))
    for pat, rep in _SAY:
        t = re.sub(pat, rep, t)
    return t.strip()


def parse_voices(v):
    """'both' | 'ava' | 'andrew' | 'ava,andrew' | 'en-US-AndrewNeural' | list -> ['ava', 'andrew'] (known narrators, in order)."""
    if v is None or v == "":
        return []
    items = v if isinstance(v, (list, tuple)) else re.split(r"[,\s+]+", str(v))
    out = []
    for x in items:
        x = str(x).strip().lower()
        if not x or x == "none":
            continue
        if x in ("both", "all"):
            ids = VOICE_ORDER
        else:
            ids = [k for k, d in VOICES.items() if x in (k, d["name"].lower(), d["label"].lower())]
            if not ids:
                raise ValueError("unknown narrator '%s' (use ava, andrew or both)" % x)
        for i in ids:
            if i not in out:
                out.append(i)
    return [i for i in VOICE_ORDER if i in out]


def _voice_meta(vid):
    d = VOICES[vid]
    return {"id": vid, "label": d["label"], "name": d["name"], "gender": d["gender"], "style": d["style"]}


def script_tag(segments, default_lens=None, title=None, voices=None, default_voice=DEFAULT_VOICE_ID):
    """The narration script a renderer embeds. segments: [{"k": key, "t": text, "lens": lens}] (text is cleaned here)."""
    out, seen = [], set()
    for s in segments or []:
        k, t = str(s.get("k") or ""), speech_text(s.get("t"))
        if not k or not t or k in seen:
            continue
        seen.add(k)
        seg = {"k": k, "t": t}
        if s.get("lens"):
            seg["lens"] = str(s["lens"])
        if s.get("cue"):
            seg["cue"] = str(s["cue"])[:120]
        out.append(seg)
    vs = parse_voices(voices) if voices else list(VOICE_ORDER)
    dv = default_voice if default_voice in vs else (vs[0] if vs else DEFAULT_VOICE_ID)
    data = {"v": 2, "voice": VOICES[dv]["name"], "label": VOICE_LABEL, "defaultLens": default_lens or "", "defaultVoice": dv,
            "voices": [_voice_meta(v) for v in vs], "title": title or "", "segments": out}
    return '<script type="application/json" id="%s">%s</script>' % (SCRIPT_ID, _json_for_html(data))


def _json_for_html(o):
    return json.dumps(o, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/").replace("<!--", "<\\!--")


def read_script(html):
    m = _SCRIPT_RE.search(html)
    if not m:
        return None
    try:
        return json.loads(m.group(1).replace("<\\/", "</").replace("<\\!--", "<!--"))
    except ValueError:
        return None


def recorded_voices(html):
    """Narrators with embedded recordings: {'ava': clips, 'andrew': clips} (v1 blocks count as their voice)."""
    out = {}
    for m in re.finditer(r'<script type="application/json" id="ta-voice-clips(?:-([a-z0-9]+))?">(.*?)</script>', html, re.S):
        try:
            d = json.loads(m.group(2).replace("<\\/", "</"))
        except ValueError:
            continue
        vid = m.group(1) or d.get("voice") or ""
        vid = next((k for k, v in VOICES.items() if vid in (k, v["name"])), vid or DEFAULT_VOICE_ID)
        out[vid] = len(d.get("clips") or {})
    return out


def _cache_path(cache, voice, rate, text, ext):
    h = hashlib.sha1(("v2|%s|%s|%s" % (voice, rate, text)).encode("utf-8")).hexdigest()
    return os.path.join(cache, h + ext)


def _align(text, bounds):
    """Sentence boundaries [(offsetMs, durMs, sentence)] -> [[startMs, endMs, charStart, charEnd]] against the segment text."""
    out, pos = [], 0
    for o, d, s in bounds:
        s = (s or "").strip()
        i = text.find(s, pos) if s else -1
        if i < 0 and len(s) >= 16:
            i = text.find(s[:16], pos)
        if i < 0:
            i = pos
        j = min(len(text), i + len(s)) if s else i
        out.append([int(o), int(o + d), i, max(i, j)])
        pos = max(pos, j)
    return out


# ------------------------------------------------------------------------------------------------ backends
def _azure_creds():
    key = os.environ.get("AZURE_SPEECH_KEY") or os.environ.get("SPEECH_KEY")
    region = os.environ.get("AZURE_SPEECH_REGION") or os.environ.get("SPEECH_REGION")
    return (key, region) if key and region else (None, None)


def _azure_one(text, voice, rate):
    key, region = _azure_creds()
    ssml = ("<speak version='1.0' xmlns='http://www.w3.org/2001/10/synthesis' xml:lang='en-US'><voice name='%s'>"
            "<prosody rate='%s'>%s</prosody></voice></speak>") % (voice, rate, _xml_escape(text))
    req = urllib.request.Request("https://%s.tts.speech.microsoft.com/cognitiveservices/v1" % region, data=ssml.encode("utf-8"), method="POST",
                                 headers={"Ocp-Apim-Subscription-Key": key, "Content-Type": "application/ssml+xml",
                                          "X-Microsoft-OutputFormat": "audio-24khz-48kbitrate-mono-mp3", "User-Agent": "trusted-agents-voice"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read(), []


async def _edge_one(text, voice, rate):
    import edge_tts  # optional dependency
    buf, bounds = bytearray(), []
    try:
        com = edge_tts.Communicate(text, voice, rate=rate, boundary="SentenceBoundary")
    except TypeError:  # older edge-tts without the boundary option
        com = edge_tts.Communicate(text, voice, rate=rate)
    async for ch in com.stream():
        if ch.get("type") == "audio":
            buf += ch["data"]
        elif ch.get("type") in ("SentenceBoundary", "WordBoundary"):
            bounds.append((ch.get("offset", 0) / 10000.0, ch.get("duration", 0) / 10000.0, ch.get("text", ""), ch.get("type")))
    sent = [(o, d, t) for o, d, t, ty in bounds if ty == "SentenceBoundary"]
    return bytes(buf), sent


BACKEND_ENV = "TA_VOICE_BACKEND"  # auto | azure | edge | cache


def backend_policy(backend="auto"):
    """The backend actually allowed: an explicit argument wins, else TA_VOICE_BACKEND, else auto.
    azure = Azure AI Speech in your tenant only (recommended for real account content); edge = the public Microsoft Edge read-aloud
    service only; cache = reuse earlier recordings, record nothing new; auto = azure when configured, else edge."""
    b = (backend or "auto").lower()
    if b == "auto":
        b = (os.environ.get(BACKEND_ENV) or "auto").strip().lower()
    return b if b in ("auto", "azure", "edge", "cache") else "auto"


def available_backends(backend="auto"):
    pol = backend_policy(backend)
    out = []
    if pol in ("auto", "azure") and _azure_creds()[0]:
        out.append("azure")
    if pol in ("auto", "edge"):
        try:
            import importlib.util
            if importlib.util.find_spec("edge_tts"):
                out.append("edge")
        except Exception:
            pass
    return out


def record(texts, voice=DEFAULT_VOICE, rate="+0%", backend="auto", cache=None, workers=4, log=print):
    """Record each unique text with one narrator (an Azure voice name or a narrator id).
    Returns ({text: (mp3 bytes, sentence timings)}, backend used or None, [errors])."""
    if voice in VOICES:
        voice = VOICES[voice]["name"]
    cache = cache or os.path.join(tempfile.gettempdir(), "ta-voice-cache")
    os.makedirs(cache, exist_ok=True)
    pol = backend_policy(backend)
    order = available_backends(pol)
    todo, got, errs, used = [], {}, [], None
    for t in dict.fromkeys(texts):
        p, pj = _cache_path(cache, voice, rate, t, ".mp3"), _cache_path(cache, voice, rate, t, ".json")
        if os.path.isfile(p) and os.path.getsize(p) > 1000 and os.path.isfile(pj):
            with open(p, "rb") as f, open(pj, encoding="utf-8") as fj:
                got[t] = (f.read(), json.load(fj))
            used = used or "cache"
        else:
            todo.append(t)
    for be in order:
        if not todo:
            break
        log("recording %d segment(s) with %s via %s" % (len(todo), voice, be))
        done = _record_with(be, todo, voice, rate, workers, errs)
        for t, (b, bounds) in done.items():
            got[t] = (b, bounds)
            with open(_cache_path(cache, voice, rate, t, ".mp3"), "wb") as f:
                f.write(b)
            with open(_cache_path(cache, voice, rate, t, ".json"), "w", encoding="utf-8") as f:
                json.dump(bounds, f)
        if done:
            used = be
        todo = [t for t in todo if t not in done]
    if todo and not order:
        pol = backend_policy(backend)
        if pol == "cache":
            errs.append("%d part(s) not in the cache (TA_VOICE_BACKEND=cache records nothing new)" % len(todo))
        elif pol == "azure":
            errs.append("Azure AI Speech is required (TA_VOICE_BACKEND=azure): set AZURE_SPEECH_KEY and AZURE_SPEECH_REGION")
        else:
            errs.append("no recording backend: set AZURE_SPEECH_KEY and AZURE_SPEECH_REGION (recommended for real account content), or pip install edge-tts")
    return got, used, errs


def _record_with(be, todo, voice, rate, workers, errs):
    done = {}
    if be == "azure":
        for t in todo:
            for attempt in range(3):
                try:
                    b, bounds = _azure_one(t, voice, rate)
                    if len(b) > 1000:
                        done[t] = (b, bounds)
                        break
                except (urllib.error.URLError, OSError) as e:
                    if attempt == 2:
                        errs.append("azure: %s" % e)
                    time.sleep(1.5 * (attempt + 1))
        return done

    async def run():
        sem = asyncio.Semaphore(max(1, workers))

        async def one(t):
            async with sem:
                for attempt in range(3):
                    try:
                        b, bounds = await _edge_one(t, voice, rate)
                        if len(b) > 1000:
                            done[t] = (b, bounds)
                            return
                    except Exception as e:  # network or service errors
                        if attempt == 2:
                            errs.append("edge: %s" % e)
                    await asyncio.sleep(1.5 * (attempt + 1))
        await asyncio.gather(*(one(t) for t in todo))
    try:
        asyncio.run(run())
    except Exception as e:
        errs.append("edge: %s" % e)
    return done


# ------------------------------------------------------------------------------------------------ the page
def voice_html(html, lens=None, voice=None, rate="+0%", backend="auto", cache=None, workers=4, log=print, voices=None):
    """Record the page's narration with one or both narrators and embed it. Returns (html, report).
    voices: 'both' | 'ava' | 'andrew' | list (default: both). `voice` is the older single-narrator argument."""
    sc = read_script(html)
    if not sc:
        return html, {"ok": False, "reason": "no narration script (%s) in the page" % SCRIPT_ID}
    vids = parse_voices(voices if voices is not None else (voice or "both")) or [DEFAULT_VOICE_ID]
    lenses = [x.strip() for x in str(lens or sc.get("defaultLens") or "").split(",") if x.strip()]
    pick_all = not lenses or lenses == ["all"]
    segs = [s for s in sc.get("segments") or [] if s.get("t") and (pick_all or not s.get("lens") or s.get("lens") in lenses)]
    rep = {"ok": False, "voices": {}, "segments": len(segs), "lenses": ["all"] if pick_all else lenses, "errors": []}
    tags = {}
    for vid in vids:
        audio, used, errs = record([s["t"] for s in segs], VOICES[vid]["name"], rate, backend, cache, workers, log)
        clips, secs, size = {}, 0.0, 0
        for s in segs:
            got = audio.get(s["t"])
            if not got:
                continue
            b, bounds = got
            d = round(len(b) * 8 / MP3_BPS, 2)
            c = {"d": d, "a": base64.b64encode(b).decode("ascii")}
            if bounds:
                c["s"] = _align(s["t"], bounds)
            clips[s["k"]] = c
            secs += d
            size += len(b)
        rep["voices"][vid] = {"name": VOICES[vid]["name"], "backend": used, "recorded": len(clips), "missing": len(segs) - len(clips),
                              "coverage": "%d of %d parts" % (len(clips), len(segs)), "complete": len(clips) == len(segs),
                              "minutes": round(secs / 60, 1), "audioMB": round(size / 1048576, 2), "embeddedMB": round(size * 4 / 3 / 1048576, 2),
                              "timed": sum(1 for c in clips.values() if c.get("s"))}
        rep["errors"] += errs[:3]
        if clips:
            data = {"v": 2, "voice": vid, "name": VOICES[vid]["name"], "label": VOICES[vid]["label"], "gender": VOICES[vid]["gender"],
                    "format": "audio/mpeg", "recorded": time.strftime("%Y-%m-%d"), "clips": clips}
            tags[vid] = '<script type="application/json" id="%s-%s">%s</script>' % (CLIPS_ID, vid, _json_for_html(data))
    rep["ok"] = bool(tags)
    rep["complete"] = bool(vids) and all(v.get("complete") for v in rep["voices"].values())
    rep["backendPolicy"] = backend_policy(backend)
    rep["summary"] = "; ".join("%s %s%s" % (VOICES[v]["label"], r["coverage"], "" if r["complete"] else " (the rest plays live in Edge or as captions)")
                               for v, r in rep["voices"].items())
    rep["embeddedMB"] = round(sum(v["embeddedMB"] for v in rep["voices"].values()), 2)
    if not tags:
        return html, rep
    html = strip_clips(html, list(tags))
    i = html.lower().rfind("</body>")
    block = "\n".join(tags[v] for v in VOICE_ORDER if v in tags) + "\n"
    html = (html[:i] + block + html[i:]) if i >= 0 else (html + block)
    return html, rep


def strip_clips(html, voices=None):
    """Remove recordings: every block, or only the given narrators (a v1 block counts as Ava's)."""
    if not voices:
        return CLIPS_BLOCK_RE.sub("", html)
    vids = set(parse_voices(voices))

    def keep(m):
        mm = re.match(r'\n?<script type="application/json" id="ta-voice-clips(?:-([a-z0-9]+))?">', m.group(0))
        vid = (mm.group(1) if mm else None) or DEFAULT_VOICE_ID
        return "" if vid in vids else m.group(0)
    return CLIPS_BLOCK_RE.sub(keep, html)


def check(html):
    sc = read_script(html)
    if not sc:
        return {"ok": False, "reason": "no narration script"}
    by = {}
    for s in sc.get("segments") or []:
        b = by.setdefault(s.get("lens") or "-", {"segments": 0, "words": 0})
        b["segments"] += 1
        b["words"] += len(s["t"].split())
    for b in by.values():
        b["minutes"] = round(b["words"] / 150, 1)
        b["estMBPerVoice"] = round(b["minutes"] * 60 * MP3_BPS / 8 * 4 / 3 / 1048576, 1)
    rv = recorded_voices(html)
    return {"ok": True, "v": sc.get("v", 1), "defaultLens": sc.get("defaultLens"), "defaultVoice": sc.get("defaultVoice", DEFAULT_VOICE_ID),
            "voices": [v.get("id") for v in sc.get("voices") or []] or [DEFAULT_VOICE_ID], "lenses": by, "recorded": rv,
            "backends": available_backends()}


def main():
    ap = argparse.ArgumentParser(description="Record and embed the Ava and Andrew voice-over in a Trusted Agents page")
    ap.add_argument("page")
    ap.add_argument("--out")
    ap.add_argument("--voice", default="both", help="both (default), ava or andrew")
    ap.add_argument("--lens", help="lens(es) to record, comma separated, or 'all' (default: the page's default lens)")
    ap.add_argument("--rate", default="+0%")
    ap.add_argument("--backend", default="auto", choices=["auto", "azure", "edge", "cache"])
    ap.add_argument("--cache")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--strip", action="store_true")
    a = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    with open(a.page, encoding="utf-8") as f:
        html = f.read()
    if a.check:
        r = check(html)
        print(json.dumps(r, indent=2))
        return 0 if r.get("ok") else 2
    out = a.out or a.page
    if a.strip:
        with open(out, "w", encoding="utf-8", newline="\n") as f:
            f.write(strip_clips(html, None if a.voice in ("both", "all") else a.voice))
        print("removed recordings:", out)
        return 0
    if not read_script(html):
        print("No narration script in the page.")
        return 2
    new, rep = voice_html(html, a.lens, rate=a.rate, backend=a.backend, cache=a.cache, workers=a.workers, voices=a.voice)
    print(json.dumps(rep, indent=2))
    if not rep.get("ok"):
        print("Nothing recorded; the page keeps the live natural voice (Edge) and captions elsewhere.")
        return 3
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(new)
    print("voiced:", out, "(%.1f MB)" % (os.path.getsize(out) / 1048576))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
