# Taste profile

A living description of what Kyle is drawn to, written as characteristics rather than
artists, so it can steer decisions. Update it when a new reference or reaction teaches us
something.

## In one sentence

Driving, contrapuntal, harmonically romantic music with an engineered signature sound,
where heaviness and beauty share the same space.

## The seven threads

All seven hold. None is subordinate to the others.

1. **Motor rhythm: an ostinato as the engine.** A repeated figure carries the piece and
   the energy comes from momentum. Vivaldi, Bach's running sixteenths, Zimmer's pulses,
   QOTSA, Chevelle and Royal Blood riffs.
2. **Counterpoint that stays clear.** Several independent voices at once, each easy to
   follow. Bach, Kirkhope, the big-band writing in Cuphead, the 2–3-voice Pokémon Gen I–III
   scores.
3. **Romantic harmony and the earned swell.** Minor keys, chromatic motion, climaxes that
   build. Rachmaninoff, Chopin, Tchaikovsky, Beethoven, and Muse quoting them directly.
4. **Heavy meeting beautiful.** Crushing low end under something dreamy or lyrical.
   Deftones above all, then Chevelle, Smashing Pumpkins, Radiohead, Paramore. Debussy is
   the beautiful pole without the heaviness.
5. **Signature engineered timbre, often hybrid.** A sound someone designed: Royal Blood's
   split bass, Muse's effects chains, Göransson's acoustic + electronic blends, Zimmer's
   orchestra + synth.
6. **Constraint as engine.** Game Boy channel limits, a two-piece sounding like a full
   band, a period style imposed deliberately.
7. **Memorable themes.** Melodies you can hum after one hearing. Giacchino, Kirkhope,
   Soule (modal, pastoral), the Pokémon composers, Tchaikovsky.

## Reference artists

- **Classical:** Bach, Vivaldi, Chopin, Rachmaninoff, Debussy, Beethoven, Tchaikovsky.
  Valued for intensity, energy, liveliness, counterpoint and beauty.
- **Rock / metal:** Muse, Queens of the Stone Age, Royal Blood, Slipknot, Radiohead,
  Smashing Pumpkins, Deftones, Chevelle, Paramore, Kings of Leon, Alien Ant Farm,
  Incubus, Foo Fighters.
- **Piano:** Muse's Soft Piano. "I love this one. This is usually my go-to when I'm writing music."
- **Synths:** Nine Inch Nails, "the masters of keyboard synths" (*Into the Void*,
  *Only*). Muse's synth and guitar sounds on *Unravelling*.
- **Djent guitar** (the sound, at least). Reference: *Beyond the Flame*, an Epic Games
  original Jam Track in Fortnite Festival, played by Misha Mansoor and Spencer Sotelo
  (Periphery), Kiko Loureiro, Oumi Kapila, Gene Semel (guitars), Ra Díaz (Korn, bass)
  and Dirk Verbeuren (Megadeth, drums). Periphery is the band to explore for this sound.
- **Video games:** Grant Kirkhope, Pokémon (Gen I–III), Jeremy Soule (Elder Scrolls),
  Kristofer Maddigan (Cuphead).
- **Film:** Hans Zimmer, Michael Giacchino, Ludwig Göransson.

## Voice

Vocals are an instrument. Pitch correction and production are tools for getting a
flawed voice to serve a song, not an aesthetic in themselves. The target is rock singing
in the vein of Foo Fighters, Deftones, Royal Blood, QOTSA, Muse, Paramore and Incubus.
On the back burner for now.

## Distorted bass: the measured fingerprint

Reference bass tones: Royal Blood *Little Monster*, Flyleaf *I'm So Sick* (intro),
QOTSA *Mexicola* (intro), Muse *Survival*. All but Muse share tight lows (weight at
60–250 Hz, little below 55 Hz), dense noise-like mids, an even sustained level, and
some presence near 2.5 kHz. Details in projects/02-bass-voice/README.md.

## Width is magic

Muse rig 12/13: the dirt path voiced two ways (brighter left, mid-heavy right, the
right 11 ms later) with the clean sub kept in the middle. Kyle: "something about the
wide is doing magic." Mono renders sound like "a bad speaker at a low bitrate".
Default to stereo: a mono low end, with different voicings of the dirt on each side.

## Acoustic guitar (project 27)

A steel-string acoustic plucked with bare fingertips: soft, warm, close. Not nails, not a
pick, not a classical guitar. Get the softness from how the guitar was played, never by
processing a firmer recording.

**Chosen:** the Crafter (`sampler.steel("crafter")`), **at A3 and below**. "The
lower notes have a really warm vibrance"; the higher ones "come off harsh" and "very plucky".

**Out:** the nylon of Muse Guitars Vol. 1. "It doesn't matter how pretty this might be. The pluck
on this instrument is so overwhelmingly powerful", with "a very ugly slap". It is one recording at
every dynamic, so playing it gently doesn't help.

## Hopeful, quiet music (project 27)

- For the guitar idea after Rosemary: likes its dotted-eighth echo, and wants to "lean into maj7
  chords".
- Likes a low cello line that moves by half steps under slow chords, a rising five-note
  harp figure ("a good uplifting sound"), and harmony that starts wistful and lightens.
- Doesn't like the glockenspiel there.

## The horn as a singer (project 27)

- **A horn carrying a slow tune over very little** gets his strongest reactions in the piece: "the horn carries the melody so
  beautifully", over nylon guitar, soft strings and the heartbeat.
- **Horn with a soft solo viola behind it**: "devastatingly beautiful, flawed in just the right human way". The flaws are part of
  it, so they are not to be polished out, and it is wanted rarely: once, perhaps once more.

## Strings (project 29)

**Go-to:** Muse Strings (`muse.use(piece)`, `continuo/muse.py`), "much better" than every
string sound before it. Kyle also likes a synth voice inside the strings, neither better nor
worse but "a nice stylistic choice": some pieces want mostly strings, some mostly synth,
some a mix. Choose the blend per piece.

**Why the mix works for him** (project 27): the strings give an "old-time era vibe,
grandparents' legacy", and the synth behind them is "future forward-looking... digital
technology, the future".

**Hold with strings, move with synth** (project 27, 15a to 15c). Bowed strings sound right on long
notes that barely move, and bad when they move about. Synth strings are the opposite: they sound
good moving up and down, and dull on long notes. He was most taken by 17c, where one
half of the strings moves while the other holds, and they swap.
He called 21c's strings "absolutely beautiful romantic string accompaniment" (project 27): one section flows
in eighths while the others hold, the line is handed on, and the violins sing long phrases in the dream.

## Openings (project 22)

A piece should grab you from the first second: open loud, on dissonance and tension,
not with a soft build-up. References: Chopin's Fantaisie-Impromptu and Revolutionary
Étude (a loud held chord, then torrents of notes; four against three). For orchestral
writing, avoid high violins that trill and screech while they sing.

**Simple first.** Kyle: "If we can fall in love with something simple then we've made
something truly great." The Chopin-style openings (torrents, cross-rhythms) were "doing
too much". Find one small idea worth loving before adding anything to it.

## Melody and accompaniment (project 22)

**Kyle writes the melodies.** (Project 27: "Your melodies suck... Let me focus on melody. You focus on
instruments, arrangement, chords, voicing, mixing, dynamics.") Claude writes no tunes: ask him for one, or arrange
the one he has, moving, stretching or reharmonising his phrases without adding notes to them. Arpeggios are fine: "You're allowed to do arpeggios."

- **A melody tells a story across the whole phrase:** a question, a rise, a climax,
  a return.
  - Bar-by-bar shapes "don't go anywhere... only work in the measure they're in".
  - Forcing every bar back to one motif made the melodies confused.
- **Dissonance only on purpose.**
  - Long notes and strong beats sit inside the chord.
  - Other notes are short passing notes.
  - The pedal changes with the chord.
  - Kyle heard held non-chord tones (A over G#7, C# over D) as "botched harmony".
  - `continuo.harmony.check` finds these before a render.
- **An accompaniment is a second line, not a pattern transposed to each chord.**
  - It moves up and down against the melody.
  - The bass anchors each chord in a strong position.

**How Kyle writes a melody himself** (project 27, his tune for 15a; one piece, Claude's reading):
wide leaps as often as steps, over an octave and a half. A shape returns with the same notes over
a new chord, or with one note changed. Long notes may join the bass, and the high point climbs bar by bar.

## Dislikes (heard so far)

- **Too close to the reference:** a gesture that sounds like a known piece (the bells
  opening read as Rachmaninoff). Evoke the qualities, never the recognisable gesture.

- **Notes cut off at each new note** (project 20). Kyle heard this in every per-note
  synth voice, long before he could name it: each note dies as the next starts from
  silence. Lines need real transitions (legato, overlap, a held voice).
- **A bare plucked string** (project 20, `wire`): "sounds too much like a metal wire
  being struck". No EQ, envelope or performance fix rescued it. That is the uncanny
  middle of emulation.

- **Too electronic:** static waveforms, detuned layered copies (synth-pad tricks),
  white-noise hats, noise "sizzle" on snare and cymbals, sine-sweep kicks. Fine for
  game music or an electronic kit, wrong for the rock sound.
- **Copy-paste performance:** every note the same, with no energy going anywhere. A
  good tone still sounds plain if the playing doesn't move.
- **Generic riffs** (projects 24 to 26): "all generic, average. They never do anything
  interesting, they never take risks, they never take shape." Technique demonstrations
  and tidy AAAB loops fail even with good sound and drums. So do structural tricks
  (a shrinking riff, a tritone jump, a kill switch) on any instrument: "I'm not feeling
  any of these." A clever plan doesn't replace a few notes worth loving.

- **Safe melodies and wallpaper accompaniment** (project 27): harp tunes made only of chord
  tones "never go anywhere", never do "anything unsafe, risky, or new". A repeating
  arpeggio is boring, and if a part "could be completely dropped" with no difference, it
  has no reason to be there.
- **Loose timing** (project 27): random timing, chords spread note by note and slowdowns at
  phrase ends sounded "drunk". Keep strict time, and put the life in the dynamics.
- **Metallic "pling":** a bright, steely ring under a note, like a wire under tension.
  First heard in the physically modelled picked bass (project 01).
- **Sampled strings played one note at a time** (project 28, VSCO 2 cellos and basses):
  "so bad it's nearly unbearable". The go-to strings are under
  "Strings" above.
- **VSCO pizzicato violins and violas** (project 27): "awful. Try Muse."
- **Muse's woodwinds** (project 27, clarinet and flute singing a tune): "too breathy, too
  inconsistent, too clicky. We can't use those instruments."
- **General MIDI SoundFont guitars** (project 23, SGM through FluidSynth): "all crap,
  nothing like the real song". A GM distortion patch is a few pre-distorted samples
  pitched across the neck, with no amp, cab or playing behind it. Not even a baseline.

## Already done, so not interesting as a challenge

- Game Boy–style chiptune with simple waveforms.
