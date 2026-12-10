/* FanPulses Tipping Comp. Free to play, no money. Data lives in Supabase (see tools/tipping_build.py). */
(function () {
  var cfg = window.TIPPING || {};
  var app = document.getElementById('tp-app'), admin = document.getElementById('tp-admin');
  var root = app || admin;
  if (!root) return;
  if (!cfg.url || !cfg.anonKey || !window.supabase) {
    root.innerHTML = '<div class="card"><h2>Opening soon</h2><p>The tipping comp is being set up. Check back in a day or two!</p></div>';
    return;
  }
  var db = window.supabase.createClient(cfg.url, cfg.anonKey, { auth: { persistSession: true, autoRefreshToken: true } });
  var opts = { weekday: 'short', day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' };
  function when(iso) { try { return new Date(iso).toLocaleString(undefined, opts); } catch (e) { return iso; } }
  function esc(t) { return String(t == null ? '' : t).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function started(m) { return new Date(m.starts_at).getTime() <= Date.now(); }
  function label(m, side) { return side === 'home' ? m.home : side === 'away' ? m.away : side === 'draw' ? 'Draw' : 'No result'; }
  function msg(el, text, bad) { el.innerHTML = '<p class="small-print" style="color:' + (bad ? '#FF8A8E' : 'var(--teal)') + '">' + esc(text) + '</p>'; }

  if (app) runComp(); else runAdmin();

  /* ---------------- player page ---------------- */
  async function runComp() {
    var state = { matches: [], picks: {}, entrant: null, board: [], counts: {}, showAll: false };
    async function load() {
      var s = await db.auth.getSession();
      var user = s.data.session && s.data.session.user;
      var r = await db.from('matches').select('*').order('starts_at');
      state.matches = r.data || [];
      state.loadError = r.error ? r.error.message : '';
      var lb = await db.rpc('leaderboard'); state.board = lb.data || [];
      var pc = await db.rpc('pick_counts'); state.counts = {};
      (pc.data || []).forEach(function (c) { state.counts[c.match_id] = c; });
      state.entrant = null; state.picks = {};
      if (user) {
        var e = await db.from('entrants').select('*').eq('user_id', user.id).maybeSingle();
        state.entrant = e.data;
        if (state.entrant) {
          var p = await db.from('picks').select('match_id,pick');
          (p.data || []).forEach(function (x) { state.picks[x.match_id] = x.pick; });
        }
      }
      render();
    }

    function render() {
      var html = '';
      if (!state.entrant) html += joinForm();
      else html += scoreCard();
      html += matchList();
      html += boardHtml();
      app.innerHTML = html;
      wire();
    }

    function joinForm() {
      return '<section class="card" id="tp-join"><h2>Join free</h2>' +
        '<form id="tp-join-form" style="display:grid;gap:.8rem;max-width:460px">' +
        '<label>Nickname (shown on the leaderboard)<br><input name="nick" required minlength="3" maxlength="20" pattern="[A-Za-z0-9 _.\\-]+" style="width:100%" placeholder="e.g. Chennai Spinner"></label>' +
        '<label>Email (optional, only so we can contact winners)<br><input name="email" type="email" style="width:100%" placeholder="you@example.com"></label>' +
        '<label style="display:flex;gap:.6rem;align-items:flex-start"><input type="checkbox" name="adult" required style="margin-top:.35rem"> I am 18 or over and live in Australia</label>' +
        '<label style="display:flex;gap:.6rem;align-items:flex-start"><input type="checkbox" name="terms" required style="margin-top:.35rem"> I agree to the <a href="/tipping/rules/" target="_blank">competition rules</a> and <a href="/privacy/" target="_blank">privacy policy</a></label>' +
        '<button type="submit">Join the comp</button><div id="tp-join-msg"></div></form>' +
        '<p class="small-print">Your entry is saved in this browser. Use the same phone or computer each time, and don\'t clear your browser data, or you may lose your entry.</p></section>';
    }

    function myStats() {
      var pts = 0, decided = 0, tipped = 0;
      state.matches.forEach(function (m) {
        var p = state.picks[m.id];
        if (p) tipped++;
        if (p && m.result && m.result !== 'void') { decided++; if (p === m.result) pts++; }
      });
      var rank = null;
      state.board.forEach(function (b) { if (b.nickname === state.entrant.nickname) rank = b.rnk; });
      return { pts: pts, decided: decided, tipped: tipped, rank: rank };
    }

    function scoreCard() {
      var s = myStats();
      return '<section class="pick-score"><div><strong>👋 ' + esc(state.entrant.nickname) + '</strong><small>' +
        s.pts + ' point' + (s.pts === 1 ? '' : 's') + ' from ' + s.decided + ' decided match' + (s.decided === 1 ? '' : 'es') +
        (s.rank ? ' · Rank #' + s.rank + ' of ' + state.board.length : '') + '</small></div>' +
        '<button type="button" id="tp-share">Invite friends</button></section>';
    }

    function matchList() {
      var upcoming = state.matches.filter(function (m) { return !started(m); });
      var done = state.matches.filter(function (m) { return started(m); }).reverse();
      var showUp = state.showAll ? upcoming : upcoming.slice(0, 8);
      var h = '<h2>Upcoming matches</h2>';
      if (!state.entrant) h += '<p class="legend">Join above to start tipping. Tips lock at the start of each match.</p>';
      else h += '<p class="legend">Tap a team to tip. You can change it until the match starts. Times are in your time zone.</p>';
      h += '<div class="upcoming">' + (showUp.map(card).join('') || '<p>' + (state.loadError ? 'Couldn\'t load matches (' + esc(state.loadError) + ').' : 'No upcoming matches right now.') + '</p>') + '</div>';
      if (upcoming.length > showUp.length) h += '<p style="margin-top:1rem"><button type="button" id="tp-more" class="btn-outline" style="background:none;cursor:pointer">Show all ' + upcoming.length + ' matches</button></p>';
      if (done.length) h += '<h2>Results</h2><div class="upcoming">' + done.slice(0, 12).map(card).join('') + '</div>';
      return h;
    }

    function card(m) {
      var my = state.picks[m.id], live = started(m), sides = ['home', 'away'].concat(m.allow_draw ? ['draw'] : []);
      var top = '<div class="when">' + when(m.starts_at) + '</div><div class="what">' + esc(m.title) + '</div><div class="where">' + esc(m.comp) + ' · ' + esc(m.venue || '') + (live ? '' : ' · <a href="/previews/#predictions">Our prediction</a>') + '</div>';
      if (!live) {
        return '<div class="up">' + top + '<div class="pick"><div class="pick-q">Your tip</div><div class="pick-btns">' + sides.map(function (s) {
          return '<button type="button" data-m="' + esc(m.id) + '" data-s="' + s + '"' + (my === s ? ' class="on" aria-pressed="true"' : ' aria-pressed="false"') + (state.entrant ? '' : ' disabled') + '>' + esc(label(m, s)) + '</button>';
        }).join('') + '</div></div></div>';
      }
      var c = state.counts[m.id] || { home: 0, away: 0, draw: 0 }, tot = (c.home + c.away + c.draw) || 0;
      var res = m.result ? (m.result === 'void' ? 'No result' : label(m, m.result) + (m.result === 'draw' ? '' : ' won')) : 'Result to come';
      var mine = my ? ('Your tip: ' + esc(label(m, my)) + (m.result && m.result !== 'void' ? (my === m.result ? ' ✅ +1' : ' ❌') : '')) : (state.entrant ? 'You didn\'t tip this one' : '');
      var split = tot ? sides.map(function (s) { return esc(label(m, s)) + ' ' + Math.round(100 * c[s] / tot) + '%'; }).join(' · ') : '';
      return '<div class="up" style="opacity:.92">' + top + '<div class="pick"><div class="pick-q">' + (m.result ? 'Result' : 'Locked') + '</div>' +
        '<div style="font-weight:700;color:var(--sun)">' + esc(res) + '</div>' +
        (mine ? '<div class="small-print" style="margin-top:.2rem">' + mine + '</div>' : '') +
        (split ? '<div class="small-print" style="margin-top:.1rem">Tipsters: ' + split + '</div>' : '') + '</div></div>';
    }

    function boardHtml() {
      var me = state.entrant && state.entrant.nickname;
      var rows = state.board.slice(0, 50).map(function (b) {
        return '<tr' + (b.nickname === me ? ' style="background:rgba(255,210,63,.12)"' : '') + '><td>#' + b.rnk + '</td><td>' + esc(b.nickname) + '</td><td class="yt">' + b.points + '</td><td>' + b.decided + '</td></tr>';
      }).join('');
      return '<h2>Leaderboard</h2>' + (rows
        ? '<div class="table-wrap"><table class="fixtures" style="min-width:0"><thead><tr><th>Rank</th><th>Tipster</th><th>Points</th><th>Tipped &amp; decided</th></tr></thead><tbody>' + rows + '</tbody></table></div>'
        : '<p class="legend">No tipsters yet. Be the first!</p>');
    }

    function wire() {
      var f = document.getElementById('tp-join-form');
      if (f) f.onsubmit = async function (e) {
        e.preventDefault();
        var out = document.getElementById('tp-join-msg'), btn = f.querySelector('button');
        btn.disabled = true; msg(out, 'Joining…');
        try {
          var s = await db.auth.getSession();
          if (!s.data.session) {
            var a = await db.auth.signInAnonymously();
            if (a.error) throw a.error;
          }
          var ins = await db.from('entrants').insert({
            nickname: f.nick.value.trim(), email: f.email.value.trim() || null, is_adult: f.adult.checked, agreed_terms: f.terms.checked
          });
          if (ins.error) throw ins.error;
          await load();
          window.scrollTo({ top: 0, behavior: 'smooth' });
        } catch (err) {
          btn.disabled = false;
          var t = String(err && err.message || err);
          msg(out, /duplicate|unique/i.test(t) ? 'That nickname is taken. Try another.' : /check constraint|nickname/i.test(t) ? 'Nicknames need 3 to 20 letters, numbers, spaces, dots, dashes or underscores.' : 'Sorry, something went wrong (' + t.slice(0, 120) + '). Please try again.', true);
        }
      };
      var more = document.getElementById('tp-more');
      if (more) more.onclick = function () { state.showAll = true; render(); };
      var share = document.getElementById('tp-share');
      if (share) share.onclick = function () {
        var text = 'Join me in the free FanPulses cricket tipping comp 🏏 BBL|16 and the Tests. Can you beat me?';
        var url = 'https://fanpulses.com/tipping/';
        if (navigator.share) { navigator.share({ text: text, url: url }).catch(function () {}); return; }
        try { navigator.clipboard.writeText(text + ' ' + url); share.textContent = 'Link copied!'; } catch (e) {}
      };
      app.querySelectorAll('button[data-s]').forEach(function (b) {
        b.onclick = async function () {
          var id = b.getAttribute('data-m'), side = b.getAttribute('data-s'), prev = state.picks[id];
          var m = state.matches.filter(function (x) { return x.id === id; })[0];
          if (!m || started(m)) { render(); return; }
          state.picks[id] = side;
          b.parentNode.querySelectorAll('button').forEach(function (x) { var on = x === b; x.classList.toggle('on', on); x.setAttribute('aria-pressed', on); });
          var s = await db.auth.getSession(), uid = s.data.session && s.data.session.user.id;
          var r = await db.from('picks').upsert({ user_id: uid, match_id: id, pick: side, updated_at: new Date().toISOString() });
          if (r.error) {
            if (prev) state.picks[id] = prev; else delete state.picks[id];
            render();
            alertBox('That tip didn\'t save. The match may have started. Please refresh and try again.');
          }
        };
      });
    }
    function alertBox(t) {
      var d = document.createElement('div'); d.className = 'warn'; d.textContent = t;
      app.insertBefore(d, app.firstChild); setTimeout(function () { d.remove(); }, 6000);
    }
    load();
  }

  /* ---------------- results page (owner only) ---------------- */
  async function runAdmin() {
    var key = '';
    try { key = localStorage.getItem('fp_admin_key') || ''; } catch (e) {}
    if (!key) {
      admin.innerHTML = '<section class="card"><h2>Enter admin key</h2><form id="k"><input name="k" type="password" style="width:100%;max-width:420px" required><br><br><button type="submit">Continue</button></form></section>';
      document.getElementById('k').onsubmit = function (e) { e.preventDefault(); try { localStorage.setItem('fp_admin_key', e.target.k.value.trim()); } catch (x) {} runAdmin(); };
      return;
    }
    var r = await db.from('matches').select('*').order('starts_at');
    var ms = r.data || [];
    var cc = await db.rpc('crowd_counts'), counts = {};
    (cc.data || []).forEach(function (c) { counts[c.match_id] = c.home + c.away + c.draw; });
    var en = await db.rpc('admin_entrants', { p_key: key });
    var nEnt = en.data ? en.data.length : '?';
    var next = ms.filter(function (m) { return !started(m); }).slice(0, 6);
    var need = ms.filter(function (m) { return started(m) && !m.result; });
    var recent = ms.filter(function (m) { return m.result; }).slice(-8).reverse();
    function row(m) {
      var sides = ['home', 'away'].concat(m.allow_draw ? ['draw'] : []).concat(['void']);
      return '<div class="up"><div class="when">' + when(m.starts_at) + '</div><div class="what">' + esc(m.title) + '</div>' +
        '<div class="small-print">' + (counts[m.id] || 0) + ' tips</div>' +
        (m.result ? '<div class="small-print">Saved: <strong>' + esc(label(m, m.result)) + '</strong></div>' : '') +
        '<div class="pick"><div class="pick-q">Who won?</div><div class="pick-btns">' + sides.map(function (s) {
          return '<button type="button" data-m="' + esc(m.id) + '" data-r="' + s + '"' + (m.result === s ? ' class="on"' : '') + '>' + esc(label(m, s)) + '</button>';
        }).join('') + (m.result ? '<button type="button" data-m="' + esc(m.id) + '" data-r="clear">Undo</button>' : '') + '</div></div></div>';
    }
    admin.innerHTML =
      '<section class="pick-score"><div><strong>' + nEnt + ' tipsters joined</strong><small>Matches appear under "Needs a result" as soon as they start.</small></div></section>' +
      '<p class="legend">Tap the winner after each match finishes. "No result" is for abandoned or washed-out games.</p>' +
      '<h2>Needs a result (' + need.length + ')</h2><div class="upcoming">' + (need.map(row).join('') || '<p>All caught up! 🎉</p>') + '</div>' +
      '<div id="adm-msg"></div>' +
      '<h2>Coming up</h2><div class="upcoming">' + next.map(function (m) { return '<div class="up"><div class="when">' + when(m.starts_at) + '</div><div class="what">' + esc(m.title) + '</div><div class="small-print">' + (counts[m.id] || 0) + ' tips so far</div></div>'; }).join('') + '</div>' +
      (recent.length ? '<h2>Recently saved</h2><div class="upcoming">' + recent.map(row).join('') + '</div>' : '') +
      '<h2>Add or fix a match</h2><section class="card"><form id="add" style="display:grid;gap:.7rem;max-width:520px">' +
      '<label>Competition<br><select name="comp" style="width:100%"><option>BBL|16</option><option>Aus v NZ Tests</option><option>India v Aus</option></select></label>' +
      '<label>Home team<br><input name="home" required style="width:100%"></label><label>Away team<br><input name="away" required style="width:100%"></label>' +
      '<label>Start (your local time)<br><input name="start" type="datetime-local" required style="width:100%"></label>' +
      '<label>Venue<br><input name="venue" style="width:100%"></label>' +
      '<label style="display:flex;gap:.6rem"><input type="checkbox" name="draw"> Draw is possible (Tests)</label>' +
      '<button type="submit">Save match</button></form></section>' +
      '<h2>Entrants</h2><p><button type="button" id="ents" class="btn-outline" style="background:none;cursor:pointer">Show entrants and emails</button></p><div id="ent-list"></div>' +
      '<p class="small-print"><a href="#" id="forget">Forget admin key on this device</a></p>';

    admin.querySelectorAll('button[data-r]').forEach(function (b) {
      b.onclick = async function () {
        b.disabled = true;
        var x = await db.rpc('admin_set_result', { p_key: key, p_match: b.getAttribute('data-m'), p_result: b.getAttribute('data-r') });
        if (x.error) { msg(document.getElementById('adm-msg'), /admin key/i.test(x.error.message) ? 'Wrong admin key. Tap "Forget admin key" and enter it again.' : 'Could not save: ' + x.error.message, true); b.disabled = false; return; }
        runAdmin();
      };
    });
    document.getElementById('add').onsubmit = async function (e) {
      e.preventDefault(); var f = e.target, start = new Date(f.start.value);
      var id = (f.comp.value + '-' + start.toISOString().slice(0, 10) + '-' + f.home.value + '-' + f.away.value).toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
      var title = f.home.value.trim() + ' v ' + f.away.value.trim();
      var x = await db.rpc('admin_save_match', { p_key: key, p_id: id, p_comp: f.comp.value, p_title: title, p_home: f.home.value.trim(), p_away: f.away.value.trim(), p_allow_draw: f.draw.checked, p_starts_at: start.toISOString(), p_venue: f.venue.value.trim() });
      if (x.error) { msg(document.getElementById('adm-msg'), 'Could not save match: ' + x.error.message, true); return; }
      runAdmin();
    };
    document.getElementById('ents').onclick = async function () {
      var x = await db.rpc('admin_entrants', { p_key: key }), el = document.getElementById('ent-list');
      if (x.error) { msg(el, 'Could not load: ' + x.error.message, true); return; }
      el.innerHTML = '<p class="legend">' + x.data.length + ' entrants. Keep emails private.</p><div class="table-wrap"><table class="fixtures" style="min-width:0"><tbody>' +
        x.data.map(function (r) { return '<tr><td>' + esc(r.nickname) + '</td><td>' + esc(r.email || '–') + '</td><td>' + when(r.joined) + '</td></tr>'; }).join('') + '</tbody></table></div>';
    };
    document.getElementById('forget').onclick = function (e) { e.preventDefault(); try { localStorage.removeItem('fp_admin_key'); } catch (x) {} runAdmin(); };
  }
})();
