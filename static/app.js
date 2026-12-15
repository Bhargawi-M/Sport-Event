// Countdown timers (class "cd"): when one reaches 0 the page reloads, so the match moves between cards by itself.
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
