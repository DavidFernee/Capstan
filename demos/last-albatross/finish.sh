set -e
ffmpeg -v error -y -i silent.mp4 -vf "select='eq(mod(n,240),160)'" -fps_mode vfr -start_number 0 shot%d.bmp
bash check.sh >checks
test "$(wc -l < checks)" -eq 18
ffmpeg -v error -y -i silent.mp4 -i ambient.wav -c:v copy -c:a aac -b:a 192k -movflags +faststart -metadata title="The Last Albatross" The-Last-Albatross.mp4
ffmpeg -v error -y -i The-Last-Albatross.mp4 -t 10 -af 'afade=t=out:st=9:d=1' -vf 'fade=t=out:st=9.62:d=0.38' -c:v libx264 -crf 15 -preset fast -c:a aac -b:a 192k -movflags +faststart Albatross-Opening.mp4
for video in The-Last-Albatross.mp4 Albatross-Opening.mp4; do
 ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,duration,nb_frames,sample_rate,channels -of compact "$video"
 ffmpeg -v error -xerror -i "$video" -f null -
done
