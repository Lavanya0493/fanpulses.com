/* Live "what tipsters say" bars on prediction pages, plus local start times. */
(function () {
  document.querySelectorAll('.js-local[data-utc]').forEach(function (el) {
    try { el.textContent = new Date(el.getAttribute('data-utc')).toLocaleString(undefined, { weekday: 'short', day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' }) + ' your time'; } catch (e) {}
  });
  var cfg = window.TIPPING || {};
  var boxes = document.querySelectorAll('.crowd[data-match]');
  if (!boxes.length) return;
  function none(b, t) { b.querySelector('.crowd-n').textContent = t; }
  if (!cfg.url || !window.supabase) { boxes.forEach(function (b) { none(b, 'Tips will show here once people start tipping.'); }); return; }
  var db = window.supabase.createClient(cfg.url, cfg.anonKey, { auth: { persistSession: false } });
  db.rpc('crowd_counts').then(function (r) {
    var map = {};
    (r.data || []).forEach(function (c) { map[c.match_id] = c; });
    boxes.forEach(function (b) {
      var c = map[b.getAttribute('data-match')], h = c ? c.home : 0, a = c ? c.away : 0, t = h + a;
      if (!t) { none(b, 'No tips yet. Be the first to tip this match!'); return; }
      var hp = Math.round(100 * h / t), ap = 100 - hp;
      b.querySelector('.crowd-h').style.width = hp + '%';
      b.querySelector('.crowd-a').style.width = ap + '%';
      b.querySelector('.crowd-h').textContent = hp + '%';
      b.querySelector('.crowd-a').textContent = ap + '%';
      none(b, t + ' tipster' + (t === 1 ? '' : 's') + ' so far. Just for fun, not a prediction of the result.');
    });
  });
})();
