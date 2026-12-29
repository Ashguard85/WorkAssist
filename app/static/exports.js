'use strict';
// Download controls belong to Studio, not the accessible work mode.
let printLanguage = 'simple';
function exportPanel(v) {
  if (!v.id || !['published', 'archived', 'withdrawn'].includes(v.state)) return '';
  const current = v.state === 'published';
  return `<section class="panel exports"><h2>Export und Arbeitsplatz</h2><p>${current ? 'Druckversionen vor Arbeitsbeginn digital auf Aktualität prüfen.' : 'Historischer Stand – nicht zur Arbeitsausführung.'}</p><label class="field">Sprache der Druckversion<select id="exportlanguage">${opts(
    [
      ['simple', 'Einfaches Deutsch'],
      ['normal', 'Standarddeutsch'],
    ],
    printLanguage,
  )}</select></label><div class="row export-actions">${btn('PDF – vollständige Anleitung', 'exportfull')}${btn('PDF – visuelle Druckversion', 'exportvisual')}${current ? btn('Arbeitsplatzetikett', 'exportlabel') + btn('QR-Code (PNG)', 'exportqr') : ''}${btn('Datenpaket (ZIP)', 'exportzip')}</div></section>`;
}
async function downloadExport(action) {
  const layout = action.slice(6),
    v = doc?.id;
  if (!v) throw Error('Bitte zuerst eine Anleitung öffnen.');
  const language = $('#exportlanguage')?.value || 'simple';
  const suffix = ['qr', 'zip'].includes(layout)
    ? layout
    : `pdf?layout=${encodeURIComponent(layout)}&language=${encodeURIComponent(language)}`;
  const r = await fetch('/api/v1/versions/' + encodeURIComponent(v) + '/export/' + suffix, {
    cache: 'no-store',
  });
  if (!r.ok) {
    if (r.status === 401) {
      resetSession();
      render();
      throw Error('Deine Anmeldung ist abgelaufen. Bitte melde dich erneut an.');
    }
    let j;
    try {
      j = await r.json();
    } catch {}
    throw Error(typeof j?.detail === 'string' ? j.detail : 'Export nicht möglich.');
  }
  const blob = await r.blob(),
    url = URL.createObjectURL(blob),
    a = document.createElement('a');
  a.href = url;
  a.download = `WorkAssist-${v}-${layout}.${layout === 'qr' ? 'png' : layout === 'zip' ? 'zip' : 'pdf'}`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 30000);
  message('Export erstellt.');
}
function instructionIdFromHash(hash) {
  const match = /^#anleitung=([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})$/i.exec(
    hash,
  );
  return match ? match[1].toLowerCase() : null;
}
function instructionIdFromLink(raw, origin) {
  try {
    const u = new URL(raw);
    return u.origin === origin && u.pathname === '/' && !u.search && !u.username && !u.password
      ? instructionIdFromHash(u.hash)
      : null;
  } catch {
    return null;
  }
}
async function openPendingInstruction() {
  if (!user || !location.hash.startsWith('#anleitung=')) return;
  const id = instructionIdFromHash(location.hash);
  history.replaceState(null, '', location.pathname + location.search);
  if (!id) {
    message('Dieser QR-Code ist ungültig.', true);
    return;
  }
  if (user.role !== 'player') {
    message('Bitte mit einem Mitarbeitendenkonto oder registrierten Arbeitsplatz öffnen.', true);
    return;
  }
  if (
    activeRun() &&
    !confirm('Möchtest du die aktuelle Aufgabe verlassen? Dein Fortschritt geht verloren.')
  )
    return;
  if (run) {
    stopSpeech();
    run = null;
    complete = paused = false;
    interruption = null;
    page = 'loading';
    render();
  }
  try {
    await act('open', id);
  } catch {
    if (user && page === 'loading') await home();
    message('Diese Anleitung ist nicht verfügbar. Bitte frage deine Betreuungsperson.', true);
  }
}
let scanStream = null,
  scanGeneration = 0;
function closeScanner() {
  scanGeneration++;
  if (scanStream) {
    scanStream.getTracks().forEach((t) => t.stop());
    scanStream = null;
  }
  document.querySelector('#qr-dialog')?.close();
}
function openScanner() {
  const old = document.querySelector('#qr-dialog');
  if (old) old.remove();
  const dialog = document.createElement('dialog');
  dialog.id = 'qr-dialog';
  dialog.setAttribute('aria-labelledby', 'qr-title');
  dialog.innerHTML = `<h2 id="qr-title">QR-Code öffnen</h2><p>Scanne den QR-Code mit deiner Kamera-App oder füge den Link ein.</p><p id="qr-status" role="status"></p><video id="qr-video" muted playsinline hidden aria-label="Kamera-Vorschau"></video><button type="button" id="qr-camera" ${!window.BarcodeDetector || !navigator.mediaDevices?.getUserMedia ? 'disabled' : ''}>Kamera einschalten</button><label class="field">Link zur Arbeitsanleitung<input id="qr-link" type="url" inputmode="url" autocomplete="off"></label><div class="actions"><button type="button" id="qr-close">Schliessen</button><button type="button" class="primary" id="qr-open">Anleitung öffnen</button></div>`;
  document.body.append(dialog);
  dialog.showModal();
  if (!window.BarcodeDetector || !navigator.mediaDevices?.getUserMedia)
    dialog.querySelector('#qr-status').textContent =
      'Die Kamera kann in diesem Browser nicht direkt scannen. Nutze die Kamera-App deines Geräts.';
  const go = async (raw) => {
    const id = instructionIdFromLink(raw, location.origin);
    if (!id) {
      dialog.querySelector('#qr-status').textContent =
        'Dieser Link gehört nicht zu WorkAssist auf diesem Server.';
      return;
    }
    closeScanner();
    await guard(async () => {
      await act('open', id);
    });
  };
  dialog.querySelector('#qr-close').onclick = closeScanner;
  dialog.addEventListener(
    'close',
    () => {
      if (scanStream) closeScanner();
      dialog.remove();
    },
    { once: true },
  );
  dialog.querySelector('#qr-open').onclick = () => go(dialog.querySelector('#qr-link').value.trim());
  dialog.querySelector('#qr-camera').onclick = async () => {
    const gen = ++scanGeneration,
      status = dialog.querySelector('#qr-status'),
      video = dialog.querySelector('#qr-video');
    dialog.querySelector('#qr-camera').disabled = true;
    try {
      const detector = new BarcodeDetector({ formats: ['qr_code'] });
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: { ideal: 'environment' } },
        audio: false,
      });
      if (gen !== scanGeneration || !dialog.open) {
        stream.getTracks().forEach((t) => t.stop());
        return;
      }
      scanStream = stream;
      video.srcObject = stream;
      video.hidden = false;
      await video.play();
      status.textContent = 'Halte den QR-Code vor die Kamera.';
      async function scan() {
        if (gen !== scanGeneration || !dialog.open) return;
        try {
          const codes = await detector.detect(video);
          if (gen !== scanGeneration || !dialog.open) return;
          const valid = codes.find((c) => instructionIdFromLink(c.rawValue, location.origin));
          if (valid) {
            await go(valid.rawValue);
            return;
          }
          if (codes.length) status.textContent = 'Kein WorkAssist-Code. Versuche es erneut.';
          setTimeout(scan, 300);
        } catch {
          status.textContent = 'Scannen nicht möglich. Nutze den Link oder die Kamera-App.';
          if (scanStream) {
            scanStream.getTracks().forEach((t) => t.stop());
            scanStream = null;
          }
          video.hidden = true;
        }
      }
      scan();
    } catch {
      if (gen === scanGeneration && dialog.open) {
        status.textContent = 'Kein Kamerazugriff. Nutze den Link oder die Kamera-App.';
        if (scanStream) {
          scanStream.getTracks().forEach((t) => t.stop());
          scanStream = null;
        }
        video.hidden = true;
      }
    }
  };
}
