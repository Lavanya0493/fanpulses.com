(function () {
  var opts = { weekday: 'short', day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' };
  function local(iso) {
    try { return new Date(iso).toLocaleString(undefined, opts); } catch (e) { return ''; }
  }
  var tz = '';
  try { tz = Intl.DateTimeFormat().resolvedOptions().timeZone || ''; } catch (e) {}

  document.querySelectorAll('td.yt[data-utc]').forEach(function (td) {
    td.textContent = local(td.getAttribute('data-utc'));
  });
  document.querySelectorAll('th').forEach(function (th) {
    if (th.textContent === 'Your time' && tz) th.textContent = 'Your time (' + tz.replace(/_/g, ' ') + ')';
  });

  var box = document.getElementById('upcoming');
  if (box && window.UPCOMING) {
    var now = Date.now();
    var items = window.UPCOMING.filter(function (m) {
      return new Date(m.u).getTime() > now - 6 * 3600 * 1000;
    }).slice(0, 6);
    if (!items.length) { box.innerHTML = '<p>Check the guides below for the latest fixtures.</p>'; return; }

    var cta = document.createElement('a');
    cta.className = 'pick-score'; cta.href = '/tipping/'; cta.style.textDecoration = 'none'; cta.style.color = 'inherit';
    cta.innerHTML = '<div><strong>🏏 FanPulses Tipping Comp</strong><small>Tip every BBL|16 match and Test. Free, no betting, live leaderboard.</small></div><span class="btn-red" style="padding:.55rem 1.1rem;font-size:.85rem">Play free →</span>';
    box.parentNode.insertBefore(cta, box);
    box.innerHTML = items.map(function (m) {
      return '<a class="up" href="' + m.l + '" style="text-decoration:none"><div class="when">' + local(m.u) + '</div><div class="what">' +
        m.t + '</div><div class="where">' + m.s + '</div></a>';
    }).join('');
  }
})();
