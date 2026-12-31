# Usage: bash check_live.sh SLUG YYYY-MM-DD  -- waits until the audio, day page, index and episodes.json are live
S=$1; D=$2; B=https://az9713.github.io/daily-summaries; T=$(mktemp -d)
for i in $(seq 40); do
  curl -s -o /dev/null -w '%{http_code}' -r 0-999 "https://pub-1840f0208a47452d84fb4970a9a11850.r2.dev/$S.mp3" >$T/a &
  curl -s "$B/${D%-*}/$D.html?y=$RANDOM" | grep -c "r2.dev/$S.mp3" >$T/d &
  curl -s "$B/index.html?y=$RANDOM" | grep -c "$S" >$T/n &
  curl -s "$B/episodes.json?y=$RANDOM" | grep -c "$S" >$T/e & wait
  [ "$(cat $T/a)" = 206 ] && [ $(cat $T/d) -gt 0 ] && [ $(cat $T/n) -gt 0 ] && [ $(cat $T/e) -gt 0 ] && { echo "LIVE after $SECONDS s"; exit 0; }
  sleep 4
done; echo "NOT LIVE: audio $(cat $T/a) day $(cat $T/d) index $(cat $T/n) episodes $(cat $T/e)"; exit 1
