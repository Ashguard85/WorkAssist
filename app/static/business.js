'use strict';
let securityData = null,
  securityAction = null;
const passwordLength = () => (document.documentElement.dataset.test ? '12' : '15');

function showChallenge(reply) {
  const setup = reply.step === 'setup';
  page = 'mfa';
  armSecurityTimer(300, 'challenge');
  nav();
  show(`<section class="panel login secure-card">
 <p class="eyebrow">Anmeldung · Schritt 2 von 2</p>
 <h1>${setup ? 'Anmeldung absichern' : 'Anmeldung bestätigen'}</h1>
 ${
   setup
     ? `<p>Öffne deine Authenticator-App und füge ein Konto hinzu. Scanne diesen QR-Code. Gib dann die sechs Ziffern aus der App ein.</p>
 <img class="setup-qr" src="data:image/png;base64,${reply.qr}" alt="QR-Code für die Einrichtung. Alternativ den Schlüssel unten eingeben.">
 <details><summary>Schlüssel von Hand eingeben</summary><code class="one-time">${esc(reply.secret)}</code></details>
 <p class="subtle">Bewahre den Schlüssel vertraulich auf. Nach der Einrichtung erhältst du acht Ersatzcodes.</p>`
     : `<p>Gib den aktuellen Code aus deiner Authenticator-App ein.</p>
 <details><summary>Kein Zugriff auf die App?</summary><p>Gib einen deiner einmaligen Ersatzcodes ein. Richte anschliessend eine neue App ein. Deine bisherigen Sitzungen werden beendet.</p></details>`
 }
 <form id="mfa-form"><label class="field">${setup ? 'Sechsstelliger Code' : 'App-Code oder Ersatzcode'}<input autocomplete="one-time-code" name="code" spellcheck="false" maxlength="90" ${setup ? 'inputmode="numeric" pattern="[0-9]{6}"' : ''} required></label>
 <p class="subtle">Diese Anmeldung ist fünf Minuten gültig.</p>
 <div class="actions">${btn('Abbrechen', 'authcancel')}<button class="primary">Bestätigen</button></div></form>
 </section>`);
}

function showRecoveryCodes(codes) {
  page = 'codes';
  limitSecretLifetime(300);
  show(`<section class="panel login secure-card"><p class="eyebrow">Zweiter Faktor aktiviert</p>
 <h1>Ersatzcodes sichern</h1><p>Du siehst diese Codes nur einmal. Sie werden spätestens nach fünf Minuten ausgeblendet. Bewahre sie getrennt vom Passwort sicher auf. Jeder Code gilt einmal und ermöglicht den Wechsel deiner Authenticator-App.</p>
 <ol class="backup-codes">${codes.map((c) => `<li><code>${esc(c)}</code></li>`).join('')}</ol>
 <p>Bei einem Gerätewechsel sind frühere Ersatzcodes ungültig.</p>
 <form id="codes-saved"><label class="check-option"><input type="checkbox" required> Ich habe die Codes sicher abgelegt.</label><button class="primary">Zur Startseite</button></form></section>`);
}

function showReset() {
  page = 'reset';
  show(`<section class="panel login secure-card"><p class="eyebrow">Kontozugang</p><h1>Passwort zurücksetzen</h1>
 <p>Du brauchst den einmaligen Code der Administration. Er gilt 15 Minuten. Der zweite Faktor bleibt bestehen.</p>
 <form id="reset-form">${field('Zurücksetzcode', 'code', '', 'password', 'one-time-code')}
 ${field('Neues Passwort', 'new_password', '', 'password', 'new-password')}
 ${field('Neues Passwort wiederholen', 'confirm_password', '', 'password', 'new-password')}
 <p>Verwende mindestens ${passwordLength()} Zeichen.</p><div class="actions">${btn('Abbrechen', 'authcancel')}<button class="primary">Passwort setzen</button></div></form></section>`);
}

async function finishLogin(account) {
  user = account;
  applyProfile();
  await home();
  if (page === 'home') await openPendingInstruction();
}

async function submitSecurity(form, data) {
  if (form.id === 'mfa-form') {
    form.elements.code.value = '';
    const result = await api('/security/confirm', 'POST', data);
    if (result.step) return showChallenge(result);
    if (result.recovery_codes.length) return showRecoveryCodes(result.recovery_codes);
    return finishLogin(result.account);
  }
  if (form.id === 'codes-saved') {
    clearTimeout(secretTimer);
    return finishLogin(await api('/me'));
  }
  if (form.id === 'reset-form') {
    if (data.new_password !== data.confirm_password)
      throw Error('Die neuen Passwörter stimmen nicht überein.');
    await api('/security/reset', 'POST', { code: data.code, new_password: data.new_password });
    resetSession();
    render();
    message('Passwort geändert. Bitte melde dich mit dem neuen Passwort an.');
    return;
  }
  if (form.id === 'account-control' && user?.role === 'admin' && securityAction) {
    const { id, action } = securityAction;
    form.elements.password.value = '';
    const result = await api('/security/accounts/' + encodeURIComponent(id) + '/' + action, 'POST', {
      password: data.password,
    });
    if (result.code) {
      securityAction = null;
      limitSecretLifetime(result.expires_in);
      show(`<section class="panel login secure-card"><h1>Einmaliger Zurücksetzcode</h1>
      <p>Übermittle diesen Code ausschliesslich an <strong>${esc(securityData.accounts.find((a) => a.id === id).name)}</strong> über einen gesicherten Kanal. Der Code gilt 15 Minuten. Alle bisherigen Sitzungen des Kontos sind beendet.</p>
      <code class="one-time">${esc(result.code)}</code><p>Der Code wird nur hier angezeigt. Auf der Anmeldeseite «Zurücksetzcode verwenden» wählen.</p>
      ${btn('Code ausblenden', 'security', 'primary')}</section>`);
      return;
    }
    await openSecurity();
    message('Alle Sitzungen für das Konto wurden beendet.');
  }
}

const securityLabels = {
  login: 'Anmeldung',
  login_mfa: 'Anmeldung mit MFA',
  login_failed: 'Anmeldung fehlgeschlagen',
  logout: 'Abmeldung',
  password_changed: 'Passwort geändert',
  password_reset: 'Passwort zurückgesetzt',
  reset_issued: 'Zurücksetzcode erstellt',
  sessions_revoked: 'Sitzungen beendet',
  recovery_used: 'Ersatzcode eingesetzt',
  mfa_activated: 'MFA eingerichtet',
  mfa_replaced: 'MFA neu eingerichtet',
  mfa_failed: 'Zweiter Faktor abgelehnt',
  scan_rejected: 'Datei abgelehnt',
  scan_unavailable: 'Dateiprüfung fehlgeschlagen',
  media_upload: 'Medium gespeichert',
  export_zip: 'Datenpaket erstellt',
  export_pdf: 'PDF erstellt',
  export_qr: 'QR-Code erstellt',
  user_create: 'Konto erstellt',
  user_status: 'Kontostatus geändert',
  assign_user: 'Zuordnung geändert',
  device_create: 'Arbeitsplatz erstellt',
  device_status: 'Arbeitsplatzstatus geändert',
  device_code: 'Gerätecode erstellt',
  device_registered: 'Arbeitsplatz verbunden',
  device_assign: 'Arbeitsplatz zugeordnet',
  create: 'Anleitung erstellt',
  save: 'Entwurf gespeichert',
  submit: 'Zur Prüfung eingereicht',
  approve: 'Freigegeben',
  publish: 'Veröffentlicht',
  return: 'Zurückgegeben',
  withdraw: 'Zurückgezogen',
  new_revision: 'Revision erstellt',
  repair_code: 'Nummer berichtigt',
  site_create: 'Standort erstellt',
  group_create: 'Gruppe erstellt',
  profile_create: 'Profil erstellt',
  profile_update: 'Profil geändert',
  resource_create: 'Stammdaten erstellt',
  resource_update: 'Stammdaten geändert',
};
function mib(bytes) {
  return (bytes / 1048576).toLocaleString('de-CH', { maximumFractionDigits: 2 }) + ' MiB';
}
async function openSecurity() {
  const data = await api('/security/overview');
  clearTimeout(secretTimer);
  if (!user || user.role !== 'admin') return;
  securityData = data;
  securityAction = null;
  enrollmentCode = '';
  page = 'security';
  adminTab = 'security';
  render();
}
function securityTable(columns, rows) {
  const head = columns.map((label) => `<th role="columnheader">${label}</th>`).join('');
  const body = rows
    .map(
      (row) =>
        '<tr role="row">' +
        row
          .map(
            (value, i) =>
              `<td role="cell">${i === 0 ? '' : `<span class="sec-caption" aria-hidden="true">${columns[i]}</span>`}<div>${value}</div></td>`,
          )
          .join('') +
        '</tr>',
    )
    .join('');
  return `<table class="sec-table" role="table"><thead role="rowgroup"><tr role="row">${head}</tr></thead><tbody role="rowgroup">${body}</tbody></table>`;
}
function securityPanel() {
  const s = securityData,
    needed = s.accounts.filter((a) => a.required && a.active);
  const count = needed.filter((a) => a.enrolled).length;
  const scan = { ok: 'Erreichbar', offline: 'Nicht erreichbar', disabled: 'Ausgeschaltet' };
  const status =
    s.scanner === 'ok'
      ? ''
      : s.scanner === 'offline'
        ? 'Der Virenscanner ist nicht erreichbar. Neue Uploads sind gesperrt.'
        : 'Im Testmodus ist die Dateiprüfung ausgeschaltet.';
  const card = (title, value, detail) =>
    `<section class="panel sec-stat"><h2>${title}</h2><strong>${value}</strong><p>${detail}</p></section>`;
  show(`<div class="intro"><div><div class="eyebrow">WorkAssist Administration</div><h1>Sicherheit</h1><p>${s.mode === 'business' ? 'Geschäftsbetrieb' : 'Testmodus · Nur Beispieldaten'}</p></div>${btn('Aktualisieren', 'security')}</div>
 ${orgNav()}
 <div class="security-grid">
 ${card('Zweiter Faktor', needed.length ? count + ' von ' + needed.length : 'Keine Pflicht', 'Aktive Konten mit MFA-Pflicht, die bereits eingerichtet sind')}
 ${card('Dateiprüfung', scan[s.scanner], 'ClamAV · Status beim letzten Abruf')}
 ${card('Medienspeicher', mib(s.total), 'von ' + mib(s.capacity) + ' insgesamt')}
 </div>
 ${status ? `<p class="notice">${status}</p>` : ''}
 <section class="panel tablewrap"><h2>Konten und Sitzungen</h2><p>Nach ${s.idle} Minuten Inaktivität endet die Sitzung für Administration, Redaktion und QM. Gerätezugänge verwaltest du unter «Arbeitsplätze».</p>
 ${securityTable(
   ['Konto', 'Zweiter Faktor', 'Sitzungen', 'Aktion'],
   s.accounts.map((a) => [
     `<strong>${esc(a.name)}</strong><br>${esc(labels[a.role])}`,
     a.enrolled ? 'Aktiv' : a.required ? 'Einrichtung offen' : 'Keine Pflicht',
     a.sessions,
     !a.active
       ? 'Deaktiviert'
       : a.id === user.id
         ? 'Eigenes Konto'
         : `<div class="row">${btn('Passwort zurücksetzen', 'secreset', '', a.id)}${btn('Sitzungen beenden', 'secrevoke', '', a.id)}</div>`,
   ]),
 )}</section>
 <section class="panel"><h2>Speicher und Exporte</h2><p>Pro Arbeitsgruppe sind ${mib(s.group_capacity)} verfügbar. Ein Export darf höchstens ${s.export_mib} MiB umfassen. Pro Konto sind ${s.daily} Exporte je UTC-Tag möglich.</p>
 <ul class="usage-list">${s.storage.map((g) => `<li><span>${esc(g.name)}</span><strong>${mib(g.bytes)}</strong></li>`).join('')}</ul></section>
 <section class="panel tablewrap"><h2>Aktivitätsprotokoll</h2><p>Die letzten 100 Ereignisse in der Ortszeit deines Geräts. Die Kennung bezeichnet das betroffene Objekt.</p>
 ${securityTable(
   ['Zeit', 'Aktion', 'Konto', 'Ziel'],
   s.events.map((e) => [
     esc(new Date(e.at).toLocaleString('de-CH')),
     esc(securityLabels[e.action] || e.action),
     esc(
       e.actor === 'anonymous'
         ? 'Anmeldeversuch'
         : e.actor === 'local-operator'
           ? 'Lokale Administration'
           : e.actor,
     ),
     esc(e.target === 'unknown' ? 'Unbekannt' : e.target),
   ]),
 )}</section>`);
}
function confirmAccountAction(id, action) {
  const who = securityData.accounts.find((a) => a.id === id);
  if (!who || who.id === user.id || !who.active) return;
  const reset = action === 'reset';
  securityAction = { id, action };
  show(`<section class="panel login secure-card"><p class="eyebrow">Administration · Sicherheit</p>
 <h1>${reset ? 'Passwort zurücksetzen' : 'Sitzungen beenden'}</h1>
 <p>Alle Sitzungen und offenen Codes von <strong>${esc(who.name)}</strong> werden ungültig. ${reset ? 'Bestätige die Identität der Person, bevor du einen einmaligen Code ausstellst. Die MFA-Einrichtung bleibt erhalten.' : 'Die Person muss sich erneut anmelden.'}</p>
 <form id="account-control">${field('Dein Administrationspasswort', 'password', '', 'password', 'current-password')}
 <div class="actions">${btn('Abbrechen', 'security')}<button class="primary">${reset ? 'Code erstellen' : 'Jetzt beenden'}</button></div></form></section>`);
}

// The server enforces expiry independently. Clear sensitive, already rendered data as well.
let securityTimer,
  warningTimer,
  secretTimer,
  hideAt = 0;
function clearSecurityTimers() {
  [securityTimer, warningTimer, secretTimer].forEach(clearTimeout);
  hideAt = 0;
  document.querySelector('#idle-warning')?.remove();
}
function limitSecretLifetime(seconds) {
  clearTimeout(secretTimer);
  const displayed = page;
  secretTimer = setTimeout(() => {
    if (page !== displayed) return;
    if (page === 'codes' || (page === 'security' && main.querySelector('code.one-time')))
      location.replace('/');
  }, seconds * 1000);
}
function armSecurityTimer(seconds, kind = 'staff') {
  clearTimeout(securityTimer);
  clearTimeout(warningTimer);
  document.querySelector('#idle-warning')?.remove();
  hideAt = Date.now() + seconds * 1000;
  if (kind === 'staff' && seconds > 50) {
    warningTimer = setTimeout(
      () => {
        if (!user || user.role === 'player') return;
        const note = document.createElement('div');
        note.id = 'idle-warning';
        note.setAttribute('role', 'alert');
        note.innerHTML =
          'Deine Sitzung endet bald. Speichere offene Änderungen. ' + btn('Angemeldet bleiben', 'stay');
        document.body.append(note);
      },
      (seconds - 45) * 1000,
    );
  }
  securityTimer = setTimeout(expireScreen, seconds * 1000);
}
function expireScreen() {
  if (!hideAt || Date.now() + 5 < hideAt) return;
  if (user?.role === 'player') return clearSecurityTimers();
  resetSession();
  render();
  message('Die Sitzung ist abgelaufen. Bitte melde dich wieder an.');
}
document.addEventListener('visibilitychange', () => {
  if (!document.hidden) expireScreen();
});
