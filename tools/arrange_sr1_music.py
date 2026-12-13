#!/usr/bin/env python3
"""Arrange Street Rod 1's PC speaker songs for a band, as multi-track General MIDI.

The radio's assets/music/sr1-N.mid are SR1's menu music as the speaker played it
(SRDecomp's sr1/tools/spk2mid.py --split, with one run of the chime in front):
one square-wave voice that flicks between a bass line and a melody, one interrupt
(1/72.83 s) a tick. This script takes one of them, drops the chime, and writes
reference/music/sr1/sr1-N-band.mid, a type 1 file with a track per instrument,
as a starting point to work on in a DAW:

  * the notes put on a clean sixteenth grid: each song's sixteenth is a whole or
    fractional number of interrupts (song 1's is 5 1/3: the game plays 5, 11, 16),
    and each gap is rounded to sixteenths, so the drift of the game's rounding
    is gone and the file's tempo is the song's;
  * the speaker's line split by pitch into bass and lead, the lead's notes held
    up to the next one, and the bass's holes (where the lead took its slots)
    filled from the bar before when that bar has the same root;
  * a chord a bar, its root the bass on the downbeat and its quality the one
    that fits the bar's notes best;
  * parts written over those chords (rhythm guitar, piano, organ, drums), each
    song's FORM saying which play in which section, with a marker per section.

Vibrato and detune (the source's pitch bends) are left out.

Usage:  arrange_sr1_music.py [--render] [--chords] [SONG ...]   (default: all)

--render also writes an .ogg next to each .mid (TiMidity++ with the FluidR3 GM
soundfont, then ffmpeg), for listening. --chords prints the chord a bar.

Needs mido (pip install mido).
"""
import argparse
import os
import random
import subprocess
import sys
import tempfile
from fractions import Fraction

import mido

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = os.path.join(ROOT, "assets", "music", "sr1-{}.mid")
OUT_DIR = os.path.join(ROOT, "reference", "music", "sr1")
SOUNDFONT = "/usr/share/sounds/sf2/FluidR3_GM.sf2"
TIMER_HZ = Fraction(1193182, 0x4000)     # SR1's timer: a source tick is one interrupt
PPQN = 96
STEP = PPQN // 4                         # a sixteenth
BAR, BEAT = 16, 4                        # in sixteenths: every song is in 4/4

# The chime that brings every song in (C6 A5 G5 F5 E5 C5 A6 G6 C7), three times.
CHIME = [84, 81, 79, 77, 76, 72, 93, 91, 96] * 3

# General MIDI programs (0-based) and drum keys.
PIANO, VIBES, ORGAN, NYLON, CLEAN_GTR, OVERDRIVE_GTR = 0, 11, 16, 24, 27, 29
UPRIGHT_BASS, ELECTRIC_BASS, TENOR_SAX = 32, 33, 66
KICK, SNARE, HAT, RIDE, CRASH, TOM_HI, TOM_MID, TOM_LO = 36, 38, 42, 51, 49, 48, 45, 43
DRUMS = 9

SHAPES = {"7": (0, 4, 7, 10), "": (0, 4, 7), "m": (0, 3, 7), "m7": (0, 3, 7, 10),
          "dim7": (0, 3, 6, 9), "6": (0, 4, 7, 9)}
NAMES = "C C# D Eb E F F# G Ab A Bb B".split()


class Song:
    """One song. unit: a sixteenth's interrupts in the source; split: the lowest
    note that is lead, not bass; bass_shift: semitones the bass is moved; pump:
    the source's bass trills octaves in sixteenths, played here as eighths on the
    low note; fill_from: how many bars back the bass is copied from where the
    lead took its slots; qualities: chord qualities to choose from, the first preferred;
    swing: eighths as 3 + 1 sixteenths (else 2 + 2); roots: "downbeat" when the
    bass's note on a bar's downbeat is its chord's root, "any" when the speaker
    puts passing notes there, so any of the bar's bass notes may be; fixed:
    {bar: (root pitch class, quality)} for a chord no rule finds; programs: the
    instruments;
    form: [(bars, label, parts)] in order, its bars adding up to the song's.

    Parts: bass, lead (the melody on the lead), lead_alt (on the second lead
    instead), lead_double (the second lead an octave over the first), guitar
    (boogie: root and fifth, sixth, flat seventh, sixth; chord stabs on a minor
    or diminished chord), piano (chords on 2 and 4), piano8 (chords on every
    eighth), organ (the chord held a bar), drums, ride (ride, not hats), intro
    (the section's first 4 bars without snare), ending (a band stop on the
    longest note of the song's last bar)."""

    def __init__(self, number, title, unit, split, form, bass_shift=0, pump=False, fill_from=1,
                 qualities=("7",), swing=False, roots="downbeat", fixed=None, programs=None):
        self.number, self.title, self.unit, self.split = number, title, Fraction(unit), split
        self.form, self.bass_shift, self.pump, self.fill_from = form, bass_shift, pump, fill_from
        self.qualities, self.swing, self.roots, self.fixed = qualities, swing, roots, fixed or {}
        self.programs = dict(bass=UPRIGHT_BASS, lead=TENOR_SAX, lead2=CLEAN_GTR,
                             guitar=OVERDRIVE_GTR, piano=PIANO, organ=ORGAN)
        self.programs.update(programs or {})


B = {"bass", "drums"}

SONGS = {
    1: Song(1, "Street Rod: song 1 (band arrangement)", "16/3", split=61, bass_shift=-12,
            qualities=("7", "dim7", "", "m"), roots="any",
            form=[(8, "A1", B | {"lead", "piano", "intro"}),
                  (8, "A2", B | {"lead", "piano", "guitar"}),
                  (8, "A3", B | {"lead", "piano", "guitar"}),
                  (8, "A1 again", B | {"lead_alt", "piano", "organ"}),
                  (8, "A2 again", B | {"lead_alt", "piano", "organ", "guitar"}),
                  (8, "A3 again", B | {"lead", "lead_double", "piano", "guitar", "ride",
                                       "ending"})]),
    2: Song(2, "Street Rod: song 2 (band arrangement)", 6, split=60, swing=True,
            form=[(12, "Chorus 1", B | {"guitar", "intro"}),
                  (12, "Chorus 2 (riff)", B | {"guitar", "piano", "lead"}),
                  (12, "Chorus 3", B | {"guitar", "piano", "organ"}),
                  (12, "Chorus 4 (riff)", B | {"guitar", "piano", "lead"}),
                  (12, "Chorus 5", B | {"guitar", "piano", "ride"}),
                  (12, "Chorus 6 (riff)", B | {"guitar", "piano", "lead", "lead_double", "ride"}),
                  (3, "Ending", B | {"guitar", "piano", "ending"})]),
    3: Song(3, "Street Rod: song 3 (band arrangement)", 6, split=65, bass_shift=-12,
            qualities=("", "m", "7", "6", "m7"), roots="any",
            programs=dict(lead=CLEAN_GTR, lead2=VIBES),
            form=[(8, "A", B | {"lead", "piano", "intro"}),
                  (6, "B", B | {"lead", "lead_double", "piano8"}),
                  (8, "A", B | {"lead", "piano", "organ"}),
                  (6, "B", B | {"lead", "lead_double", "piano8", "ride"}),
                  (2, "Ending", B | {"lead", "piano", "ending"})]),
    4: Song(4, "Street Rod: song 4 (band arrangement)", 5, split=62,
            form=[(12, "Chorus 1", B | {"lead", "guitar", "intro"}),
                  (12, "Chorus 2", B | {"lead_alt", "guitar", "piano", "organ"}),
                  (12, "Chorus 3", B | {"lead", "lead_double", "guitar", "piano", "ride"}),
                  (2, "Ending", B | {"lead", "guitar", "piano", "ending"})]),
    5: Song(5, "Street Rod: song 5 (band arrangement)", "14/3", split=60, pump=True, fill_from=12,
            fixed={48: (9, "7")},                # the stop's F#2 is a pickup to the A
            programs=dict(bass=ELECTRIC_BASS),
            form=[(12, "Riff", B | {"guitar", "intro"}),
                  (12, "Melody", B | {"guitar", "piano", "lead"}),
                  (12, "Riff", B | {"guitar", "piano", "organ"}),
                  (12, "Melody", B | {"guitar", "piano", "lead", "lead_double", "ride"}),
                  (1, "Ending", B | {"guitar", "piano", "ending"})]),
}


def read_source(song):
    """[(start, length, note)] in sixteenths from the song's first note, the chime dropped."""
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
    out, at = [], 0
    for i, (a, d, n) in enumerate(notes):
        if i:
            gap = (a - notes[i - 1][0]) / song.unit
            if abs(gap - round(gap)) > Fraction(3, 10):
                sys.exit(f"{path}: a gap of {a - notes[i - 1][0]} interrupts is off the "
                         f"{song.unit}-interrupt sixteenth")
            at += round(gap)
        out.append((at, max(1, round(d / song.unit)), n))
    return out


def split_voices(song, notes, parts):
    """(bass, lead). A lead-register note in a bar where no lead plays is the
    bass's, an octave down (song 5's riff reaches up there)."""
    leads = {"lead", "lead_alt", "lead_double"}
    bass, lead = [], []
    for a, d, n in notes:
        if n < song.split:
            bass.append((a, d, n))
        elif parts[a // BAR] & leads:
            lead.append((a, d, n))
        else:
            bass.append((a, d, n - 12))
    if song.pump:
        bass = unpump(bass)
    # The speaker cut the lead short to make room for the bass: hold each note
    # up to the next, but no longer than a beat (or its own length, if longer).
    held = []
    for i, (a, d, n) in enumerate(lead):
        nxt = lead[i + 1][0] if i + 1 < len(lead) else a + d
        held.append((a, max(d, min(nxt - a, BEAT)), n))
    bass = fill_bass(bass, lead, song.fill_from)
    return [(a, d, n + song.bass_shift) for a, d, n in bass], held


def unpump(bass):
    """Octaves trilled in sixteenths, as eighths on the low note."""
    out, i = [], 0
    while i < len(bass):
        a, d, n = bass[i]
        if (i + 1 < len(bass) and d == 1 and a % 2 == 0 and bass[i + 1][0] == a + 1
                and bass[i + 1][1] == 1 and abs(bass[i + 1][2] - n) == 12):
            out.append((a, 2, min(n, bass[i + 1][2])))
            i += 2
            continue
        out.append(bass[i])
        i += 1
    return out


def fill_bass(bass, lead, back):
    """Where the lead took the bass's slots, play the bass from back bars before
    there, if that bar starts on the same note."""
    by_bar = {}
    for a, d, n in bass:
        by_bar.setdefault(a // BAR, []).append((a, d, n))
    out = list(bass)
    for a, _, _ in lead:
        b, pos = divmod(a, BAR)
        prev, here = by_bar.get(b - back), by_bar.get(b)
        if not prev or not here or prev[0][2] % 12 != here[0][2] % 12:
            continue
        if any(x[0] % BAR == pos for x in here):
            continue
        for x in prev:
            if x[0] % BAR == pos:
                out.append((a, x[1], x[2]))
    return sorted(set(out))


def chords(song, notes, bass, bars):
    """[(root pitch class, quality)] a bar, the bar before's when the bass rests.
    Each root the song's rule allows (the bass's downbeat note, or any of the
    bar's bass notes) is tried with every quality the song allows: notes in the
    chord count for it and notes outside it against, by how long they sound in
    the bar; the bass's time on the root counts for it, and a quality later in
    the song's list costs a little."""
    out, last = [], (0, song.qualities[0])
    for b in range(bars):
        lo, hi = b * BAR, (b + 1) * BAR
        inbar = [x for x in bass if lo <= x[0] < hi]
        if b in song.fixed:
            last = song.fixed[b]
            out.append(last)
            continue
        if not inbar:
            out.append(last)
            continue
        down = [x[2] % 12 for x in inbar if x[0] == lo]
        allowed = down if song.roots == "downbeat" and down else {n % 12 for _, _, n in inbar}
        weight, on_root = [0] * 12, [0] * 12
        for a, d, n in notes:
            overlap = min(a + d, hi) - max(a, lo)
            if overlap > 0:
                weight[n % 12] += overlap
        for a, d, n in inbar:
            on_root[n % 12] += min(a + d, hi) - a
        best = None
        for root in allowed:
            for i, q in enumerate(song.qualities):
                pcs = {(root + iv) % 12 for iv in SHAPES[q]}
                s = sum(w if pc in pcs else -w for pc, w in enumerate(weight)) \
                    + on_root[root] - i / 2
                if best is None or s > best[0]:
                    best = (s, root, q)
        last = best[1:]
        out.append(last)
    return out


def voice(root, quality, low):
    """The chord's notes, each the first at or above low."""
    return sorted(low + ((root + iv) % 12 - low) % 12 for iv in SHAPES[quality])


class Track:
    def __init__(self, name, channel, program):
        self.name, self.channel, self.program = name, channel, program
        self.notes = []                     # (start step, length, note, velocity)

    def add(self, start, length, note, vel):
        self.notes.append((start, length, note, max(1, min(127, vel))))


def form_bars(song, bars):
    """[parts] a bar and [(bar, label)], from the song's form."""
    if sum(n for n, _, _ in song.form) != bars:
        sys.exit(f"song {song.number}: the form has {sum(n for n, _, _ in song.form)} "
                 f"bars, the song {bars}")
    parts, marks, at = [], [], 0
    for i, (n, label, p) in enumerate(song.form):
        marks.append((at, label))
        for k in range(n):
            q = set(p)
            if "intro" in q and k >= 4:
                q.discard("intro")
            if k == n - 1 and i + 1 < len(song.form):
                q.add("fill")
            if k == 0 and i > 0 or "intro" in p and k == 4:
                q.add("crash")
            parts.append(q)
        at += n
    return parts, marks


def arrange(song, notes, rng):
    end = max(a + d for a, d, _ in notes)
    bars = -(-end // BAR)
    parts, marks = form_bars(song, bars)
    bass, lead = split_voices(song, notes, parts)
    chart = chords(song, notes, bass, bars)
    last_bar = max(a for a, _, _ in notes) // BAR
    in_last = [x for x in notes if x[0] // BAR == last_bar]
    final = max(in_last, key=lambda x: (x[1], -x[0]))[0] % BAR
    eighth = (3, 1) if song.swing else (2, 2)
    p = song.programs

    t_bass = Track("Bass", 0, p["bass"])
    t_lead = Track("Lead", 1, p["lead"])
    t_lead2 = Track("Lead 2", 5, p["lead2"])
    t_gtr = Track("Rhythm guitar", 2, p["guitar"])
    t_piano = Track("Piano", 3, p["piano"])
    t_organ = Track("Organ", 4, p["organ"])
    t_drums = Track("Drums", DRUMS, 0)

    def vel(base, spread=6):
        return base + rng.randint(-spread, spread)

    def cut(b, pos):
        """Is this a slot after the stop, in the stop bar?"""
        return "ending" in parts[b] and b == last_bar and pos >= final

    for a, d, n in bass:
        if "bass" in parts[a // BAR] and not cut(a // BAR, a % BAR):
            t_bass.add(a, d, n, vel(100 if a % BEAT == 0 else 84))
    for a, d, n in lead:
        q = parts[a // BAR]
        if cut(a // BAR, a % BAR) and a % BAR > final:
            continue
        v = vel(100 if a % BEAT == 0 else 92)
        if "lead" in q:
            t_lead.add(a, d, n, v)
        if "lead_alt" in q:
            t_lead2.add(a, d, n, v)
        if "lead_double" in q:
            t_lead2.add(a, d, n + 12, vel(84))

    for b in range(bars):
        q, (root, quality), t0 = parts[b], chart[b], b * BAR
        if "guitar" in q:
            low = 40 + (root - 40) % 12
            boogie = quality in ("7", "", "6")
            for k, top in enumerate((7, 9, 10, 9)):
                for off, ln, v in ((0, eighth[0], 92), (eighth[0], eighth[1], 78)):
                    pos = k * BEAT + off
                    if cut(b, pos):
                        break
                    notes_ = (low, low + top) if boogie else voice(root, quality, 52)
                    for n in notes_:
                        t_gtr.add(t0 + pos, ln, n, vel(v if boogie else v - 10))
        if "piano" in q or "piano8" in q:
            hits = range(BEAT, BAR, 2 * BEAT) if "piano" in q else \
                [k * BEAT + o for k in range(BAR // BEAT) for o in (0, eighth[0])]
            for pos in hits:
                if cut(b, pos):
                    break
                ln = 2 if "piano" in q else eighth[pos % BEAT != 0]
                for n in voice(root, quality, 58):
                    t_piano.add(t0 + pos, ln, n, vel(80 if "piano" in q else 70))
        if "organ" in q:
            for n in voice(root, quality, 55):
                t_organ.add(t0, BAR, n, vel(62, 3))
        if "drums" in q:
            cymbal = RIDE if "ride" in q else HAT
            for k in range(BAR // BEAT):
                for off, v in ((0, 88), (eighth[0], 62)):
                    if not cut(b, k * BEAT + off):
                        t_drums.add(t0 + k * BEAT + off, 1, cymbal, vel(v))
            for pos in (0, 2 * BEAT):
                if not cut(b, pos):
                    t_drums.add(t0 + pos, 1, KICK, vel(104))
            if "intro" not in q:
                for pos in (BEAT, 3 * BEAT):
                    if not cut(b, pos):
                        t_drums.add(t0 + pos, 1, SNARE, vel(100))
            if "fill" in q:
                fill = ((11, SNARE), (12, TOM_HI), (13, TOM_HI), (14, TOM_MID), (15, TOM_LO)) \
                    if song.swing else \
                    ((10, SNARE), (11, SNARE), (12, TOM_HI), (13, TOM_HI), (14, TOM_MID), (15, TOM_LO))
                for pos, drum in fill:
                    t_drums.add(t0 + pos, 1, drum, vel(96))
            if "crash" in q:
                t_drums.add(t0, 2, CRASH, vel(100))
        if "ending" in q and b == last_bar:
            # Everyone on the last bar's longest note, held to the bar's end and one more.
            at, ln = t0 + final, 2 * BAR - final
            t_drums.add(at, ln, CRASH, 110)
            t_drums.add(at, 1, KICK, 110)
            if "piano" in q or "piano8" in q:
                for n in voice(root, quality, 58):
                    t_piano.add(at, ln, n, 96)
            if "guitar" in q:
                low = 40 + (root - 40) % 12
                for n in (low, low + 7, low + 12):
                    t_gtr.add(at, ln, n, 96)
            if not any(x[0] == at for x in t_lead.notes):
                t_lead.add(at, ln, 72 + root % 12 - (12 if root % 12 > 7 else 0), 96)
            t_bass.notes = [x for x in t_bass.notes if x[0] < at]
            t_bass.add(at, ln, 36 + root % 12 - (12 if root % 12 > 7 else 0)
                       + (12 if song.programs["bass"] == ELECTRIC_BASS else 0), 108)
    tracks = [t for t in (t_bass, t_lead, t_lead2, t_gtr, t_piano, t_organ, t_drums) if t.notes]
    return tracks, marks, chart


def write(song, tracks, marks, path):
    mid = mido.MidiFile(type=1, ticks_per_beat=PPQN)
    conductor = mido.MidiTrack()
    conductor.append(mido.MetaMessage("track_name", name=song.title, time=0))
    tempo = round(BEAT * song.unit / TIMER_HZ * 1_000_000)     # a beat's microseconds
    conductor.append(mido.MetaMessage("set_tempo", tempo=tempo, time=0))
    conductor.append(mido.MetaMessage("time_signature", numerator=4, denominator=4, time=0))
    last = 0
    for bar, label in marks:
        conductor.append(mido.MetaMessage("marker", text=label, time=bar * BAR * STEP - last))
        last = bar * BAR * STEP
    mid.tracks.append(conductor)
    for tr in tracks:
        events = [(0, 0, mido.MetaMessage("track_name", name=tr.name))]
        if tr.channel != DRUMS:
            events.append((0, 1, mido.Message("program_change", channel=tr.channel,
                                              program=tr.program)))
        for a, d, n, v in tr.notes:
            events.append(((a + d) * STEP, 2, mido.Message("note_off", channel=tr.channel, note=n)))
            events.append((a * STEP, 3, mido.Message("note_on", channel=tr.channel, note=n,
                                                     velocity=v)))
        events.sort(key=lambda e: (e[0], e[1]))
        mt, last = mido.MidiTrack(), 0
        for t, _, msg in events:
            mt.append(msg.copy(time=t - last))
            last = t
        mid.tracks.append(mt)
    mid.save(path)
    return mid, mido.tempo2bpm(tempo)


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
    ap.add_argument("songs", type=int, nargs="*", help=f"song numbers (default all: {sorted(SONGS)})")
    ap.add_argument("--render", action="store_true", help="also write an .ogg of each")
    ap.add_argument("--chords", action="store_true", help="print the chord a bar")
    a = ap.parse_args()
    os.makedirs(OUT_DIR, exist_ok=True)
    for number in a.songs or sorted(SONGS):
        if number not in SONGS:
            sys.exit(f"song {number} has no arrangement yet (have {sorted(SONGS)})")
        song = SONGS[number]
        notes = read_source(song)
        tracks, marks, chart = arrange(song, notes, random.Random(number))
        path = os.path.join(OUT_DIR, f"sr1-{number}-band.mid")
        mid, bpm = write(song, tracks, marks, path)
        print(f"song {number}: {bpm:.1f} BPM, {len(chart)} bars, {mid.length:.1f} s; "
              + ", ".join(f"{t.name} {len(t.notes)}" for t in tracks)
              + f" -> {os.path.relpath(path, ROOT)}")
        if a.chords:
            for i in range(0, len(chart), 8):
                print(f"  {i:3d} " + " ".join(f"{NAMES[r] + q:6s}" for r, q in chart[i:i + 8]))
        if a.render:
            print(f"  -> {os.path.relpath(render(path), ROOT)}")


if __name__ == "__main__":
    main()
