#!/bin/bash
# Master the narration to -14 LUFS / -1 dBTP and mux it with the picture; then contact sheet + ffprobe report.
# Optional bed under the voice (pick one):
#   PAD=1 [PAD_LEAD=0.8 PAD_FADE=1.6]  soft synthetic chord ~20 dB under the voice. Adds intensity the viewer doesn't
#                         notice while words play, but it is heard as a hum once they stop, so it starts fading PAD_LEAD s
#                         before the last word ends and is gone PAD_FADE s later (~0.8 s after the voice): silent end card.
#   MUSIC=/path/track.mp3 [MUSIC_DB=12]  real track, looped/trimmed, MUSIC_DB LU under the voice, 1.5 s fade in,
#                         2.5 s fade out at the very end. Use only music the user owns or has a licence for.
set -euo pipefail
cd "$(dirname "$0")/.."
OUT=reel/out
FONT=${FLYOVER_FONT:-/System/Library/Fonts/Supplemental/Arial.ttf}
[ -f "$FONT" ] || { echo "Set FLYOVER_FONT to an existing font file"; exit 1; }
DUR=$(python3 -c "import json;print(json.load(open('reel/reel.json'))['duration'])")
LAST=$(python3 -c "import json;s=open('reel/words.js').read();print(json.loads(s[s.index('['):s.rindex(']')+1])[-1]['e'])")
if [ "${PAD:-0}" = "1" ]; then
  ffmpeg -v error -y -f lavfi -i "aevalsrc='(0.30*sin(2*PI*233.08*t)+0.22*sin(2*PI*311.13*t)+0.20*sin(2*PI*369.99*t)+0.14*sin(2*PI*466.16*t)+0.05*sin(2*PI*116.54*t))*(0.75+0.25*sin(2*PI*0.18*t))':s=48000:d=$DUR" \
    -af "lowpass=f=1800,aecho=0.8:0.7:60|120:0.3|0.2,afade=t=in:d=0.6,loudnorm=I=-34:TP=-9,afade=t=out:st=$(python3 -c "print(max(0, $LAST - ${PAD_LEAD:-0.8}))"):d=${PAD_FADE:-1.6}" -ar 48000 -ac 2 reel/pad.wav
  AIN=(-i reel/voice.wav -i reel/pad.wav)
  MIX="[1:a]aformat=channel_layouts=stereo,apad[v];[v][2:a]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1:LRA=4[a]"
elif [ -n "${MUSIC:-}" ]; then
  MDB=${MUSIC_DB:-12}; FADE_ST=$(python3 -c "print(max(0, $DUR - 2.5))")
  AIN=(-i reel/voice.wav -stream_loop -1 -i "$MUSIC")
  MIX="[1:a]aformat=channel_layouts=stereo,loudnorm=I=-16:TP=-1.5:LRA=7,apad[v];[2:a]aformat=channel_layouts=stereo,atrim=0:$DUR,loudnorm=I=-$((16 + MDB)):TP=-9:LRA=11,afade=t=in:d=1.5,afade=t=out:st=$FADE_ST:d=2.5,apad[m];[v][m]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1:LRA=7[a]"
else
  AIN=(-i reel/voice.wav); MIX="[1:a]aformat=channel_layouts=stereo,apad,loudnorm=I=-14:TP=-1:LRA=6[a]"
fi
ffmpeg -v error -y -i $OUT/video_only.mp4 "${AIN[@]}" -filter_complex "$MIX" \
  -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k -ar 48000 -t $DUR -movflags +faststart $OUT/$(python3 -c "import json;print(json.load(open('reel/reel.json'))['slug'])").mp4
ffmpeg -v error -y -i $OUT/$(python3 -c "import json;print(json.load(open('reel/reel.json'))['slug'])").mp4 -vf "fps=1,scale=180:320,drawtext=fontfile=$FONT:text='%{pts\\:hms}':x=5:y=5:fontsize=14:fontcolor=white:box=1:boxcolor=black@0.6,tile=13x7:padding=3:color=0x333333" -frames:v 1 -q:v 3 $OUT/contact_sheet.jpg
ffprobe -v error -show_entries format=duration,size:stream=codec_name,profile,width,height,pix_fmt,r_frame_rate,nb_frames,sample_rate,channels -of default=noprint_wrappers=1 $OUT/$(python3 -c "import json;print(json.load(open('reel/reel.json'))['slug'])").mp4
ffmpeg -hide_banner -i $OUT/$(python3 -c "import json;print(json.load(open('reel/reel.json'))['slug'])").mp4 -af ebur128=peak=true -f null - 2>&1 | grep -E "^\s+(I|Peak):" | tail -2
# cover: a frame from the opening (title highlighted over the hero image); pass another second as $1
ffmpeg -v error -y -ss ${1:-3.4} -i $OUT/$(python3 -c "import json;print(json.load(open('reel/reel.json'))['slug'])").mp4 -frames:v 1 -q:v 2 $OUT/cover.jpg
