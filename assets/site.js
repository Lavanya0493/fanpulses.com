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
    box.innerHTML = items.map(function (m) {
      return '<a class="up" href="' + m.l + '"><div class="when">' + local(m.u) + '</div><div class="what">' +
        m.t + '</div><div class="where">' + m.s + '</div></a>';
    }).join('');
  }
})();
