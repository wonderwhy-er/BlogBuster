#!/bin/bash
# Mix and master the audio, mux it with the rendered picture, then contact sheet + cover + ffprobe/loudness report.
#   bash tools/finish.sh [coverSecond]
# Audio (default AUDIO=podcast, see tools/podcast_mix.py): processed voice + a quiet story-following pad, -14 LUFS.
#   BED=pulse (default)      light pluck arpeggio + shaker + soft kick, following the story chords
#   BED=synth                the slow ambient chord pad (documentary / reflective pieces)
#   BED=none                 processed voice only, no bed
#   MUSIC=/path/track.mp3    a track the user owns or licenses instead of the pad (same level, ducking, fade-out)
#   BED_DB=25                bed level under the voice in pauses (LU; default 25 pulse, 14 pad, 12 music)
#   TURN=9                   1-based script paragraph where the story turns (default ~2/3 in)
#   AUDIO=plain              the bare voice normalised to -14 LUFS, no processing at all
#   SFX=reel/out/audio/sfx.wav  micro sound effects from tools/sound/design.py (opt-in; default is the calm mix)
#   SFX_DB=-2                trim the effects stem
#   BED_DIPS=11.9,40.2       dip the music before emotional beats (seconds of the beat's first word)
# Effects are opt-in (SFX=...): only micro-sounds tied to on-screen events, never impacts or riser-drops.
# After finishing, run: python3 tools/sound/qa.py reel/out/<slug>.mp4 [--sfx reel/out/audio/sfx.wav]
set -euo pipefail
cd "$(dirname "$0")/.."
OUT=reel/out
FONT=${FLYOVER_FONT:-/System/Library/Fonts/Supplemental/Arial.ttf}
[ -f "$FONT" ] || { echo "Set FLYOVER_FONT to an existing font file"; exit 1; }
DUR=$(python3 -c "import json;print(json.load(open('reel/reel.json'))['duration'])")
SLUG=$(python3 -c "import json;print(json.load(open('reel/reel.json'))['slug'])")
if [ "${AUDIO:-podcast}" = "podcast" ]; then
  ARGS=(--reel reel --video $OUT/video_only.mp4 --out $OUT/$SLUG.mp4)
  [ -n "${MUSIC:-}" ] && ARGS+=(--music "$MUSIC")
  [ -n "${BED:-}" ] && ARGS+=(--bed "$BED")
  [ -n "${BED_DB:-${MUSIC_DB:-}}" ] && ARGS+=(--bed-db "${BED_DB:-$MUSIC_DB}")
  [ -n "${TURN:-}" ] && ARGS+=(--turn "$TURN")
  [ -n "${SFX:-}" ] && ARGS+=(--sfx "$SFX")
  [ -n "${SFX_DB:-}" ] && ARGS+=(--sfx-db "$SFX_DB")
  [ -n "${BED_DIPS:-}" ] && ARGS+=(--bed-dips "$BED_DIPS")
  python3 tools/podcast_mix.py "${ARGS[@]}"
else
  ffmpeg -v error -y -i $OUT/video_only.mp4 -i reel/voice.wav -filter_complex "[1:a]aformat=channel_layouts=stereo,apad,loudnorm=I=-14:TP=-1:LRA=6[a]" \
    -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k -ar 48000 -t $DUR -movflags +faststart $OUT/$SLUG.mp4
fi
ffmpeg -v error -y -i $OUT/$SLUG.mp4 -vf "fps=1,scale=w='if(gte(iw,ih),320,180)':h=-2,drawtext=fontfile=$FONT:text='%{pts\\:hms}':x=5:y=5:fontsize=14:fontcolor=white:box=1:boxcolor=black@0.6,tile=13x7:padding=3:color=0x333333" -frames:v 1 -q:v 3 $OUT/contact_sheet.jpg
ffprobe -v error -show_entries format=duration,size:stream=codec_name,profile,width,height,pix_fmt,r_frame_rate,nb_frames,sample_rate,channels -of default=noprint_wrappers=1 $OUT/$SLUG.mp4
ffmpeg -hide_banner -i $OUT/$SLUG.mp4 -af ebur128=peak=true -f null - 2>&1 | grep -E "^\s+(I|LRA|Peak):" | tail -3
echo "audio sync vs narration: $(python3 tools/av_lag.py $OUT/$SLUG.mp4 reel/voice.wav)  (expect 0-10 ms)"
# cover: a frame from the opening (title highlighted over the hero image); pass another second as $1
ffmpeg -v error -y -ss ${1:-3.4} -i $OUT/$SLUG.mp4 -frames:v 1 -q:v 2 $OUT/cover.jpg
