'use strict';
let org = { sites: [], groups: [], profiles: [], devices: [] },
  adminTab = 'users',
  editingId = '',
  enrollmentCode = '',
  libraryGroup = '',
  assistMode = 'guided',
  showSpeech = true,
  fontSize = 'large';
const groupName = (g) => [g.name, g.department, g.site_name].filter(Boolean).join(' · ');
const groupOptions = (gs, current) =>
  opts(
    gs.map((g) => [g.id, groupName(g)]),
    current,
  );
const profileOptions = (id) =>
  opts([['', 'Standardprofil'], ...org.profiles.map((p) => [p.id, p.name])], id || '');
const groupSelect = (name, current, gs = org.groups) =>
  `<label class="field">Arbeitsgruppe<select name="${name}" required>${groupOptions(gs, current)}</select></label>`;
const profileSelect = (id) =>
  `<label class="field">Assistenzprofil<select name="profile_id">${profileOptions(id)}</select></label>`;
function groupChecks(ids = []) {
  return `<fieldset class="group-checks"><legend>Arbeitsgruppen</legend>${org.groups.map((g) => `<label><input type="checkbox" name="group_ids" value="${esc(g.id)}" ${ids.includes(g.id) ? 'checked' : ''}>${esc(groupName(g))}</label>`).join('')}</fieldset>`;
}
function profileFields(p = {}) {
  return `${field('Profilname', 'name', p.name || '')}<label class="field">Sprache<select name="language">${opts(
    [
      ['simple', 'Einfaches Deutsch'],
      ['normal', 'Standarddeutsch'],
    ],
    p.language || 'simple',
  )}</select></label><label class="field">Schriftgrösse<select name="size">${opts(
    [
      ['normal', 'Standard'],
      ['large', 'Gross'],
      ['xl', 'Sehr gross'],
    ],
    p.size || 'large',
  )}</select></label><label class="field">Arbeitsmodus<select name="mode">${opts(
    [
      ['guided', 'Geführt'],
      ['checklist', 'Checkliste'],
      ['compact', 'Kompakte Übersicht'],
    ],
    p.mode || 'guided',
  )}</select></label><label class="field"><span><input name="speech" type="checkbox" ${p.speech !== false ? 'checked' : ''}> Vorlesen anzeigen</span></label>`;
}
function applyProfile() {
  const p = user?.profile || {};
  simple = (p.language || user?.language) === 'simple';
  fontSize = p.size || 'large';
  large = fontSize !== 'normal';
  assistMode = p.mode || 'guided';
  showSpeech = p.speech !== false;
}
function orgNav() {
  return `<nav class="row admin-tabs" aria-label="Verwaltungsbereiche">${[
    ['users', 'Benutzer und Rollen'],
    ['org', 'Organisation'],
    ['profiles', 'Assistenzprofile'],
    ['devices', 'Arbeitsplätze'],
    ['security', 'Sicherheit'],
  ]
    .map(
      ([k, l]) =>
        `<button data-act="admintab" data-id="${k}" ${adminTab === k ? 'aria-current="page"' : ''}>${l}</button>`,
    )
    .join('')}</nav>`;
}
function adminV7() {
  let body = '';
  if (adminTab === 'users') {
    const u = list.find((x) => x.id === editingId);
    body = `<div class="two admin-table-layout"><section class="panel tablewrap"><h2>Benutzer</h2><table><thead><tr><th>Name / Rolle</th><th>Arbeitsgruppen</th><th>Aktion</th></tr></thead><tbody>${list.map((x) => `<tr><td><strong>${esc(x.username)}</strong><br>${labels[x.role]} · ${x.active ? 'Aktiv' : 'Deaktiviert'}</td><td>${x.groups.map((g) => esc(groupName(g))).join('<br>') || 'Keine'}</td><td>${btn('Zuordnen', 'assignuser', '', x.id)}${x.id !== user.id ? btn(x.active ? 'Deaktivieren' : 'Aktivieren', 'toggle', '', x.id) : ''}</td></tr>`).join('')}</tbody></table></section><section class="panel">${
      u
        ? `<h2>${esc(u.username)} zuordnen</h2><form id="assignuser">${groupChecks(u.groups.map((g) => g.id))}${profileSelect(u.profile.id)}<button class="primary">Speichern</button>${btn('Abbrechen', 'admincancel')}</form>`
        : `<h2>Neues Konto</h2><form id="newuser">${field('Benutzername', 'username')}${field('Passwort (mindestens ' + passwordLength() + ' Zeichen)', 'password', '', 'password', 'new-password')}<label class="field">Rolle<select name="role">${opts(
            [
              ['player', 'Mitarbeitende'],
              ['editor', 'Redaktion'],
              ['reviewer', 'Qualitätsmanagement'],
              ['admin', 'Administration'],
            ],
            'player',
          )}</select></label><label class="field">Sprache<select name="language">${opts(
            [
              ['simple', 'Einfaches Deutsch'],
              ['normal', 'Standarddeutsch'],
            ],
            'simple',
          )}</select></label>${groupChecks()}<button class="primary">Konto erstellen</button></form>`
    }</section></div>`;
  } else if (adminTab === 'org') {
    body = `<div class="two"><section class="panel"><h2>Standorte und Arbeitsgruppen</h2>${org.sites
      .map(
        (s) =>
          `<section class="org-site"><h3>${esc(s.name)}</h3>${
            org.groups
              .filter((g) => g.site_id === s.id)
              .map((g) => `<p>${esc(g.department)} / <strong>${esc(g.name)}</strong></p>`)
              .join('') || '<p>Noch keine Gruppen.</p>'
          }</section>`,
      )
      .join(
        '',
      )}</section><section class="panel"><h2>Standort hinzufügen</h2><form id="newsite">${field('Name', 'name')}<button class="primary">Standort erstellen</button></form><h2>Arbeitsgruppe hinzufügen</h2><form id="newgroup"><label class="field">Standort<select name="site_id" required>${opts(
      org.sites.map((s) => [s.id, s.name]),
      '',
    )}</select></label>${field('Abteilung', 'department')}${field('Arbeitsgruppe', 'name')}<button class="primary">Arbeitsgruppe erstellen</button></form></section></div>`;
  } else if (adminTab === 'profiles') {
    const p = org.profiles.find((x) => x.id === editingId);
    body = `<div class="two"><section class="panel"><h2>Assistenzprofile</h2><p>Anzeigepräferenzen, keine Diagnosen.</p>${org.profiles.map((x) => `<article class="org-site"><strong>${esc(x.name)}</strong><p>${x.language === 'simple' ? 'Einfaches Deutsch' : 'Standarddeutsch'} · ${esc({ guided: 'Geführt', checklist: 'Checkliste', compact: 'Kompakt' }[x.mode])}</p>${btn('Bearbeiten', 'editprofile', '', x.id)}</article>`).join('') || '<p>Noch keine eigenen Profile.</p>'}</section><section class="panel"><h2>${p ? 'Profil bearbeiten' : 'Neues Profil'}</h2><form id="saveprofile">${profileFields(p)}<button class="primary">Profil speichern</button>${p ? btn('Abbrechen', 'admincancel') : ''}</form></section></div>`;
  } else {
    const d = org.devices.find((x) => x.id === editingId);
    body = `${enrollmentCode ? `<section class="panel notice"><h2>Einmaliger Registrierungscode</h2><p>Auf dem Tablet die Startseite öffnen und den Code eingeben. Gültig für 10 Minuten, nur einmal verwendbar.</p><label class="field">Code<input readonly value="${esc(enrollmentCode)}" autocomplete="off"></label>${btn('Code ausblenden', 'hidecode')}</section>` : ''}<div class="two admin-table-layout"><section class="panel tablewrap"><h2>Gemeinsame Arbeitsplätze</h2><table><thead><tr><th>Gerät</th><th>Status</th><th>Aktion</th></tr></thead><tbody>${org.devices.map((x) => `<tr><td><strong>${esc(x.name)}</strong><br>${esc(groupName(org.groups.find((g) => g.id === x.group_ids[0]) || { department: '', name: 'Keine Gruppe' }))}</td><td>${!x.active ? 'Deaktiviert' : x.registered ? 'Registriert' : 'Nicht registriert'}</td><td>${btn('Bearbeiten', 'editdevice', '', x.id)}${x.active ? btn('Neuer Code', 'devicecode', '', x.id) : ''}${btn(x.active ? 'Deaktivieren' : 'Aktivieren', 'devicestatus', '', x.id)}</td></tr>`).join('') || '<tr><td colspan="3">Noch keine Geräte.</td></tr>'}</tbody></table></section><section class="panel"><h2>${d ? 'Arbeitsplatz bearbeiten' : 'Arbeitsplatz registrieren'}</h2><p>Das Tablet erhält nur Zugriff auf seine Arbeitsgruppe. Keine persönliche Anmeldung erforderlich.</p><form id="savedevice">${field('Gerätename', 'name', d?.name || '')}${groupSelect('group_id', d?.group_ids[0])}${profileSelect(d?.profile.id)}<button class="primary">${d ? 'Speichern' : 'Registrierungscode erstellen'}</button>${d ? btn('Abbrechen', 'admincancel') : ''}</form></section></div>`;
  }
  show(
    `<div class="intro"><div><div class="eyebrow">WorkAssist Administration</div><h1>Verwaltung</h1><p>Arbeitsbereiche, Zugänge und Unterstützung verwalten.</p></div></div>${orgNav()}${body}`,
  );
}
async function adminAction(a, id) {
  if (a === 'admintab') {
    adminTab = id;
    editingId = '';
    enrollmentCode = '';
  } else if (['assignuser', 'editprofile', 'editdevice'].includes(a)) {
    editingId = id;
  } else if (a === 'admincancel') {
    editingId = '';
  } else if (a === 'hidecode') {
    enrollmentCode = '';
  } else if (a === 'devicecode') {
    if (!confirm('Der bisherige Gerätezugang wird widerrufen. Neuen Code erstellen?')) return;
    enrollmentCode = (await api('/workstations/' + id + '/code', 'POST')).code;
    org = await api('/organization');
  } else if (a === 'devicestatus') {
    const d = org.devices.find((x) => x.id === id);
    await api('/workstations/' + id + '/status', 'PATCH', { active: !d.active });
    org = await api('/organization');
    enrollmentCode = '';
  } else return false;
  render();
  return true;
}
async function adminSubmit(form, data) {
  const id = form.id;
  data.profile_id = data.profile_id || null;
  if (['newuser', 'assignuser'].includes(id)) data.group_ids = new FormData(form).getAll('group_ids');
  if (id === 'newsite') await api('/sites', 'POST', data);
  else if (id === 'newgroup') await api('/groups', 'POST', data);
  else if (id === 'newuser') await api('/users', 'POST', data);
  else if (id === 'assignuser') await api('/users/' + editingId + '/assignments', 'PATCH', data);
  else if (id === 'saveprofile') {
    data.speech = !!form.querySelector('[name=speech]').checked;
    await api('/profiles' + (editingId ? '/' + editingId : ''), editingId ? 'PATCH' : 'POST', data);
  } else if (id === 'savedevice') {
    let r = await api(
      '/workstations' + (editingId ? '/' + editingId + '/assignments' : ''),
      editingId ? 'PATCH' : 'POST',
      data,
    );
    enrollmentCode = r.code || '';
  } else return false;
  editingId = '';
  list = await api('/users');
  org = await api('/organization');
  render();
  message('Gespeichert.');
  return true;
}
function instructionSettings(doc) {
  const gs = user.groups || [];
  return `${!doc.id ? groupSelect('group_id', doc.group_id, gs) : `<p>Arbeitsgruppe: <strong>${esc(groupName(gs.find((g) => g.id === doc.group_id) || { department: '', name: 'Unbekannt' }))}</strong></p>`}<label class="field">Durchführung<select name="documentation">${opts(
    [
      ['session', 'Abhaken – nur laufende Sitzung'],
      ['view', 'Nur anzeigen'],
    ],
    doc.content.documentation || 'session',
  )}</select></label>`;
}
function displayOverview(c, viewOnly) {
  show(
    `<div class="intro"><div><div class="eyebrow">${viewOnly ? 'Nur anzeigen' : 'Übersicht'}</div><h1>${esc(c.title)}</h1><p>${viewOnly ? 'Lies die Anleitung in deinem Tempo.' : 'Du siehst alle Arbeitsschritte. Starte die Arbeit, wenn du bereit bist.'}</p></div></div><section class="panel"><h2>Materialien und Werkzeuge</h2><ul>${c.materials.map((x) => `<li>${esc(x)}</li>`).join('')}</ul></section><div class="overview-steps">${c.steps.map((s, i) => `<article class="panel"><h2>${i + 1}. ${esc(simple ? s.simple : s.title)}</h2>${s.kind !== 'instruction' ? `<p class="notice">${s.kind === 'safety' ? 'Sicherheitshinweis' : 'Kontrolle'}</p>` : ''}${mediaDisplay(s, run.id)}${simple ? '' : `<p>${formatted(s.text)}</p>`}</article>`).join('')}</div><div class="actions">${btn('Zurück', 'home')}${viewOnly ? '' : btn('Arbeit starten', 'compactstart', 'primary')}</div>`,
  );
}
function checklistPlayer(c) {
  show(
    `<div class="intro"><div><h1>${esc(c.title)}</h1><p>${step} von ${c.steps.length} erledigt</p></div></div><section class="panel checklist-run"><ol>${c.steps.map((s, i) => `<li ${i === step ? 'aria-current="step"' : ''} class="${i === step ? 'current-check' : ''}"><span>${i < step ? '✓ Erledigt' : i === step ? 'Jetzt' : 'Danach'}</span><h2>${i + 1}. ${esc(simple ? s.simple : s.title)}</h2>${i === step ? `${mediaDisplay(s, run.id)}${simple ? '' : `<p>${formatted(s.text)}</p>`}${speechButtons()}${btn('Erledigt – weiter', 'next', 'primary')}` : ''}</li>`).join('')}</ol></section><div class="actions"><button data-act="prev" ${step === 0 ? 'disabled' : ''}>Zurück</button>${btn('Pause', 'pause')}</div>`,
  );
}
