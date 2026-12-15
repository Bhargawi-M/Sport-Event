var data = JSON.parse(document.getElementById('matches').textContent);
function $(id) { return document.getElementById(id); }

function render() {
  var cat = $('f-cat').value, sport = $('f-sport').value, status = $('f-status').value;
  var rows = data.filter(function (m) {
    return (!cat || m.category === cat) && (!sport || m.sport === sport) && (!status || m.status === status);
  });
  var played = rows.filter(function (m) { return m.sa !== null; });
  var total = played.reduce(function (t, m) { return t + m.sa + m.sb; }, 0);
  var best = null;
  played.forEach(function (m) { if (!best || Math.abs(m.sa - m.sb) > Math.abs(best.sa - best.sb)) best = m; });

  $('s-matches').textContent = rows.length;
  $('s-total').textContent = total;
  $('s-avg').textContent = played.length ? (total / played.length).toFixed(1) : '0';
  $('s-margin').textContent = best ? Math.abs(best.sa - best.sb) + ' (' + best.title + ')' : '-';

  var max = Math.max.apply(null, played.map(function (m) { return m.sa + m.sb; }).concat([1]));
  var chart = $('chart');
  chart.innerHTML = '';
  rows.forEach(function (m) {
    var row = document.createElement('a');
    row.className = 'crow';
    row.href = m.url;
    var label = document.createElement('span');
    label.className = 'clabel';
    label.textContent = m.title + ' (' + m.date + ')';
    var bar = document.createElement('span');
    bar.className = 'cbar';
    var score = document.createElement('span');
    score.className = 'cscore';
    if (m.sa === null) {
      score.textContent = 'not played yet';
    } else {
      [['a', m.sa], ['b', m.sb]].forEach(function (p) {
        var seg = document.createElement('i');
        seg.className = p[0];
        seg.style.width = (p[1] / max * 100) + '%';
        bar.appendChild(seg);
      });
      score.textContent = m.a + ' ' + m.sa + ' - ' + m.sb + ' ' + m.b + (m.status === 'ongoing' ? ' (live)' : '');
    }
    row.append(label, bar, score);
    chart.appendChild(row);
  });
  if (!rows.length) chart.textContent = 'No matches for this filter.';

  document.querySelectorAll('[data-sport]').forEach(function (el) {
    var ok = (!cat || el.dataset.cat === cat) && (!sport || el.dataset.sport === sport) &&
             (!status || status === el.dataset.status);
    el.hidden = !ok;
  });
}
['f-cat', 'f-sport', 'f-status'].forEach(function (id) { $(id).addEventListener('change', render); });
render();
