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

    // "Pick the winner": just for fun, saved only on this device. No money, no prizes.
    var KEY = 'fp_picks_v1', picks = {};
    try { picks = JSON.parse(localStorage.getItem(KEY) || '{}') || {}; } catch (e) {}
    function save() { try { localStorage.setItem(KEY, JSON.stringify(picks)); } catch (e) {} }
    function esc(t) { return String(t).replace(/[&<>"]/g, function (c) { return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
    function teams(m) {
      var t = m.t.split(',')[0].split(' v ');
      if (t.length !== 2) return null;
      var opts = [t[0].trim(), t[1].trim()];
      if (/Test/i.test(m.t)) opts.push('Draw');
      return opts;
    }
    var pickable = items.filter(teams);

    var score = document.createElement('div');
    score.className = 'pick-score';
    box.parentNode.insertBefore(score, box);
    function renderScore() {
      var n = pickable.filter(function (m) { return picks[m.u + m.t]; }).length;
      score.innerHTML = '<div><strong>🏏 Pick the winner</strong><small>Just for fun. No money, no sign-up. Your picks stay on this device.</small></div>' +
        '<div style="display:flex;align-items:center;gap:.8rem"><span>' + n + ' of ' + pickable.length + ' picked</span>' +
        (n ? '<button type="button" id="sharePicks">Share my picks</button>' : '') + '</div>';
      var b = document.getElementById('sharePicks');
      if (b) b.onclick = share;
    }
    function share() {
      var lines = pickable.filter(function (m) { return picks[m.u + m.t]; }).map(function (m) {
        return '• ' + m.t.split(',')[0] + ': ' + picks[m.u + m.t];
      });
      var text = 'My cricket picks 🏏\n' + lines.join('\n') + '\nMake yours at https://fanpulses.com';
      if (navigator.share) { navigator.share({ text: text }).catch(function () {}); return; }
      try { navigator.clipboard.writeText(text); document.getElementById('sharePicks').textContent = 'Copied!'; } catch (e) {}
    }

    box.innerHTML = items.map(function (m, i) {
      var opts = teams(m), id = m.u + m.t, html = '';
      if (opts) {
        html = '<div class="pick"><div class="pick-q">Who wins?</div><div class="pick-btns">' + opts.map(function (o) {
          return '<button type="button" data-i="' + i + '" data-o="' + esc(o) + '"' + (picks[id] === o ? ' class="on" aria-pressed="true"' : ' aria-pressed="false"') + '>' + esc(o) + '</button>';
        }).join('') + '</div></div>';
      }
      return '<div class="up"><div class="when">' + local(m.u) + '</div><a class="what" href="' + m.l + '">' +
        esc(m.t) + '</a><div class="where">' + esc(m.s) + '</div>' + html + '</div>';
    }).join('');

    box.addEventListener('click', function (e) {
      var b = e.target.closest('button[data-o]');
      if (!b) return;
      var m = items[+b.getAttribute('data-i')], id = m.u + m.t, o = b.getAttribute('data-o');
      if (picks[id] === o) delete picks[id]; else picks[id] = o;
      save();
      b.parentNode.querySelectorAll('button').forEach(function (x) {
        var on = picks[id] === x.getAttribute('data-o');
        x.classList.toggle('on', on); x.setAttribute('aria-pressed', on ? 'true' : 'false');
      });
      renderScore();
    });
    renderScore();
  }
})();
