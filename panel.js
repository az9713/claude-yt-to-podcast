async () => {
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const v = document.querySelector('video'); if (v) { v.muted = true; v.pause(); }
  await sleep(3000);
  const ex = document.querySelector('#description-inline-expander #expand, tp-yt-paper-button#expand'); if (ex) ex.click();
  await sleep(1200);
  const out = {title: document.title, desc: (document.querySelector('#description-inline-expander') || {}).innerText};
  const b = [...document.querySelectorAll('button')].find(x => /show transcript/i.test(x.getAttribute('aria-label') || x.textContent || ''));
  out.button = !!b; if (b) b.click();
  for (let i = 0; i < 15; i++) {
    await sleep(1000);
    const s = [...document.querySelectorAll('ytd-transcript-segment-renderer, transcript-segment-view-model')];
    if (s.length) { await sleep(1500); out.segs = [...document.querySelectorAll('ytd-transcript-segment-renderer, transcript-segment-view-model')].map(x => x.innerText); break; }
  }
  return out;
}
