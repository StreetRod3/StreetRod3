# Street Rod 1 songs, arranged for a band

Street Rod 1's menu music, which the radio plays as `assets/music/sr1-1.mid`..`sr1-5.mid`, is one PC speaker voice: a square wave that flicks between a bass line and a melody, one note at a time. The files here are band arrangements of those songs, made by `tools/arrange_sr1_music.py` as a starting point for SR3's own music. The game does not play them: its MIDI player (`scripts/midi_song.gd`) sounds every channel as a square wave, so a drum track would come out as beeps. Getting them on the radio would mean rendering them to audio like the other radio songs.

| File | What it is |
| --- | --- |
| `sr1-2-band.mid` | Song 2, type 1 General MIDI, a track per instrument |
| `sr1-2-band.ogg` | The same, rendered with TiMidity++ and the FluidR3 GM soundfont, for listening |

Remake them with `python3 tools/arrange_sr1_music.py --render 2` (needs `mido`, and `timidity` and `ffmpeg` for `--render`).

## The songs

The source is SRDecomp's `sr1/tools/spk2mid.py --split`: the tune in `SR.EXE` is five songs, each brought in by the same 9-note chime played three times. The script drops the chime. A tick is one timer interrupt (72.83 Hz), as in the source, and each file's PPQN is a beat's interrupts, so a DAW's bars and beats line up with the music.

| Song | Key | Grid | What it is |
| --- | --- | --- | --- |
| 1 | F | swung eighths, 11 + 5 interrupts | Bass and melody interleaved, blues notes |
| 2 | C | 16 steps of 6 interrupts a bar, 182 BPM, shuffled 3 + 1 | Boogie bass, 12-bar blues (I I I I7, IV IV I I, IV IV V V7), a sax-style riff in the second chorus |
| 3 | C | straight, 6 and 12 interrupts | Broken chords over bass notes, 50s pop |
| 4 | A | 5, 10 and 20 interrupts | Rock, bass and melody alternating |
| 5 | A | 9 and 5 interrupts | Rock and roll, octave-pumping bass |

## Song 2

The source is 24 bars (a chorus of bass alone, then one with the riff on top) played three times, then a two-bar tag and a stop on the last bass note.

| Track | Instrument | What it plays |
| --- | --- | --- |
| Upright bass | GM 32 | The speaker's notes below C4, with the slots the riff took filled from the bar before |
| Tenor sax | GM 66 | The speaker's notes from C4 up, each held to the next (at most a beat), in every second chorus |
| Lead guitar | GM 27 | The riff an octave up, with the sax, in the third pass |
| Rhythm guitar | GM 29 | Root and fifth, sixth, flat seventh, sixth, in shuffled eighths |
| Piano | GM 0 | The chord (dominant seventh) on beats 2 and 4, from the second chorus |
| Organ | GM 16 | The chord held a bar, in the second pass's first chorus |
| Drums | channel 10 | Kick and hats for the first four bars, then backbeat; ride in the third pass; a tom fill into each chorus; everyone stops together on the last note |
