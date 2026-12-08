# Voice-over and speaker coach: the shared experience

One narration experience for every Trusted Agents page that tells the story: the 3D experience and the curated walkthrough (presenter guide and customer edition). Both engines use the same player and coach (`ta-voice-player.js`) and the same recorder (`ta_voice.py`, shipped as `scripts/ta3dx_voice.py` and `scripts/tacw_voice.py`). Never fork them; change the shared source and rebuild both engines.

## The narrators

| Narrator | Voice | Character | In Edge |
|---|---|---|---|
| **Ava** (default) | `en-US-AvaNeural`, female | Expressive, caring and friendly | "Microsoft Ava Online (Natural)" |
| **Andrew** | `en-US-AndrewNeural`, male | Warm, confident and authentic | "Microsoft Andrew Online (Natural)" |

Both are Microsoft natural neural voices from the Copilot voice family, so they read the same conversational talk tracks with the same pacing.

**Consistency rules**

1. **One narrator at a time, never mixed.** The presenter picks Ava or Andrew; every part plays in that voice. Switching restarts the current part in the new voice.
2. **Recorded first.** Embedded recordings sound the same in Edge, Chrome, Safari and Teams, even where the browser has no speech voices.
3. **Same voice live, or silent captions.** A part without a recording plays the same narrator live only where the browser has that natural voice (Edge). Otherwise it shows silent captions, sentence by sentence, for the reading time, and still moves on. It never falls back to another narrator or to a robotic desktop voice (David, Zira, Mark, eSpeak).
4. **Same words everywhere.** The narration is the talk track the presenter sees, cleaned for speech (`speech_text`: no click markers, symbols spoken as words, a shared pronunciation list). Customer editions narrate only customer-safe text, and the wording checks scan it like visible text.
5. **Natural flow.** Parts follow each other with a short breath (about 0.65 s). Agent runs, camera moves and tab tours finish before the narrator moves on. Talk tracks stay conversational, not slogans.

## What the page carries

- `#ta-voice-script` (v2): `segments` `[{k, t, lens, cue}]`, `defaultLens`, `defaultVoice`, `voices`, `title`.
  - Segment keys: `<scene or beat id>|<lens>|<part>`. Part `0` is when the scene opens; part `n` follows click or build `n`.
  - `cue` is the label of the click that follows the part, which the coach shows as "Then click: ...".
- `#ta-voice-clips-ava` and `#ta-voice-clips-andrew` (optional): `{clips: {key: {d, a, s}}}`.
  - `d` is seconds, `a` is base64 MP3, and `s` holds the sentence timings `[startMs, endMs, charStart, charEnd]`.
  - The old single `#ta-voice-clips` block counts as Ava's.
  - Scanners skip every recording block with `CLIPS_BLOCK_RE` (`id="ta-voice-clips(-<voice>)?"`).
- Size: about 0.46 MB per narrated minute per narrator. Two narrators double it, so record both for leave-behinds and a single narrator, or a shorter cut, where size matters.

## Surfaces (the same in both engines)

### 1. Voice button and voice bar (the audience view)

- Top-bar **Voice** button (speaker icon). Shortcuts: `A` plays or pauses the narration, `Shift+A` switches narrator.
- The bar holds:
  - play or pause
  - the narrator name, which switches between Ava and Andrew
  - the source: recorded, live, or captions only
  - progress, **Auto-advance**, speed (0.9×, 1×, 1.1× or 1.25×), **CC** and close
- **Captions** show the sentence being spoken, not the whole part. Neither the bar nor the captions may cover the stage's key content, the act stepper or the scene pill.

### 2. Speaker coach (presenter view)

The coach is mounted with `TAVoice.mountCoach(container, {onNext, titleAt, cueAt})`. It works the same inside the presenter view and on its second-screen window. Audio always plays from the main window; the second screen never plays sound.

The panel contains:
- **Narrator**: Ava and Andrew, each marked Recorded, Live in this browser, or Captions only.
- **Mode**:
  - **Narrate to the room**: the narrator presents and, with Auto-advance on, moves the run on. The presenter manages it from presenter view: play, pause, replay, stop, next part, speed and narrator. Pause for questions, then resume.
  - **Rehearse with the coach**:
    1. The narrator models the part (**Hear it first**, on by default).
    2. Then it's **Your turn**: the presenter says it, and a timer runs against the narrator's time.
    3. **Next part** logs the time and moves on.
    4. The rehearsal summary (parts, your total compared with the narrator's, the three parts you ran longest on) is kept in this browser for this file, and **Reset** clears it.
- **Teleprompter**: the previous, current (large) and next sentence, following the recording's sentence timings. During your turn it shows the whole part.
- **Progress**: part time, the narrator, and "part n of m" for the scene.
- **Cue**: "Then click: <label>", which turns amber as the part ends, so the presenter clicks on time.

### 3. The run itself

- In Narrate mode the narrator drives Next exactly like the presenter: builds first, then the next scene in the curated order (Organize Run in the walkthrough, the chosen path and room cut in the 3D experience).
- The engine's own autoplay timers yield while the narrator speaks; nothing advances twice.

## Builds

- **Flag:** `--voice ava | andrew | both | none` (default `none`; `both` embeds Ava and Andrew so the presenter can switch). `--voice-lens` chooses which lens or cut to record (default: the page's default).
- **Backends:**
  - **Azure AI Speech in your tenant** (`AZURE_SPEECH_KEY` and `AZURE_SPEECH_REGION`) is the recommended choice for real account content, because the narration text stays in your subscription. Its timings are estimated.
  - **The `edge-tts` package** uses the public Microsoft Edge read-aloud service, with sentence timings. Use it for fictional samples, or where your policy allows.
  - **Pin the choice** with `TA_VOICE_BACKEND=azure|edge|cache|auto`; `cache` reuses earlier recordings only. Every build reports coverage per narrator (for example "Ava 22 of 22 parts") and never claims a recording it doesn't have.
- **No backend:** the build exits 0, keeps the narration script (live narrator in Edge, captions elsewhere) and prints how to record later: `python -B scripts/<skill>_voice.py page.html --voice both`.
- **Intake question, asked up front by both skills:** "Narration: Ava, Andrew or both (switchable)? Embed the recording for a leave-behind?" Report the added size.

## Test contract (both engines)

- `TAVoice.qa()` returns:
  - `voices` with recorded counts
  - `voice`, `mode`, `phase`, `state`
  - `si` and `sentences` (the teleprompter)
  - `coaches` (mounted coach panels)
  - `rehearsal`
- **Check muted:**
  - Narrate auto-advances through at least 3 parts, including a build change and a scene change.
  - Switching narrator mid-part continues in the new voice.
  - Pause and resume work.
  - Rehearse moves model, then turn, then Next part, and is logged.
  - The coach paints in presenter view and on the second screen.
  - A page without recordings uses `captions` and never a robotic voice.
