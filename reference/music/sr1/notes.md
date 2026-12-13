# Street Rod 1 songs, arranged for a band

Street Rod 1's menu music, which the radio plays as `assets/music/sr1-1.mid`..`sr1-5.mid`, is one PC speaker voice: a square wave that flicks between a bass line and a melody, one note at a time. The files here are band arrangements of those five songs, made by `tools/arrange_sr1_music.py` as starting points to work on in a DAW, toward SR3's own music. They are not meant for the game as they are.

| File | What it is |
| --- | --- |
| `sr1-N-band.mid` | Song N, type 1 General MIDI: a track per instrument, a marker per section, 96 PPQN, 4/4, the song's tempo |
| `sr1-N-band.ogg` | The same, rendered with TiMidity++ and the FluidR3 GM soundfont, for listening |

Remake them with `python3 tools/arrange_sr1_music.py --render` (needs `mido`, and `timidity` and `ffmpeg` for `--render`); `--chords` prints the chord the script found for each bar.

## The songs

The source is SRDecomp's `sr1/tools/spk2mid.py --split`: the tune in `SR.EXE` is five songs, each brought in by the same 9-note chime played three times. The script drops the chime. Every song is in 16-step bars; its sixteenth is a whole or fractional number of timer interrupts (72.83 Hz), and the game rounds each note to whole interrupts (song 1 plays a 5 1/3-interrupt sixteenth as 5, 11 and 16), so the script rounds each gap to sixteenths and the notes land on the grid. The tempo is the one the game plays at.

| Song | Key | Tempo | Sixteenth | Form | Chords |
| --- | --- | --- | --- | --- | --- |
| 1 | F | 205, straight | 5 1/3 | 24 bars (three 8-bar phrases), twice | F7 Bb7 F7 F°7, with C7 turnarounds and a B°7 passing chord |
| 2 | C | 182, shuffled 3 + 1 | 6 | 24 bars (12-bar blues, bass alone, then with a riff) three times, then a tag and a stop | I I I I7, IV IV I I, IV IV V V7 |
| 3 | C | 182, straight | 6 | A (8 bars) B (6) A B, then a 2-bar ending | C, Am, G, F, Dm7: 50s pop; the melody is broken chords in sixteenths |
| 4 | A | 218, straight | 5 | 12-bar blues three times, then a 2-bar ending | I I I I, IV IV I I, V IV I V |
| 5 | A | 234, straight | 4 2/3 | 12 bars of riff, 12 of melody, twice, then a stop | 12-bar blues in A, the melody with a minor third (C) over A |

## What the script does

| Step | What |
| --- | --- |
| Bass and lead | The speaker's notes split at a pitch per song; the bass moved down an octave where the speaker had it high (songs 1, 3); song 5's octave trill in sixteenths played as eighths on the low note |
| Lead | Each note held up to the next (at most a beat), since the speaker cut it short to fit the bass in |
| Bass holes | Where the lead took the bass's slot, the bass from the bar before (song 5: from the riff 12 bars before) is put back |
| Chords | One a bar: a root from the bass (the downbeat's note in 2, 4 and 5; any of the bar's in 1 and 3, whose downbeats are often passing notes) and the quality that best fits the bar's notes |
| Parts | Rhythm guitar (root and fifth, sixth, flat seventh, sixth; stabs on minor and diminished chords), piano (chords on 2 and 4, or every eighth), organ (chord held a bar), drums (kick on 1 and 3, snare on 2 and 4, eighths on hats or ride, a fill into each section, a crash after), and a band stop on the last bar's longest note |

## Instruments

Tracks: Bass (channel 1), Lead (2), Rhythm guitar (3), Piano (4), Organ (5), Lead 2 (6), Drums (10). Each section's instruments are in the song's `form` in the script.

| Song | Bass | Lead | Lead 2 | Sections |
| --- | --- | --- | --- | --- |
| 1 | Upright | Tenor sax | Clean guitar | Sax over piano, guitar from A2; second time the guitar takes the melody over organ; last phrase sax and guitar in octaves on ride |
| 2 | Upright | Tenor sax | Clean guitar | Chorus 1 bass, guitar and kick/hats; the riff choruses on sax; organ in chorus 3; ride and guitar doubling the sax in the last two |
| 3 | Upright | Clean guitar | Vibraphone | A sections guitar over piano on 2 and 4; B sections vibes an octave up and piano in eighths; organ in the second A |
| 4 | Upright | Tenor sax | Clean guitar | Chorus 1 sax and guitar; chorus 2 guitar melody over organ; chorus 3 sax and guitar in octaves on ride |
| 5 | Electric | Tenor sax | Clean guitar | Riff sections bass, guitar and drums (organ the second time); melody sections on sax, doubled by guitar the second time |
