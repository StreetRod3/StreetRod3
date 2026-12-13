#!/usr/bin/env python3
"""Arrange Street Rod 1's PC speaker songs for a band, as multi-track General MIDI.

The radio's assets/music/sr1-N.mid are SR1's menu music as the speaker played it
(SRDecomp's sr1/tools/spk2mid.py --split, with one run of the chime in front):
one square-wave voice that flicks between a bass line and a melody, one interrupt
(1/72.83 s) a tick. This script takes one of them, drops the chime, and writes
reference/music/sr1/sr1-N-band.mid, a type 1 file with a track per instrument:

  * the speaker's line split by pitch into bass and lead, the lead's notes held
    up to the next one, and the bass's holes (where the lead took its slots)
    filled from the bar before when that bar has the same root;
  * the chords, one a bar, from the bass note on the bar's downbeat;
  * parts written over those chords (rhythm guitar, piano, organ, drums), each
    song saying which play where in its FORM.

Timing stays the game's: a tick is still one interrupt, and the file's PPQN is a
beat's interrupts, so a DAW's bars and beats line up. Vibrato and detune (the
source's pitch bends) are left out.

Usage:  arrange_sr1_music.py [--render] SONG [SONG ...]

--render also writes an .ogg next to each .mid (TiMidity++ with the FluidR3 GM
soundfont, then ffmpeg), for listening; the game does not play these.

Needs mido (pip install mido).
"""
import argparse
import os
import random
import subprocess
import sys
import tempfile

import mido

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = os.path.join(ROOT, "assets", "music", "sr1-{}.mid")
OUT_DIR = os.path.join(ROOT, "reference", "music", "sr1")
SOUNDFONT = "/usr/share/sounds/sf2/FluidR3_GM.sf2"
TIMER_HZ = 1193182 / 0x4000          # SR1's timer: a tick is one interrupt

# The chime that brings every song in (C6 A5 G5 F5 E5 C5 A6 G6 C7), three times.
CHIME = [84, 81, 79, 77, 76, 72, 93, 91, 96] * 3

# General MIDI programs (0-based) and drum keys.
UPRIGHT_BASS, TENOR_SAX, PIANO, ORGAN, OVERDRIVE_GTR, CLEAN_GTR = 32, 66, 0, 16, 29, 27
KICK, SNARE, HAT, RIDE, CRASH, TOM_HI, TOM_MID, TOM_LO = 36, 38, 42, 51, 49, 48, 45, 43
DRUMS = 9

DOM7 = (0, 4, 7, 10)


class Song:
    """How one song is laid out. step: ticks in a grid step; bar, beat: steps in a
    bar and a beat; split: the lowest note that is lead, not bass; form(bar, bars)
    returns the set of parts playing in a bar (bars: the song's bar count)."""

    def __init__(self, number, step, bar, beat, split, chord, form, title):
        self.number, self.step, self.bar, self.beat = number, step, bar, beat
        self.split, self.chord, self.form, self.title = split, chord, form, title


def boogie_form(bar, bars):
    """Song 2: a 12-bar blues twice a pass (the first without melody), three
    passes, then a two-bar tag and a stop. Each pass gets its own colour."""
    if bar >= 72:
        return {"bass", "guitar", "piano", "drums", "ending"}
    pas, chorus, inbar = bar // 24, (bar % 24) // 12, bar % 12
    parts = {"bass", "guitar", "drums"}
    if pas == 0 and chorus == 0 and inbar < 4:
        parts.add("intro")                       # kick and hats only
    if chorus == 1 or pas > 0:
        parts.add("piano")
    if chorus == 1:
        parts.add("lead")
    if pas == 1 and chorus == 0:
        parts.add("organ")
    if pas == 2:
        parts.add("ride")
        if chorus == 1:
            parts.add("lead_double")             # guitar an octave over the sax
    if inbar == 11:
        parts.add("fill")
    return parts


SONGS = {
    2: Song(2, step=6, bar=16, beat=4, split=60, chord=DOM7, form=boogie_form,
            title="Street Rod: song 2 (band arrangement)"),
}


def read_source(song):
    """[(start, length, note)] in steps from the song's first note, the chime dropped."""
    path = SOURCE.format(song.number)
    mid = mido.MidiFile(path)
    if len(mid.tracks) != 1:
        sys.exit(f"{path}: expected the speaker's one track")
    t, held, notes = 0, None, []
    for msg in mid.tracks[0]:
        t += msg.time
        if msg.type == "note_on" and msg.velocity:
            held = (t, msg.note)
        elif msg.type in ("note_off", "note_on") and held:
            notes.append((held[0], t - held[0], held[1]))
            held = None
    if [n for _, _, n in notes[:len(CHIME)]] != CHIME:
        sys.exit(f"{path}: does not open with the chime three times")
    notes = notes[len(CHIME):]
    start, s = notes[0][0], song.step
    off = [n for n in notes if (n[0] - start) % s or n[1] % s]
    if off:
        sys.exit(f"{path}: {len(off)} notes off the {s}-tick grid, first {off[0]}")
    return [((a - start) // s, d // s, n) for a, d, n in notes]


def split_voices(song, notes):
    bass = [n for n in notes if n[2] < song.split]
    lead = [n for n in notes if n[2] >= song.split]
    # The speaker cut the lead short to make room for the bass: hold each note
    # up to the next, but no longer than a beat (or its own length, if longer).
    held = []
    for i, (a, d, n) in enumerate(lead):
        nxt = lead[i + 1][0] if i + 1 < len(lead) else a + d
        held.append((a, max(d, min(nxt - a, song.beat)), n))
    return fill_bass(song, bass, lead), held


def fill_bass(song, bass, lead):
    """Where the lead took the bass's slots, play the bar before's bass there,
    if that bar has the same root."""
    by_bar = {}
    for a, d, n in bass:
        by_bar.setdefault(a // song.bar, []).append((a, d, n))
    out = list(bass)
    for a, _, _ in lead:
        b, pos = divmod(a, song.bar)
        prev = by_bar.get(b - 1)
        here = by_bar.get(b)
        if not prev or not here or prev[0][2] % 12 != here[0][2] % 12:
            continue
        if any(x[0] % song.bar == pos for x in here):
            continue
        for x in prev:
            if x[0] % song.bar == pos:
                out.append((a, x[1], x[2] + (here[0][2] - prev[0][2])))
    return sorted(set(out))


def chords(song, bass, bars):
    """{bar: root pitch class}: the bass note on the downbeat, or the bar before's."""
    roots, last = {}, 0
    first = {}
    for a, _, n in bass:
        first.setdefault(a // song.bar, (a % song.bar, n))
    for b in range(bars):
        if b in first and first[b][0] == 0:
            last = first[b][1] % 12
        roots[b] = last
    return roots


def voice(root, shape, low):
    """The chord's notes, each the first at or above low."""
    out = []
    for iv in shape:
        pc = (root + iv) % 12
        out.append(low + (pc - low) % 12)
    return sorted(out)


class Track:
    def __init__(self, name, channel, program):
        self.name, self.channel, self.program = name, channel, program
        self.notes = []                     # (start tick, length, note, velocity)

    def add(self, start, length, note, vel):
        self.notes.append((start, length, note, max(1, min(127, vel))))


def arrange(song, notes, rng):
    s, bar, beat = song.step, song.bar, song.beat
    bass, lead = split_voices(song, notes)
    end = max(a + d for a, d, _ in notes)
    bars = -(-end // bar)
    roots = chords(song, bass, bars)
    parts = {b: song.form(b, bars) for b in range(bars)}
    last_bar = max(a for a, _, _ in notes) // bar

    t_bass = Track("Upright bass", 0, UPRIGHT_BASS)
    t_lead = Track("Tenor sax", 1, TENOR_SAX)
    t_gtr = Track("Rhythm guitar", 2, OVERDRIVE_GTR)
    t_piano = Track("Piano", 3, PIANO)
    t_organ = Track("Organ", 4, ORGAN)
    t_lead2 = Track("Lead guitar", 5, CLEAN_GTR)
    t_drums = Track("Drums", DRUMS, 0)

    def vel(base, spread=6):
        return base + rng.randint(-spread, spread)

    for a, d, n in bass:
        if "bass" in parts[a // bar]:
            accent = 100 if a % beat == 0 else 84
            t_bass.add(a * s, d * s, n, vel(accent))
    for a, d, n in lead:
        p = parts[a // bar]
        if "lead" in p:
            t_lead.add(a * s, d * s, n, vel(100 if a % 4 == 2 else 92))
        if "lead_double" in p:
            t_lead2.add(a * s, d * s, n + 12, vel(84))

    for b in range(bars):
        p, root, t0 = parts[b], roots[b], b * bar * s
        stop = "ending" in p and b == last_bar
        hits = sorted({a % bar for a, _, _ in bass if a // bar == b}) if stop else None
        final = hits[-1] if hits else None
        if "guitar" in p:
            # Root and fifth, sixth, flat seventh, sixth: one a beat, each beat two
            # shuffled eighths (3 steps and 1), the boogie every rock and roll
            # guitar plays.
            low = 40 + (root - 40) % 12
            for k, top in enumerate((7, 9, 10, 9)):
                for off, ln, v in ((0, 3, 92), (3, 1, 78)):
                    pos = k * beat + off
                    if stop and pos >= final:
                        break
                    for n in (low, low + top):
                        t_gtr.add(t0 + pos * s, ln * s, n, vel(v))
        if "piano" in p:
            for pos in range(beat, bar, 2 * beat):          # beats 2 and 4
                if stop and pos >= final:
                    break
                for n in voice(root, song.chord, 58):
                    t_piano.add(t0 + pos * s, 2 * s, n, vel(80))
        if "organ" in p:
            for n in voice(root, song.chord, 55):
                t_organ.add(t0, bar * s, n, vel(62, 3))
        if "drums" in p:
            cymbal = RIDE if "ride" in p else HAT
            for k in range(bar // beat):
                for off, v in ((0, 88), (3, 62)):
                    pos = k * beat + off
                    if stop and pos >= final:
                        break
                    t_drums.add(t0 + pos * s, s, cymbal, vel(v))
            for pos in (0, 2 * beat):
                if not (stop and pos >= final):
                    t_drums.add(t0 + pos * s, s, KICK, vel(104))
            if "intro" not in p:
                for pos in (beat, 3 * beat):
                    if not (stop and pos >= final):
                        t_drums.add(t0 + pos * s, s, SNARE, vel(100))
            if "fill" in p:
                for pos, drum in ((11, SNARE), (12, TOM_HI), (13, TOM_HI),
                                  (14, TOM_MID), (15, TOM_LO)):
                    t_drums.add(t0 + pos * s, s, drum, vel(96))
            if b > 0 and ("fill" in parts[b - 1] or "intro" in parts[b - 1] and "intro" not in p):
                t_drums.add(t0, 2 * s, CRASH, vel(100))
        if stop:
            # Everyone on the last bass note, held to the end of the bar and one more.
            at, ln = t0 + final * s, (2 * bar - final) * s
            t_drums.add(at, ln, CRASH, 110)
            t_drums.add(at, s, KICK, 110)
            for n in voice(root, song.chord, 58):
                t_piano.add(at, ln, n, 96)
            low = 40 + (root - 40) % 12
            for n in (low, low + 7, low + 12):
                t_gtr.add(at, ln, n, 96)
            t_lead.add(at, ln, 60 + 12 + root % 12, 96)
            t_bass.notes = [x for x in t_bass.notes if x[0] < at]
            t_bass.add(at, ln, 36 + root % 12, 108)
    return [t for t in (t_bass, t_lead, t_lead2, t_gtr, t_piano, t_organ, t_drums) if t.notes]


def write(song, tracks, path):
    ppqn = song.beat * song.step                    # a beat's interrupts
    mid = mido.MidiFile(type=1, ticks_per_beat=ppqn)
    conductor = mido.MidiTrack()
    conductor.append(mido.MetaMessage("track_name", name=song.title, time=0))
    conductor.append(mido.MetaMessage("set_tempo", tempo=round(ppqn / TIMER_HZ * 1e6), time=0))
    conductor.append(mido.MetaMessage("time_signature", numerator=song.bar // song.beat,
                                      denominator=4, time=0))
    mid.tracks.append(conductor)
    for tr in tracks:
        events = [(0, 0, mido.MetaMessage("track_name", name=tr.name))]
        if tr.channel != DRUMS:
            events.append((0, 1, mido.Message("program_change", channel=tr.channel,
                                              program=tr.program)))
        for a, d, n, v in tr.notes:
            events.append((a + d, 2, mido.Message("note_off", channel=tr.channel, note=n)))
            events.append((a, 3, mido.Message("note_on", channel=tr.channel, note=n, velocity=v)))
        events.sort(key=lambda e: (e[0], e[1]))
        mt, last = mido.MidiTrack(), 0
        for t, _, msg in events:
            mt.append(msg.copy(time=t - last))
            last = t
        mid.tracks.append(mt)
    mid.save(path)
    return mid


def render(mid_path):
    ogg = os.path.splitext(mid_path)[0] + ".ogg"
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, "out.wav")
        subprocess.run(["timidity", "-x", f"soundfont {SOUNDFONT}", "-Ow", "-o", wav,
                        mid_path], check=True, stdout=subprocess.DEVNULL)
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", wav,
                        "-c:a", "libvorbis", "-q:a", "5", ogg], check=True)
    return ogg


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("songs", type=int, nargs="+", help=f"song numbers: {sorted(SONGS)}")
    ap.add_argument("--render", action="store_true", help="also write an .ogg of each")
    a = ap.parse_args()
    os.makedirs(OUT_DIR, exist_ok=True)
    for number in a.songs:
        if number not in SONGS:
            sys.exit(f"song {number} has no arrangement yet (have {sorted(SONGS)})")
        song = SONGS[number]
        notes = read_source(song)
        tracks = arrange(song, notes, random.Random(number))
        path = os.path.join(OUT_DIR, f"sr1-{number}-band.mid")
        mid = write(song, tracks, path)
        print(f"song {number}: {len(notes)} source notes -> "
              + ", ".join(f"{t.name} {len(t.notes)}" for t in tracks)
              + f"; {mid.length:.1f} s -> {os.path.relpath(path, ROOT)}")
        if a.render:
            print(f"  -> {os.path.relpath(render(path), ROOT)}")


if __name__ == "__main__":
    main()
