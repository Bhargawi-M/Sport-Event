// Countdown timers (class "cd"): when one reaches 0 the page reloads, so the match moves between cards by itself.
// Keep each card's scroll position across auto-reloads (countdown end / 30s live refresh).
var SCROLL_KEY = 'cardScroll';
window.addEventListener('beforeunload', function () {
  var pos = Array.from(document.querySelectorAll('.cards .scroll')).map(function (el) { return el.scrollTop; });
  sessionStorage.setItem(SCROLL_KEY, JSON.stringify(pos));
});
try {
  var nav = performance.getEntriesByType('navigation')[0];
  if (nav && nav.type === 'reload') {
    var saved = JSON.parse(sessionStorage.getItem(SCROLL_KEY) || '[]');
    document.querySelectorAll('.cards .scroll').forEach(function (el, i) { el.scrollTop = saved[i] || 0; });
  }
} catch (e) {}
document.querySelectorAll('.cd').forEach(function (el) {
  var s = parseInt(el.dataset.seconds, 10);
  function tick() {
    if (s <= 0) { el.textContent = 'updating...'; setTimeout(function () { location.reload(); }, 1500); return; }
    var d = Math.floor(s / 86400), h = Math.floor((s % 86400) / 3600), m = Math.floor((s % 3600) / 60);
    el.textContent = d + 'd ' + String(h).padStart(2, '0') + 'h ' + String(m).padStart(2, '0') + 'm ' + String(s % 60).padStart(2, '0') + 's';
    s--;
  }
  tick();
  setInterval(tick, 1000);
});
// While a match is live, refresh every 30 seconds to show the new score.
if (document.querySelector('.live')) setTimeout(function () { location.reload(); }, 30000);
