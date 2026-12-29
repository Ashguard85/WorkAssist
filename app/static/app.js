'use strict';
const $ = (s) => document.querySelector(s),
  main = $('#main');
const esc = (x) =>
  String(x ?? '').replace(
    /[&<>"']/g,
    (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c],
  );
const labels = {
  player: 'Mitarbeitende',
  editor: 'Redaktion',
  reviewer: 'Qualitätsmanagement',
  admin: 'Administration',
  draft: 'Entwurf',
  review: 'In Prüfung',
  approved: 'Freigegeben',
  published: 'Veröffentlicht',
  archived: 'Archiviert',
  withdrawn: 'Zurückgezogen',
};
let user = null,
  page = 'login',
  list = [],
  doc = null,
  selected = 0,
  run = null,
  step = 0,
  prep = [],
  simple = true,
  large = false,
  paused = false,
  help = false,
  complete = false,
  dirty = false,
  busy = false,
  previousPage = 'home';
let interruption = null,
  statusBusy = false;
const activeRun = () => Boolean(user?.role === 'player' && run && !complete && !interruption);
function stopSpeech() {
  if ('speechSynthesis' in window) speechSynthesis.cancel();
}
const btn = (label, act, cls = '', data = '') =>
  `<button type="button" class="${cls}" data-act="${act}" ${data ? `data-id="${esc(data)}"` : ''}>${esc(label)}</button>`;
const field = (label, name, value = '', type = 'text', autocomplete = '') =>
  `<label class="field">${esc(label)}<input name="${name}" type="${type}" value="${esc(value)}" ${autocomplete ? `autocomplete="${autocomplete}"` : ''} required></label>`;
const area = (label, name, value) =>
  `<label class="field">${esc(label)}<textarea name="${name}">${esc(value)}</textarea></label>`;
const opts = (values, current) =>
  values
    .map(([v, l]) => `<option value="${esc(v)}" ${v === current ? 'selected' : ''}>${esc(l)}</option>`)
    .join('');
function message(t = '', error = false) {
  const el = error ? $('#error-message') : $('#message'),
    other = error ? $('#message') : $('#error-message');
  other.textContent = '';
  el.textContent = t;
  if (error && t) {
    el.tabIndex = -1;
    el.focus({ preventScroll: true });
    el.scrollIntoView({ block: 'nearest' });
  }
}
function resetSession() {
  clearSecurityTimers();
  securityData = securityAction = null;
  stopSpeech();
  closeScanner();
  $('#help-dialog')?.close?.();
  user = null;
  run = null;
  doc = null;
  list = [];
  tileQuery++;
  clearTimeout(searchTimer);
  allTiles = null;
  nextOffset = null;
  library = [];
  mediaSearch = '';
  libraryGroup = '';
  resources = [];
  resourceEditId = null;
  org = { sites: [], groups: [], profiles: [], devices: [] };
  enrollmentCode = '';
  editingId = '';
  adminTab = 'users';
  dirty = false;
  help = false;
  paused = false;
  complete = false;
  interruption = null;
  selected = step = 0;
  prep = [];
  page = 'login';
  previousPage = 'home';
  printLanguage = 'simple';
  simple = true;
  showSpeech = true;
  fontSize = 'large';
  assistMode = 'guided';
  large = true;
  recordingStream?.getTracks().forEach((track) => track.stop());
  recorder = null;
}
function showHelp() {
  stopSpeech();
  const dialog = document.createElement('dialog');
  dialog.id = 'help-dialog';
  dialog.setAttribute('aria-labelledby', 'help-title');
  dialog.innerHTML =
    '<h2 id="help-title">Du brauchst Hilfe?</h2><p>Frage deine Betreuungsperson. Du kannst danach hier weiterarbeiten.</p><form method="dialog"><button class="primary">Zurück</button></form>';
  document.body.append(dialog);
  dialog.addEventListener('close', () => dialog.remove(), { once: true });
  dialog.showModal();
}
const tableObserver =
  typeof ResizeObserver !== 'undefined'
    ? new ResizeObserver((entries) => {
        for (const entry of entries) {
          const box = entry.target.closest('.tablewrap');
          if (box) syncTable(box);
        }
      })
    : null;
function syncTable(box) {
  const overflow = box.scrollWidth > box.clientWidth + 1;
  box.querySelector('.table-hint').hidden = !overflow;
  box.tabIndex = overflow ? 0 : -1;
}
function setupTables() {
  tableObserver?.disconnect();
  main.querySelectorAll('table').forEach((table) => {
    const box = table.closest('.tablewrap');
    if (box) {
      box.setAttribute('role', 'region');
      box.setAttribute(
        'aria-label',
        box.querySelector('h2')?.textContent || main.querySelector('h1')?.textContent || 'Datentabelle',
      );
      const hint = document.createElement('p');
      hint.className = 'table-hint';
      hint.textContent = 'Die Tabelle geht rechts weiter. Du kannst sie seitlich verschieben.';
      box.insertBefore(hint, table);
      syncTable(box);
      tableObserver?.observe(box);
      tableObserver?.observe(table);
    }
    table.querySelectorAll('thead th').forEach((th) => (th.scope = 'col'));
    for (const row of table.querySelectorAll('tbody tr')) {
      const first = row.cells[0];
      if (!first) continue;
      const context = Array.from(first.childNodes)
        .map((n) => n.textContent.trim())
        .filter(Boolean)
        .join(' · ');
      row.querySelectorAll('button').forEach((b) => {
        const rev =
          b.dataset.act === 'edit' ? ` · Revision ${row.cells[1].innerText} · ${row.cells[2].innerText}` : '';
        b.setAttribute('aria-label', b.innerText.trim() + ' – ' + context + rev);
      });
    }
  });
}
function watchImages() {
  const images = [...main.querySelectorAll('.marked-image img:not([data-watched])')];
  const action = main.querySelector('[data-act=next]');
  const required = action && page === 'work' ? images : [];
  const expected = run;
  if (required.length) {
    action.disabled = true;
    const notice = document.createElement('div');
    notice.className = 'image-status';
    notice.setAttribute('role', 'status');
    notice.textContent = 'Bild wird geladen …';
    action.before(notice);
    function update() {
      if (!action.isConnected || expected !== run) return;
      const failed = required.some((img) => img.dataset.state === 'failed');
      const ready = required.every((img) => img.dataset.state === 'ready');
      action.disabled = !ready;
      notice.hidden = ready;
      notice.classList.toggle('notice', failed);
      if (failed && !notice.querySelector('button')) {
        notice.innerHTML =
          '<p>Das Bild fehlt. Bitte unterbrich die Arbeit, bis du es siehst.</p>' +
          btn('Bild erneut laden', 'retryimage');
      }
    }
    required.forEach((img) => img.addEventListener('image-result', update, { once: true }));
  }
  for (const img of images) {
    img.dataset.watched = 'true';
    const area = img.closest('.marked-image');
    const finish = (ok) => {
      if (!img.isConnected || img.dataset.state) return;
      img.dataset.state = ok ? 'ready' : 'failed';
      area.classList.toggle('ready', ok);
      if (!ok) {
        area.classList.add('failed');
        if (!required.length) {
          const error = document.createElement('span');
          error.className = 'media-error';
          error.textContent = 'Bild nicht verfügbar';
          area.replaceChildren(error);
        }
      }
      img.dispatchEvent(new Event('image-result'));
    };
    const timeout = setTimeout(() => finish(false), 15000);
    img
      .decode()
      .then(
        () => finish(img.naturalWidth > 0),
        () => finish(false),
      )
      .finally(() => clearTimeout(timeout));
  }
}
function stepNotice(s) {
  return s.kind === 'safety'
    ? '<p class="notice">Sicherheitshinweis</p>'
    : s.kind === 'check'
      ? '<p class="notice">Kontrolle</p>'
      : '';
}
function nextText(s) {
  return s.kind === 'check'
    ? 'Ja, das stimmt'
    : s.kind === 'safety'
      ? 'Verstanden – weiter'
      : 'Erledigt – weiter';
}
function scopeLabel(v) {
  const group = user.groups.find((g) => g.id === v.group_id);
  return `<div class="assignment"><p><strong>Arbeitsgruppe</strong> ${group ? esc(groupName(group)) : 'Nicht verfügbar'}</p><p><strong>Durchführung</strong> ${v.content.documentation === 'view' ? 'Nur anzeigen' : 'Abhaken – nur laufende Sitzung'}</p></div>`;
}

async function api(path, method = 'GET', body) {
  const owner = user;
  const r = await fetch('/api/v1' + path, {
    method,
    ...(method === 'GET' && typeof AbortSignal !== 'undefined' && AbortSignal.timeout
      ? { signal: AbortSignal.timeout(15000) }
      : {}),
    headers: { 'Content-Type': 'application/json', 'X-WorkAssist': '1' },
    ...(body !== undefined ? { body: JSON.stringify(body) } : {}),
  });
  const remaining = Number(r.headers?.get?.('X-WorkAssist-Remaining'));
  if (remaining > 0 && owner === user) armSecurityTimer(remaining);
  let j = await r.json().catch(() => null);
  if (!r.ok) {
    if (
      owner === user &&
      r.status === 401 &&
      path != '/login' &&
      path != '/enroll' &&
      !path.endsWith('/status')
    ) {
      resetSession();
      render();
    }
    throw Error(
      typeof j?.detail === 'string'
        ? j.detail
        : r.status >= 500
          ? 'Der Server ist zurzeit nicht erreichbar.'
          : 'Bitte Eingaben überprüfen.',
    );
  }
  if (j == null) throw Error('Ungültige Serverantwort. Bitte nochmals versuchen.');
  return j;
}
function nav() {
  $('#area').textContent = user ? labels[user.role] : '';
  $('#nav').innerHTML = user
    ? `${btn('Startseite', 'home')}${['editor', 'reviewer'].includes(user.role) ? btn('Medienbibliothek', 'medialibrary') + btn('Material und Werkzeuge', 'resourcecatalog') : ''}${user.role === 'player' && !['loading', 'loaderror'].includes(page) ? btn('Einstellungen', 'settings') + btn('Hilfe', 'help') : ''}${!user.device && user.role !== 'player' ? btn('Passwort ändern', 'passwordpage') : ''}${btn(user.device ? 'Arbeitsplatz trennen' : 'Abmelden', 'logout')}`
    : '';
}
function illustration(kind) {
  return kind === 'none'
    ? `<div class="art empty-art"><p>Kein Bild hinterlegt</p></div>`
    : art({ box: 'empty', screws: 'count', closed: 'closed' }[kind] || 'empty');
}
function show(html) {
  const focused = document.activeElement,
    keep =
      focused?.id && ['lang', 'size', 'assistmode', 'showspeech'].includes(focused.id) ? focused.id : null;
  main.innerHTML = html;
  setupTables();
  watchImages();
  for (const select of main.querySelectorAll('select[name=group_id], #librarygroup')) {
    const path = document.createElement('p');
    path.className = 'group-path';
    path.id = 'path-' + (select.id || select.name);
    select.closest('label').after(path);
    select.setAttribute('aria-describedby', path.id);
    const update = () => {
      path.textContent = select.selectedOptions[0]?.textContent || '';
    };
    select.addEventListener('change', update);
    update();
  }

  // Remove duplicate H1s in previews, and keep the current task as the primary heading.
  const headings = main.querySelectorAll('h1');
  headings.forEach((h, i) => {
    if (i) {
      const n = document.createElement('h2');
      n.className = h.className + ' task-heading';
      n.innerHTML = h.innerHTML;
      h.replaceWith(n);
    }
  });
  const next = keep && document.getElementById(keep);
  if (next) {
    next.focus({ preventScroll: true });
    return;
  }
  const point = main.querySelector('.current-check h2');
  const target = point || main.querySelector('h1') || main;
  target.tabIndex = -1;
  target.focus({ preventScroll: true });
  if (point) point.scrollIntoView({ block: 'center' });
  else window.scrollTo(0, 0);
}

function render() {
  nav();
  document.documentElement.classList.toggle('large', large && user?.role === 'player');
  document.documentElement.classList.toggle('extra-large', fontSize === 'xl' && user?.role === 'player');
  if (!user) {
    show(
      `<section class="panel login"><h1>Willkommen bei WorkAssist</h1><p>Bitte melde dich an oder registriere einen gemeinsamen Arbeitsplatz.</p><form id="login">${field('Benutzername', 'username', '', 'text', 'username')}${field('Passwort', 'password', '', 'password', 'current-password')}<button class="primary" type="submit">Anmelden</button></form>${btn('Zurücksetzcode verwenden', 'authreset', 'reset-link')}<hr><h2>Gemeinsamer Arbeitsplatz</h2><form id="enroll">${field('Registrierungscode', 'code', '', 'text', 'one-time-code')}<button class="primary">Arbeitsplatz verbinden</button></form></section>`,
    );
    return;
  }
  if (interruption) {
    show(
      `<section class="panel center" role="alert"><h1>Bitte unterbrich deine Arbeit.</h1><p>${esc(interruption)}</p><p>Frage deine Betreuungsperson, bevor du weiterarbeitest.</p><div class="actions">${btn('Zur Startseite', 'ackstop', 'primary')}</div></section>`,
    );
    return;
  }
  if (page === 'security' && user.role === 'admin' && securityData) return securityPanel();
  if (page === 'password') {
    show(
      `<section class="panel login"><h1>Passwort ändern</h1><p>Wähle ein neues Passwort mit mindestens ${passwordLength()} Zeichen. Nach dem Speichern meldest du dich erneut an.</p><form id="passwordchange">${field('Aktuelles Passwort', 'current_password', '', 'password', 'current-password')}${field('Neues Passwort', 'new_password', '', 'password', 'new-password')}${field('Neues Passwort wiederholen', 'confirm_password', '', 'password', 'new-password')}<div class="actions">${btn('Abbrechen', 'home')}<button type="submit" class="primary">Passwort speichern</button></div></form></section>`,
    );
    return;
  }
  if (page === 'settings') {
    show(
      `<section class="panel"><h1>Meine Einstellungen</h1><label class="field">Sprache<select id="lang">${opts(
        [
          ['simple', 'Einfaches Deutsch'],
          ['normal', 'Standarddeutsch'],
        ],
        simple ? 'simple' : 'normal',
      )}</select></label><label class="field">Schriftgrösse<select id="size">${opts(
        [
          ['normal', 'Standard'],
          ['large', 'Gross'],
          ['xl', 'Sehr gross'],
        ],
        fontSize,
      )}</select></label><label class="field">Arbeitsmodus<select id="assistmode">${opts(
        [
          ['guided', 'Geführt'],
          ['checklist', 'Checkliste'],
          ['compact', 'Kompakte Übersicht'],
        ],
        assistMode,
      )}</select></label><label class="check-option"><input type="checkbox" id="showspeech" ${showSpeech ? 'checked' : ''}> Vorlesen anzeigen</label><p>Diese Einstellungen gelten bis zum Neuladen oder Abmelden. Kontroll- und Sicherheitsschritte bleiben geführt.</p><div class="actions">${btn('Zurück', 'backsettings', 'primary')}${!user.device ? btn('Passwort ändern', 'passwordpage') : ''}</div></section>`,
    );
    return;
  }
  if (page === 'loading') {
    show('<section class="panel"><h1>Startseite wird geladen …</h1></section>');
    return;
  }
  if (page === 'loaderror') {
    show(
      `<section class="panel"><h1>Startseite nicht erreichbar</h1><p>Bitte versuche es noch einmal.</p><div class="actions">${btn('Erneut versuchen', 'home', 'primary')}</div></section>`,
    );
    return;
  }

  if (page === 'media') {
    libraryPage();
    return;
  }
  if (page === 'resources') {
    catalogPage();
    return;
  }
  if (user.role === 'player') {
    player();
    return;
  }
  if (user.role === 'admin') {
    adminV7();
    return;
  }
  studio();
}
const pageSize = 24;
let homeGeneration = 0,
  tileQuery = 0,
  searchTimer,
  nextOffset = null,
  allTiles = null;
async function readTilePage(q = '', offset = 0) {
  return api(
    '/published?summary=true&limit=' + pageSize + '&offset=' + offset + '&q=' + encodeURIComponent(q),
  );
}
async function home() {
  if (activeRun() && !confirm('Möchtest du diese Aufgabe verlassen? Dein Fortschritt geht verloren.')) return;
  if (dirty && !confirm('Ungespeicherte Änderungen verwerfen?')) return;
  if (adminTab === 'security') adminTab = 'users';
  securityData = securityAction = null;
  const ticket = ++homeGeneration,
    owner = user;
  stopSpeech();
  interruption = null;
  dirty = false;
  doc = null;
  run = null;
  help = false;
  paused = false;
  complete = false;
  page = 'loading';
  message();
  list = [];
  nextOffset = null;
  allTiles = null;
  clearTimeout(searchTimer);
  tileQuery++;
  render();
  try {
    let fresh,
      account = owner,
      data;
    if (owner.role === 'player') fresh = await readTilePage();
    else if (owner.role === 'admin') {
      fresh = await api('/users');
      data = await api('/organization');
    } else {
      account = await api('/me');
      fresh = await api('/versions');
    }
    if (ticket !== homeGeneration || user !== owner || page !== 'loading') return;
    if (owner.role === 'player') {
      list = fresh.items;
      nextOffset = fresh.next;
      if (nextOffset === null) allTiles = list;
    } else list = fresh;
    user = account;
    if (data) org = data;
    page = 'home';
    render();
  } catch (e) {
    if (ticket !== homeGeneration || user !== owner) return;
    page = 'loaderror';
    render();
    message(e.message || 'Keine Verbindung.', true);
  }
}
function tileCount(n) {
  if (nextOffset !== null) return n + ' Arbeiten angezeigt. Weitere verfügbar.';
  return n + ' ' + (n === 1 ? 'Arbeit' : 'Arbeiten') + ' gefunden.';
}
function findTiles(more = false) {
  const input = $('#search'),
    term = input.value.trim(),
    ticket = ++tileQuery;
  const current = () => ticket === tileQuery && input.isConnected && user?.role === 'player' && !run;
  const buttons = $('#moretiles');
  clearTimeout(searchTimer);
  function paint(items, next) {
    if (!current()) return;
    message();
    const old = list.length;
    const existing = new Set(list.map((v) => v.instruction_id));
    const added = more ? items.filter((v) => !existing.has(v.instruction_id)) : items;
    list = more ? list.concat(added) : added;
    nextOffset = next;
    if (!more || !old) $('#tiles').innerHTML = tiles(list);
    else if (added.length) $('#tiles').insertAdjacentHTML('beforeend', tiles(added));
    watchImages();
    $('#searchcount').textContent = tileCount(list.length);
    buttons.hidden = nextOffset === null;
    buttons.textContent = 'Weitere Arbeiten anzeigen';
    buttons.disabled = false;
    if (more) ($('#tiles').children[old] || input).focus();
  }
  if (allTiles !== null) {
    paint(
      allTiles.filter((v) =>
        (v.content.title + ' ' + v.content.category)
          .toLowerCase()
          .replaceAll('ß', 'ss')
          .includes(term.toLowerCase().replaceAll('ß', 'ss')),
      ),
      null,
    );
    return;
  }
  if (!more) {
    $('#tiles').replaceChildren();
    buttons.hidden = true;
  }
  buttons.disabled = true;
  $('#searchcount').textContent = 'Arbeiten werden gesucht …';
  async function load() {
    try {
      if (!current()) return;
      const response = await readTilePage(term, more ? nextOffset : 0);
      paint(response.items, response.next);
    } catch (e) {
      if (!current()) return;
      $('#searchcount').textContent = 'Suche fehlgeschlagen. Bitte versuche es nochmals.';
      buttons.disabled = false;
      if (!more) {
        nextOffset = 0;
        list = [];
        buttons.hidden = false;
      }
      buttons.textContent = 'Erneut versuchen';
      message(e.message, true);
    }
  }
  if (more) return load();
  searchTimer = setTimeout(load, 180);
}
function player() {
  if (!run) {
    show(
      `<div class="intro"><div><div class="eyebrow">Deine Arbeiten</div><h1>Was möchtest du machen?</h1><p>Wähle eine Arbeit aus.</p></div><label class="search"><span>Arbeit suchen</span><input id="search" maxlength="240" type="search"></label></div><div class="actions">${btn('QR-Code öffnen', 'qrscan')}</div><p id="searchcount" role="status">${tileCount(list.length)}</p><div class="grid" id="tiles">${tiles(list)}</div><button id="moretiles" data-act="moretiles" ${nextOffset === null ? 'hidden' : ''}>Weitere Arbeiten anzeigen</button>`,
    );
    return;
  }
  const c = run.content,
    s = c.steps[step];
  if (complete) {
    show(
      `<section class="panel center"><h1>Fertig!</h1><p>Du hast alle Schritte abgeschlossen.</p><div class="actions">${btn('Neue Aufgabe', 'home')}${btn('Noch einmal', 'repeat', 'primary')}</div></section>`,
    );
    return;
  }
  if (paused) {
    show(
      `<section class="panel center"><h1>Du machst eine Pause.</h1><p>Du kannst danach hier weiterarbeiten.</p><div class="actions">${btn('Weiterarbeiten', 'resume', 'primary')}</div></section>`,
    );
    return;
  }
  if (c.documentation === 'view') {
    displayOverview(c, true);
    return;
  }
  if (page === 'overview') {
    displayOverview(c, false);
    return;
  }
  if (page === 'work' && assistMode === 'checklist' && !c.steps.some((s) => s.kind !== 'instruction')) {
    checklistPlayer(c);
    return;
  }
  if (page === 'prepare') {
    show(
      `<div class="intro"><div><div class="eyebrow">Vorbereitung</div><h1>${esc(c.title)}</h1><p>Was brauchst du?</p></div></div><div class="two">${mediaDisplay(c.steps[0], run.id, true)}<section class="panel"><h2>Materialien und Werkzeuge</h2><ul class="checklist">${c.materials.map((m, i) => `<li><label><input type="checkbox" data-prep="${i}" ${prep.includes(i) ? 'checked' : ''}>${esc(m)}</label></li>`).join('') || '<li>Keine Materialien angegeben.</li>'}</ul></section></div><div class="actions">${btn('Zurück', 'home')}<button type="button" data-act="start" aria-describedby="prep-hint" class="primary" ${prep.length !== c.materials.length ? 'disabled' : ''}>Arbeit starten</button></div><p id="prep-hint">${prep.length === c.materials.length ? 'Alles bereit. Du kannst starten.' : 'Bitte bestätige zuerst alle Materialien.'}</p>`,
    );
    return;
  }
  show(
    `<div class="stephead"><p class="task-context">${esc(c.title)}</p><span class="stepslabel">Schritt ${step + 1} von ${c.steps.length}</span></div><progress class="step-progress" aria-label="Fortschritt" value="${step + 1}" max="${c.steps.length}"></progress><section class="panel stepbody">${mediaDisplay(s, run?.id || '')}<div class="stepcopy">${stepNotice(s)}<h1 aria-describedby="step-announcement">${esc(simple ? s.simple : s.title)}</h1><span id="step-announcement" class="screenreader">Schritt ${step + 1} von ${c.steps.length}${s.kind === 'safety' ? ', Sicherheitshinweis' : s.kind === 'check' ? ', Kontrolle' : ''}</span>${simple ? '' : `<p>${formatted(s.text)}</p>`}${speechButtons()}</div></section><div class="actions"><div class="left"><button type="button" data-act="prev" ${step === 0 ? 'disabled' : ''}>Zurück</button>${btn('Pause', 'pause')}</div>${btn(nextText(s), 'next', 'primary')}</div>${s.kind === 'check' ? `<div class="actions">${btn('Nein – noch einmal kontrollieren', 'correct')}</div>` : ''}`,
  );
}
function speechButtons() {
  return showSpeech
    ? `<div class="row speech-tools">${btn('Vorlesen', 'speak')}${btn('Vorlesen stoppen', 'stopspeech')}</div>`
    : '';
}
function tiles(items) {
  return (
    items
      .map(
        (v) =>
          `<button class="tile" data-act="open" data-id="${esc(v.instruction_id)}">${mediaDisplay(v.content.steps[0], v.id, true)}<span class="tiletext"><span><strong>${esc(v.content.title)}</strong><small>${esc(v.content.category)} · ${v.content.step_count ?? v.content.steps.length} ${(v.content.step_count ?? v.content.steps.length) === 1 ? 'Schritt' : 'Schritte'}</small></span><span aria-hidden="true">→</span></span></button>`,
      )
      .join('') || '<p>Keine passende Arbeit gefunden.</p>'
  );
}
function studio() {
  if (!doc) {
    show(
      `<div class="intro"><div><div class="eyebrow">WorkAssist Studio</div><h1>${user.role === 'reviewer' ? 'Freigaben und Versionen' : 'Arbeitsanleitungen'}</h1><p>Erstellen, prüfen und verwalten.</p></div>${user.role === 'editor' ? btn('Neue Anleitung', 'new', 'primary') : ''}</div><section class="panel tablewrap"><table><thead><tr><th>Anleitung</th><th>Revision</th><th>Status</th><th>Aktion</th></tr></thead><tbody>${list.map((v) => `<tr><td><strong>${esc(v.content.title)}</strong><br>${esc(v.code)} · ${esc(v.content.category)}</td><td>${v.number}</td><td><span class="tag">${labels[v.state]}</span></td><td>${btn('Öffnen', 'edit', '', v.id)}</td></tr>`).join('') || '<tr><td colspan="4">Noch keine Anleitungen.</td></tr>'}</tbody></table></section>`,
    );
    return;
  }
  let c = doc.content,
    s = c.steps[selected],
    editable = user.role === 'editor' && doc.state === 'draft' && (!doc.id || doc.author === user.id);
  if (page === 'preview') {
    show(
      `<div class="intro"><h1>Vorschau im Player</h1>${btn('Zurück zum Editor', 'closepreview')}</div><div class="panel stepbody">${mediaDisplay(s, run?.id || '')}<div class="stepcopy"><div class="eyebrow">Schritt ${selected + 1} von ${c.steps.length}</div>${stepNotice(s)}<h1>${esc(simple ? s.simple : s.title)}</h1>${simple ? '' : `<p>${formatted(s.text)}</p>`}<label class="field">Sprache<select id="lang">${opts(
        [
          ['simple', 'Einfaches Deutsch'],
          ['normal', 'Standarddeutsch'],
        ],
        simple ? 'simple' : 'normal',
      )}</select></label></div></div><div class="actions"><button type="button" data-act="previewprev" ${selected === 0 ? 'disabled' : ''}>Zurück</button>${btn(s.kind === 'instruction' ? 'Weiter' : nextText(s), 'previewnext', 'primary')}${s.kind === 'check' ? btn('Nein – noch einmal kontrollieren', 'previewprev') : ''}</div>`,
    );
    return;
  }
  let actions = editable
    ? `${btn('Speichern', 'save', 'primary')}${doc.id ? btn('Zur Prüfung', 'submit') : ''}`
    : user.role === 'reviewer' && doc.state === 'review'
      ? `${btn('Zurückgeben', 'return')}${btn('Freigeben', 'approve', 'primary')}`
      : user.role === 'reviewer' && doc.state === 'approved'
        ? btn('Zurückgeben', 'return') + btn('Veröffentlichen', 'publish', 'primary')
        : user.role === 'reviewer' && doc.state === 'published'
          ? btn('Zurückziehen', 'withdraw', 'danger')
          : user.role === 'editor' && ['published', 'withdrawn'].includes(doc.state)
            ? btn('Neue Revision', 'newrevision', 'primary')
            : '';
  show(
    `<div class="intro"><div><div class="eyebrow">${esc(doc.code)} · Revision ${doc.number} · ${labels[doc.state]}</div><h1>${esc(c.title)}</h1></div><div class="row">${btn('Übersicht', 'home')}${btn('Vorschau', 'preview')}${actions}</div></div>${exportPanel(doc)}<div class="editor"><section class="panel"><h2>Arbeitsschritte</h2><div class="step-list">${c.steps.map((x, i) => `<button data-act="selectstep" data-id="${i}" ${i === selected ? 'aria-current="step"' : ''}>${i + 1}. ${esc(x.title)}</button>`).join('')}</div>${editable ? `<div class="actions">${btn('Schritt hinzufügen', 'addstep')}${btn('Nach oben', 'up')}${btn('Nach unten', 'down')}${btn('Duplizieren', 'duplicate')}${btn('Entfernen', 'remove', 'danger')}</div>` : ''}</section><section class="panel"><h2>Allgemeine Angaben</h2>${
      editable
        ? `<div id="editfields">${!doc.id || doc.code === 'AA-' ? field('Anleitungsnummer', 'code', doc.repairCode ?? doc.code) : ''}${field('Titel', 'title', c.title)}${field('Kategorie', 'category', c.category)}${instructionSettings(doc)}${area('Materialien und Werkzeuge (eine Zeile pro Eintrag)', 'materials', c.materials.join('\n'))}${resourcePicker(doc)}<h2 id="editor-step-heading" tabindex="-1">Schritt ${selected + 1} bearbeiten</h2>${field('Titel des Arbeitsschrittes', 'stepTitle', s.title)}${field('Einfaches Deutsch', 'simple', s.simple)}${area('Standarddeutsch – Beschreibung', 'text', s.text)}<p class="subtle">Für Kontrollen und Sicherheitshinweise sind beide Sprachfassungen erforderlich.</p><div class="row format-tools">${btn('Fett', 'formatbold')}${btn('Aufzählung', 'formatlist')}</div><p class="subtle">Text markieren und formatieren. Die Vorschau zeigt das Ergebnis.</p><label class="field">Schritttyp<select name="kind">${opts(
            [
              ['instruction', 'Arbeitsschritt'],
              ['check', 'Kontrolle'],
              ['safety', 'Sicherheitshinweis'],
            ],
            s.kind,
          )}</select></label><label class="field">Beispielillustration<select name="art">${opts(
            [
              ['none', 'Keine'],
              ['box', 'Schachtel'],
              ['screws', 'Schrauben'],
              ['closed', 'Geschlossene Schachtel'],
            ],
            s.art,
          )}</select></label>${editorMedia(s)}</div>`
        : `${scopeLabel(doc)}<p>${esc(c.category)}</p><p>${esc(c.materials.join(', '))}</p><h2>${esc(s.title)}</h2><p>${esc(s.simple)}</p><p>${formatted(s.text)}</p><p>${{ instruction: 'Arbeitsschritt', check: 'Kontrolle', safety: 'Sicherheitshinweis' }[s.kind] || ''}</p>`
    }${editable ? '' : mediaDisplay(s)}</section></div>`,
  );
}
function capture() {
  const e = $('#editfields');
  if (!e || !doc) return;
  const g = (n) => e.querySelector(`[name="${n}"]`)?.value;
  let c = doc.content,
    s = c.steps[selected];
  if (!doc.id) {
    doc.code = g('code');
    doc.group_id = g('group_id');
  } else if (doc.code === 'AA-') doc.repairCode = g('code');
  c.documentation = g('documentation') || 'session';
  c.title = g('title');
  c.category = g('category');
  c.materials = g('materials')
    .split('\n')
    .map((x) => x.trim())
    .filter(Boolean);
  Object.assign(s, {
    title: g('stepTitle'),
    simple: g('simple'),
    text: g('text'),
    kind: g('kind'),
    art: g('art'),
  });
  captureMedia();
}
function interrupt(text, expected) {
  if (run !== expected || interruption) return;
  stopSpeech();
  $('#help-dialog')?.close?.();
  interruption = text;
  help = false;
  paused = false;
  page = 'blocked';
  render();
}
async function checkCurrent() {
  const expected = run;
  if (!expected || interruption) return false;
  try {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 5000);
    let response, result;
    try {
      response = await fetch(
        '/api/v1/published/' +
          encodeURIComponent(expected.instruction_id) +
          '/status?version=' +
          encodeURIComponent(expected.id),
        { cache: 'no-store', signal: controller.signal },
      );
      if (response.ok) result = await response.json();
    } finally {
      clearTimeout(timeout);
    }
    if (run !== expected || interruption) return false;
    if (!response.ok) {
      interrupt(
        response.status === 401
          ? 'Deine Anmeldung ist abgelaufen.'
          : response.status === 404
            ? 'Diese Anleitung ist für dich nicht mehr verfügbar.'
            : 'Die Verbindung zur Anleitung kann nicht geprüft werden.',
        expected,
      );
      return false;
    }
    if (run !== expected || interruption) return false;
    if (result.status === 'current') return true;
    interrupt(
      result.status === 'withdrawn'
        ? 'Diese Arbeitsanleitung wurde zurückgezogen.'
        : result.status === 'updated'
          ? 'Es gibt eine neue Version dieser Arbeitsanleitung.'
          : result.status === 'invalid'
            ? 'Diese Arbeitsanleitung ist unvollständig oder ungültig.'
            : 'Der gültige Stand ist unklar.',
      expected,
    );
    return false;
  } catch (e) {
    interrupt('Die Verbindung zur Anleitung ist unterbrochen.', expected);
    return false;
  }
}
async function pollRun() {
  if (!activeRun() || statusBusy) return;
  statusBusy = true;
  try {
    await checkCurrent();
  } finally {
    statusBusy = false;
  }
}
setInterval(pollRun, 5000);
document.addEventListener('visibilitychange', () => {
  if (!document.hidden) pollRun();
  else stopSpeech();
});
window.addEventListener('offline', () => {
  if (activeRun()) interrupt('Die Verbindung zur Anleitung ist unterbrochen.', run);
});

async function saveDoc() {
  capture();
  const code = $('#editfields [name=code]'),
    group = $('#editfields [name=group_id]');
  if (code && (!code.value.trim() || code.value.trim() === 'AA-')) {
    code.setAttribute('aria-invalid', 'true');
    code.setAttribute('aria-describedby', 'error-message');
    code.focus();
    throw Error('Bitte eine vollständige Anleitungsnummer eingeben.');
  }
  const current = doc,
    snapshot = JSON.stringify(current.content);
  const payload = JSON.parse(snapshot);
  for (const field of [code, group]) if (field) field.disabled = true;
  try {
    const r = current.id
      ? await api('/versions/' + current.id, 'PATCH', {
          ...payload,
          revision: current.revision,
          ...(code ? { code: code.value.trim() } : {}),
        })
      : await api('/instructions', 'POST', {
          code: current.code,
          group_id: current.group_id,
          ...payload,
        });
    if (doc !== current) return false;
    capture();
    if (!current.id) Object.assign(current, { id: r.id, instruction_id: r.instruction_id, author: user.id });
    if (code) {
      current.code = code.value.trim();
      delete current.repairCode;
    }
    current.revision = r.revision || 1;
    dirty = JSON.stringify(current.content) !== snapshot;
    if (dirty) {
      render();
      message('Du hast weitergeschrieben. Bitte speichere die neuen Änderungen nochmals.');
      return false;
    }
    message('Entwurf gespeichert.');
    return true;
  } finally {
    for (const field of [code, group]) if (field) field.disabled = false;
  }
}

function blank() {
  return {
    title: 'Neuer Arbeitsschritt',
    simple: 'Beschreibe die Tätigkeit.',
    text: '',
    kind: 'instruction',
    art: 'none',
    media: [],
  };
}
async function act(a, id) {
  if (!user) {
    if (a === 'authreset') return showReset();
    if (a === 'authcancel') {
      if (page === 'mfa') await api('/security/cancel', 'POST');
      resetSession();
      return render();
    }
    return;
  }
  if (a === 'stay') {
    await api('/me');
    return message('Die Sitzung wurde geprüft.');
  }
  if (user.role === 'admin') {
    if (a === 'security' || (a === 'admintab' && id === 'security')) return openSecurity();
    if (a === 'secreset' || a === 'secrevoke')
      return confirmAccountAction(id, a === 'secreset' ? 'reset' : 'revoke');
    if (a === 'admintab' && page === 'security') {
      page = 'home';
      securityData = securityAction = null;
    }
  }

  if (interruption) {
    if (a === 'ackstop' || a === 'home') {
      run = null;
      interruption = null;
      await home();
      return;
    }
    if (a !== 'logout') return;
  }
  if (
    a === 'logout' &&
    activeRun() &&
    !confirm('Aufgabe verlassen und abmelden? Dein Fortschritt geht verloren.')
  )
    return;
  if (recorder?.state === 'recording' && !['recordstop'].includes(a)) {
    message('Bitte stoppe zuerst die laufende Sprachaufnahme.', true);
    return;
  }
  if (a === 'formatbold' || a === 'formatlist') {
    formatText(a);
    return;
  }
  if (a.startsWith('media') || a.startsWith('marker') || a.startsWith('record')) return mediaAct(a, id);
  if (a === 'home') return home();
  if (a === 'logout') {
    stopSpeech();
    if (
      user.device &&
      !confirm(
        'Diesen Arbeitsplatz trennen? Für die erneute Verbindung ist ein neuer Registrierungscode nötig.',
      )
    )
      return;
    if (dirty && !confirm('Ungespeicherte Änderungen verwerfen?')) return;
    await api('/logout', 'POST');
    resetSession();
    message();
    return render();
  }
  if (a === 'passwordpage') {
    if (user.device) return;
    if (activeRun() && !confirm('Aufgabe verlassen? Dein Fortschritt geht verloren.')) return;
    if (dirty && !confirm('Ungespeicherte Änderungen verwerfen?')) return;
    stopSpeech();
    run = null;
    doc = null;
    dirty = false;
    help = false;
    page = 'password';
    return render();
  }
  if (a === 'settings') {
    if (page === 'loaderror' || page === 'loading') return;
    stopSpeech();
    help = false;
    if (page !== 'settings') previousPage = page;
    page = 'settings';
    return render();
  }
  if (a === 'backsettings') {
    if (previousPage === 'home' && !run) return home();
    page = previousPage;
    return render();
  }
  if (a === 'help') return showHelp();
  if (user.role === 'player') {
    switch (a) {
      case 'moretiles':
        return findTiles(true);
      case 'retryimage':
        if (page === 'work' && (await checkCurrent())) render();
        return;
      case 'qrscan':
        if (!run) openScanner();
        return;
      case 'open':
        stopSpeech();
        run = await api('/published/' + id);
        interruption = null;
        paused = false;
        help = false;
        complete = false;
        step = 0;
        prep = [];
        if (!(await checkCurrent())) return;
        page =
          assistMode === 'compact' && !run.content.steps.some((s) => s.kind !== 'instruction')
            ? 'overview'
            : 'prepare';
        complete = false;
        break;
      case 'compactstart':
        if (!(await checkCurrent())) return;
        page = 'prepare';
        break;
      case 'start':
        if (!(await checkCurrent())) return;
        page = 'work';
        break;
      case 'next': {
        const button = main.querySelector('[data-act=next]:enabled');
        if (page !== 'work' || !button) return;
        button.disabled = true;
        button.setAttribute('aria-busy', 'true');
        const ok = await checkCurrent();
        if (!button.isConnected) return;
        button.removeAttribute('aria-busy');
        button.disabled = false;
        if (!ok || page !== 'work') return;
        stopSpeech();
        if (step === run.content.steps.length - 1) complete = true;
        else step++;
        break;
      }
      case 'prev':
        if (!(await checkCurrent())) return;
        stopSpeech();
        step = Math.max(0, step - 1);
        break;
      case 'correct':
        if (!(await checkCurrent())) return;
        stopSpeech();
        step = Math.max(0, step - 1);
        break;
      case 'pause':
        stopSpeech();
        paused = true;
        break;
      case 'resume':
        if (!(await checkCurrent())) return;
        paused = false;
        break;
      case 'repeat':
        if (!(await checkCurrent())) return;
        step = 0;
        prep = [];
        complete = false;
        page = 'prepare';
        break;
      case 'stopspeech':
        stopSpeech();
        message('Vorlesen beendet.');
        return;
      case 'speak':
        if (!(await checkCurrent())) return;
        if ('speechSynthesis' in window) {
          speechSynthesis.cancel();
          const s = run.content.steps[step],
            u = new SpeechSynthesisUtterance(simple ? s.simple : s.title + '. ' + s.text);
          u.lang = 'de-CH';
          const voice = speechSynthesis
            .getVoices()
            .find((v) => v.localService && v.lang.toLowerCase().startsWith('de'));
          if (!voice) {
            message('Keine lokale deutsche Stimme verfügbar.');
            return;
          }
          u.voice = voice;
          u.text = u.text.replace(/\*\*/g, '');
          speechSynthesis.speak(u);
        } else message('Vorlesen ist in diesem Browser nicht verfügbar.');
        return;
    }
    return render();
  }
  if (user.role === 'admin') {
    if (await adminAction(a, id)) return;
    if (a === 'toggle') {
      const u = list.find((x) => x.id === id);
      await api('/users/' + id, 'PATCH', { active: !u.active });
      await home();
      message('Kontostatus geändert.');
    }
    return;
  }
  if (a.startsWith('export')) return downloadExport(a);
  if (a.startsWith('resource')) return resourceAction(a, id);
  if (a === 'new') {
    if (!user.groups.length) throw Error('Dir ist noch keine Arbeitsgruppe zugewiesen.');
    await loadLibrary();
    await loadResources();
    doc = {
      id: null,
      group_id: user.groups[0].id,
      code: 'AA-',
      number: 1,
      state: 'draft',
      content: {
        title: 'Neue Arbeitsanleitung',
        category: 'Verpackung',
        materials: [],
        steps: [blank()],
      },
    };
    selected = 0;
    dirty = true;
    page = 'edit';
  } else if (a === 'edit') {
    printLanguage = 'simple';
    if (user.role === 'editor') {
      await loadLibrary();
      await loadResources();
    }
    doc = structuredClone(list.find((x) => x.id === id));
    selected = 0;
    dirty = false;
    page = 'edit';
  } else if (a === 'newrevision') {
    let r = await api('/versions/' + doc.id + '/new-revision', 'POST');
    list = await api('/versions');
    doc = structuredClone(list.find((x) => x.id === r.id));
    selected = 0;
    page = 'edit';
  } else if (a === 'preview') {
    capture();
    page = 'preview';
  } else if (a === 'closepreview') {
    page = 'edit';
  } else if (a === 'previewprev') {
    selected = Math.max(0, selected - 1);
  } else if (a === 'previewnext') {
    if (selected + 1 < doc.content.steps.length) selected++;
    else page = 'edit';
  } else if (a === 'save') {
    if (!(await saveDoc())) return;
  } else if (['submit', 'approve', 'return', 'publish', 'withdraw'].includes(a)) {
    if (a === 'submit' && dirty && !(await saveDoc())) return;
    if (a === 'withdraw' && !confirm('Anleitung wirklich zurückziehen?')) return;
    const fields = $('#editfields');
    if (fields) fields.inert = true;
    try {
      await api('/versions/' + doc.id + '/' + a, 'POST', { revision: doc.revision });
    } finally {
      if (fields) fields.inert = false;
    }
    dirty = false;
    await home();
    message('Status aktualisiert.');
    return;
  } else {
    capture();
    let ss = doc.content.steps;
    if (a === 'selectstep') selected = Number(id);
    else if (a === 'addstep') {
      ss.push(blank());
      selected = ss.length - 1;
      dirty = true;
    } else if (a === 'duplicate') {
      ss.splice(selected + 1, 0, structuredClone(ss[selected]));
      selected++;
      dirty = true;
    } else if (a === 'remove' && ss.length > 1 && confirm('Schritt entfernen?')) {
      ss.splice(selected, 1);
      selected = Math.min(selected, ss.length - 1);
      dirty = true;
    } else if (a === 'up' && selected > 0) {
      [ss[selected - 1], ss[selected]] = [ss[selected], ss[selected - 1]];
      selected--;
      dirty = true;
    } else if (a === 'down' && selected < ss.length - 1) {
      [ss[selected + 1], ss[selected]] = [ss[selected], ss[selected + 1]];
      selected++;
      dirty = true;
    }
  }
  render();
  if (['selectstep', 'addstep', 'duplicate', 'remove', 'up', 'down'].includes(a))
    $('#editor-step-heading')?.focus();
}
async function guard(fn) {
  if (busy) return;
  busy = true;
  try {
    message();
    await fn();
  } catch (e) {
    message(e.message || 'Aktion fehlgeschlagen.', true);
  } finally {
    busy = false;
  }
}
document.addEventListener('click', (e) => {
  if (e.target.closest('.skip')) {
    e.preventDefault();
    main.focus();
    return;
  }
  const b = e.target.closest('button[data-act]');
  if (b) guard(() => act(b.dataset.act, b.dataset.id));
});
document.addEventListener('input', (e) => {
  if (e.target.id === 'search') findTiles();
  if (e.target.closest('#editfields')) {
    dirty = true;
    e.target.removeAttribute('aria-invalid');
    if (e.target.getAttribute('aria-describedby') === 'error-message')
      e.target.removeAttribute('aria-describedby');
  }
});
document.addEventListener('change', (e) => {
  if (e.target.id === 'exportlanguage') {
    printLanguage = e.target.value;
  } else if (e.target.id === 'librarygroup') {
    libraryGroup = e.target.value;
  } else if (e.target.matches('[data-prep]')) {
    let i = Number(e.target.dataset.prep);
    prep = e.target.checked ? [...prep, i] : prep.filter((x) => x !== i);
    $('[data-act=start]').disabled = prep.length !== run.content.materials.length;
    $('#prep-hint').textContent =
      prep.length === run.content.materials.length
        ? 'Alles bereit. Du kannst starten.'
        : 'Bitte bestätige zuerst alle Materialien.';
  } else if (e.target.id === 'lang') {
    simple = e.target.value === 'simple';
    render();
  } else if (e.target.id === 'size') {
    fontSize = e.target.value;
    large = fontSize !== 'normal';
    render();
  } else if (e.target.id === 'assistmode') {
    assistMode = e.target.value;
    render();
  } else if (e.target.id === 'showspeech') {
    showSpeech = e.target.checked;
    render();
  } else if (e.target.name === 'group_id' && doc && !doc.id && e.target.closest('#editfields')) {
    if (doc.content.steps.some((s) => s.media?.length) && e.target.value !== doc.group_id) {
      e.target.value = doc.group_id;
      capture();
      render();
      message('Entferne zuerst die Medien der bisherigen Arbeitsgruppe aus allen Schritten.', true);
      return;
    }
    capture();
    render();
  }
});
document.addEventListener('submit', (e) => {
  if (e.target.method === 'dialog') return;
  e.preventDefault();
  let data = Object.fromEntries(new FormData(e.target));
  guard(async () => {
    if (['account-control', 'mfa-form', 'reset-form', 'codes-saved'].includes(e.target.id))
      return submitSecurity(e.target, data);
    if (e.target.id === 'login') {
      const r = await api('/login', 'POST', data);
      if (r.step) return showChallenge(r);
      await finishLogin(r);
    } else if (e.target.id === 'enroll') {
      user = await api('/enroll', 'POST', data);
      applyProfile();
      await home();
      if (page === 'home') await openPendingInstruction();
    } else if (e.target.id === 'passwordchange') {
      if (data.new_password !== data.confirm_password)
        throw Error('Die neuen Passwörter stimmen nicht überein.');
      await api('/password', 'POST', {
        current_password: data.current_password,
        new_password: data.new_password,
      });
      resetSession();
      render();
      message('Passwort geändert. Bitte melde dich erneut an.');
    } else if (e.target.id === 'resourceform' && user?.role === 'editor') {
      await submitResource(e.target, data);
    } else if (user?.role === 'admin') {
      await adminSubmit(e.target, data);
    }
  });
});
window.addEventListener('hashchange', () => {
  if (user) guard(openPendingInstruction);
});
window.addEventListener('pagehide', () => {
  if (scanStream) closeScanner();
});
window.addEventListener('beforeunload', (e) => {
  if (dirty || activeRun()) {
    e.preventDefault();
    e.returnValue = '';
  }
});
// Start WorkAssist
(async () => {
  try {
    user = await api('/me');
    applyProfile();
    await guard(async () => {
      await home();
      if (page === 'home') await openPendingInstruction();
    });
  } catch (e) {
    render();
  }
})();
