// Video stories: a row of covers; a tap opens the video full screen in a native <dialog>
// (focus trap, Escape and the close button come with it). Nothing loads before the tap.
(function () {
  var items = document.querySelectorAll('.reel-item[data-video]');
  if (!items.length) return;
  var en = document.documentElement.lang === 'en';
  var dlg = document.createElement('dialog');
  dlg.className = 'vplayer';
  dlg.setAttribute('aria-label', en ? 'Video player' : 'נגן וידאו');
  dlg.innerHTML = '<button type="button" class="vp-close" aria-label="' + (en ? 'Close' : 'סגירה') + '"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/></svg></button><video controls playsinline preload="none"></video>';
  document.body.appendChild(dlg);
  var video = dlg.querySelector('video'), last = null;
  function close() { video.pause(); video.removeAttribute('src'); video.load(); if (dlg.open) dlg.close(); }
  dlg.querySelector('.vp-close').addEventListener('click', close);
  dlg.addEventListener('click', function (e) { if (e.target === dlg) close(); });   // click on the dimmed backdrop
  dlg.addEventListener('close', function () { video.pause(); document.documentElement.classList.remove('vp-open'); if (last) last.focus(); });
  items.forEach(function (b) {
    b.addEventListener('click', function () {
      last = b;
      video.src = b.dataset.video;
      video.poster = b.querySelector('img').src;
      video.setAttribute('aria-label', b.getAttribute('aria-label'));
      document.documentElement.classList.add('vp-open');
      dlg.showModal();
      var p = video.play(); if (p && p.catch) p.catch(function () {});
    });
  });
})();
