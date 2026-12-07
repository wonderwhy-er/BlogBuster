# Where to get real recordings for the arsenal

BlogBuster ships no recorded sounds: most free licences allow using a sound in your video but not republishing it,
so recordings live only on your machine (`~/.blogbuster/sfx/<sound-name>/`, or `$BLOGBUSTER_SFX_DIR`). Every sound
works without recordings (synthesized); add recordings only where a real one is clearly better.

## Rules (an agent must follow these too)
- Download only with the user's go-ahead, from the source's own site, and read the licence page for that file.
- OK: CC0, Pixabay Content License, Mixkit Sound Effects Free License, Sonniss GDC bundle licence, Kenney (CC0),
  YouTube Audio Library (for YouTube uploads). Not OK: CC BY-NC (a monetized video is commercial), BBC Sound Effects
  (non-commercial), anything "for personal use", meme/ringtone clips ripped from media (copyrighted, Content ID).
- Record provenance when adding: `python3 tools/sound/samples.py add file.wav <sound> --source X --url <page> --license "<licence>"`.
- Never commit recordings to a repo or bundle them in a skill. Never upload them anywhere as standalone files.
- Prefer short, dry, close recordings (no reverb tail, no music); 3-6 variations per sound so repeats rotate.
- After adding: `python3 tools/sound/samples.py status` and `audition`, then render and run `tools/sound/qa.py`.

## Sources, best first
| Source | Licence | Best for |
|---|---|---|
| Sonniss GDC Game Audio Bundle (sonniss.com/gameaudiogdc) | royalty-free, commercial, no attribution; no republishing unchanged | studio-grade whooshes, paper, foley, UI, impacts — the quality reference |
| Kenney UI Audio + Interface Sounds (kenney.nl/assets) | CC0 | clicks, switches, toggles, small UI confirmations (designed as one family) |
| Mixkit (mixkit.co/free-sound-effects) | free commercial, no attribution | whooshes, swipes, notifications, typing, camera shutter |
| Pixabay sound effects (pixabay.com/sound-effects) | Pixabay Content License, no attribution | broad catch-all; uploads are unvetted — prefer established uploaders |
| Freesound (freesound.org), licence filter = CC0 | CC0 (per file!) | specific foley: paper flips, coins, keyboards, clocks |
| YouTube Audio Library (YouTube Studio) | copyright-safe for YouTube | quick fallback when publishing only to YouTube |

## Per sound: what to look for
| Sound name | Search for | Notes |
|---|---|---|
| whoosh.air / whoosh.swipe | Sonniss "whoosh", "swish", Mixkit "transition whoosh" | short (0.3-0.8 s), soft, no impact at the end |
| whoosh.paper / page.turn | Freesound CC0 "paper slide", "page flip"; Sonniss paper foley | dry, close |
| whoosh.breath | "air whoosh soft", "wind gust short" | very gentle |
| whoosh.land | whoosh + "soft hit" (or keep synthesized) | landing must be small |
| pop.soft / bubble | Kenney "pop", Mixkit "bubble pop", "ui pop" | < 200 ms |
| snap | Kenney "switch", Freesound CC0 "snap click" | |
| click.soft / click.wood / mouse.click | Kenney UI Audio "click", Interface Sounds "click", "mouse click" | < 150 ms |
| key.thock / typing.burst | Freesound CC0 "mechanical keyboard creamy", Mixkit "typing" | soft, no clacky tick |
| camera.shutter | Mixkit "camera shutter", Freesound CC0 "shutter" | |
| cha.ching | Mixkit "cash register", Pixabay "coins" | quiet register bell, NOT the meme sound |
| clock.tick | Freesound CC0 "clock tick" | 3-5 ticks, dry |
| ding / success / glass.tap | Kenney Interface "confirmation", Mixkit "notification", "glass tap" | in tune if possible (E-flat / B-flat) |
| soft.negative | Kenney Interface "error" (the softest) | never a buzzer |
| shimmer / chime.* / blip | keep synthesized (tuned to the music's key) | recordings rarely match the key |
| fill.rise / riser.soft / zoom.* | keep synthesized | tonal, follows the music |
| thud.muted | Sonniss "soft impact", "low thud" | no sub-bass boom |
