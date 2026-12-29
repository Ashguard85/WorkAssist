'use strict';
let library = [],
  mediaSearch = '',
  recorder = null,
  recordingStream = null;
function formatted(t) {
  return esc(t)
    .replace(/\*\*([^*\n]+)\*\*/g, '<strong>$1</strong>')
    .replace(/(^|\n)- /g, '$1• ')
    .replace(/\n/g, '<br>');
}
function formatText(a) {
  const t = document.querySelector('[name=text]');
  if (!t) return;
  const start = t.selectionStart,
    end = t.selectionEnd,
    chosen = t.value.slice(start, end);
  const val =
    a === 'formatbold'
      ? '**' + (chosen || 'Text') + '**'
      : (chosen || 'Eintrag')
          .split('\n')
          .map((x) => '- ' + x)
          .join('\n');
  t.setRangeText(val, start, end, 'select');
  dirty = true;
  t.focus();
}

const mediaUrl = (a, v) =>
  '/api/v1/media/' + encodeURIComponent(a.id) + '/file' + (v ? '?version=' + encodeURIComponent(v) : '');
function markedImage(m, v = '', decorative = false) {
  const a = m.asset;
  if (!a) return '';
  const w = a.width || 800,
    h = a.height || 600,
    k = Math.min(w, h) * 0.035;
  const marks = (m.markers || [])
    .map((q) => {
      const x = (q.x * w) / 100,
        y = (q.y * h) / 100;
      const stroke = `stroke="#9b241a" stroke-width="${k * 0.16}"`;
      if (q.kind === 'circle') return `<circle cx="${x}" cy="${y}" r="${k}" ${stroke} fill="none"/>`;
      if (q.kind === 'number')
        return `<circle cx="${x}" cy="${y}" r="${k}" fill="#405e13" stroke="white" stroke-width="${k * 0.1}"/><text x="${x}" y="${y + k * 0.35}" font-size="${k * 1.1}" font-weight="bold" fill="white" text-anchor="middle">${q.number}</text>`;
      const dx = x < 3 * k ? -1 : 1,
        dy = y < 3 * k ? -1 : 1;
      return `<path d="M${x - dx * 2 * k} ${y - dy * 2 * k}L${x} ${y}M${x - dx * k} ${y}L${x} ${y}L${x} ${y - dy * k}" ${stroke} fill="none" stroke-linecap="round" stroke-linejoin="round"/>`;
    })
    .join('');
  return `<div class="marked-image"><img src="${esc(mediaUrl(a, v))}" alt="${decorative ? '' : esc(m.description)}" width="${w}" height="${h}"><svg viewBox="0 0 ${w} ${h}" aria-hidden="true" focusable="false">${marks}</svg></div>`;
}
function mediaDisplay(s, v = '', tile = false) {
  const all = (s.media || []).filter((m) => m.asset);
  if (!all.length) return illustration(s.art);
  if (tile) {
    const m = all.find((x) => x.asset.kind === 'image');
    return m ? `<div class="art media-tile">${markedImage(m, v, true)}</div>` : illustration(s.art);
  }
  return `<div class="media-stack">${all
    .map((m) => {
      const a = m.asset,
        src = esc(mediaUrl(a, v));
      return `<figure class="media-figure">${a.kind === 'image' ? markedImage(m, v) : a.kind === 'video' ? `<video controls preload="metadata" playsinline src="${src}" aria-label="${esc(m.description)}"></video>` : `<audio controls preload="metadata" src="${src}" aria-label="${esc(m.description)}"></audio>`}<figcaption>${esc(m.description)}</figcaption></figure>`;
    })
    .join('')}</div>`;
}
function libraryCards(items, attach = false) {
  return (
    items
      .map(
        (a) =>
          `<article class="media-card">${a.kind === 'image' ? `<img src="${esc(mediaUrl(a))}" alt="" loading="lazy">` : `<div class="media-placeholder">${a.kind === 'video' ? 'Video' : 'Audio'}</div>`}<strong>${esc(a.title)}</strong><small>${a.kind === 'image' ? 'Bild' : a.kind === 'video' ? 'Video' : 'Audio'} · ${(a.size / 1024 / 1024).toFixed(2)} MB</small>${attach ? `<button type="button" data-act="mediaattach" data-id="${esc(a.id)}" aria-label="Hinzufügen – ${esc(a.title)}">Hinzufügen</button>` : `<a href="${esc(mediaUrl(a))}" target="_blank" rel="noopener">Datei ansehen</a>`}</article>`,
      )
      .join('') || '<p>Keine Medien gefunden.</p>'
  );
}
function uploadForm() {
  return `<section class="media-upload"><h3>Medium hinzufügen</h3><p class="subtle">Bild bis 8 MB; Audio und Video bis 32 MB. JPEG, PNG, WebP, MP4, WebM, MP3, WAV, Ogg.</p><label class="field">Datei auswählen<input type="file" id="mediafile" accept="image/jpeg,image/png,image/webp,video/mp4,video/webm,audio/*"></label><label class="field">Foto aufnehmen<input type="file" id="camerafile" accept="image/jpeg,image/png,image/webp" capture="environment"></label><label class="field">Name des Mediums<input id="medianame" maxlength="200" placeholder="z. B. Schrauben auf dem Tisch"></label><div class="row">${btn('Datei hochladen', 'mediaupload', 'primary')}${btn('Sprache aufnehmen', 'recordstart')}${btn('Aufnahme stoppen', 'recordstop')}</div><p id="recordstatus" role="status"></p></section>`;
}
function editorMedia(s) {
  return `<section class="media-section"><h2>Bilder, Videos und Sprache</h2><p>Füge bis zu vier Medien zum Schritt hinzu. Beschreibe auch, was darauf zu sehen oder zu hören ist. Nenne die Bedeutung von Bildmarkierungen. Für Audio und Video: Erfasse alle für die Arbeit wichtigen gesprochenen und sichtbaren Informationen auch als Text.</p>${!(s.media || []).length && s.art !== 'none' ? illustration(s.art) : ''}${(s.media || []).map((m, i) => `<article class="media-edit" data-media="${i}"><div class="row spaced"><strong>${esc(m.asset?.title || 'Medium')}</strong>${btn('Medium entfernen', 'mediaremove', 'danger', String(i))}</div>${mediaDisplay({ media: [m], art: 'none' })}<label class="field">Beschreibung / Textalternative (bei Audio und Video auch gesprochener Inhalt)<textarea data-description="${i}" maxlength="2000">${esc(m.description)}</textarea></label>${m.asset?.kind === 'image' ? `<h3>Bildmarkierungen</h3><p class="subtle">Position in Prozent vom linken und oberen Bildrand. Wähle eine Position im Bild oder gib die Werte ein.</p><div class="marker-controls" data-marker-form="${i}"><label>Form<select class="mark-kind"><option value="arrow">Pfeil</option><option value="circle">Kreis</option><option value="number">Nummer</option></select></label><label>Links (%)<input class="mark-x" type="number" min="5" max="95" value="50"></label><label>Oben (%)<input class="mark-y" type="number" min="5" max="95" value="50"></label><label>Nummer<input class="mark-number" type="number" min="1" max="99" value="${(m.markers || []).length + 1}"></label>${btn('Markierung setzen', 'markeradd', '', String(i))}</div><ol>${(m.markers || []).map((q, j) => `<li><div class="row spaced"><span>${{ arrow: 'Pfeil', circle: 'Kreis', number: 'Nummer ' + q.number }[q.kind]} · ${q.x} / ${q.y}</span>${btn('Entfernen', 'markerremove', '', i + ':' + j)}</div></li>`).join('')}</ol>` : ''}</article>`).join('')}${uploadForm()}<h3>Aus der Medienbibliothek wählen</h3><label class="field">Medien suchen<input id="mediasearch" value="${esc(mediaSearch)}" type="search"></label><div class="media-grid" id="mediaresults">${libraryCards(
    library.filter(
      (a) =>
        (!doc || a.group_id === doc.group_id) &&
        a.title.toLowerCase().includes(mediaSearch.toLowerCase()),
    ),
    true,
  )}</div></section>`;
}
async function loadLibrary() {
  library = await api('/media');
}
function libraryPage() {
  show(
    `<div class="intro"><div><div class="eyebrow">WorkAssist Studio</div><h1>Medienbibliothek</h1><p>Medien einmal hochladen und mehrfach verwenden.</p></div>${btn('Arbeitsanleitungen', 'home')}</div><section class="panel">${user.role === 'editor' ? `<label class="field">Arbeitsgruppe für neue Medien<select id="librarygroup">${user.groups.length !== 1 ? '<option value="">Gruppe wählen</option>' : ''}${groupOptions(user.groups, libraryGroup || (user.groups.length === 1 ? user.groups[0].id : ''))}</select></label>${uploadForm()}` : ''}<label class="field">Medien suchen<input id="mediasearch" type="search" value="${esc(mediaSearch)}"></label><div class="media-grid" id="mediaresults">${libraryCards(library.filter((a) => (!doc || a.group_id === doc.group_id) && a.title.toLowerCase().includes(mediaSearch.toLowerCase())))}</div></section>`,
  );
}
function captureMedia() {
  if (!doc || !$('#editfields')) return;
  const s = doc.content.steps[selected];
  document.querySelectorAll('[data-description]').forEach((el) => {
    const m = s.media?.[Number(el.dataset.description)];
    if (m) m.description = el.value;
  });
}
function uploadGroup() {
  const group = doc?.group_id || $('#librarygroup')?.value;
  if (!group || !user.groups.some((g) => g.id === group))
    throw Error('Bitte eine gültige Arbeitsgruppe auswählen.');
  return group;
}
async function uploadBlob(file, title, group = uploadGroup()) {
  if (!file?.size) throw Error('Bitte zuerst eine Datei auswählen.');
  if (file.size > 32 * 1024 * 1024) throw Error('Datei zu gross (maximal 32 MB).');
  const mime = file.type.split(';')[0] || 'application/octet-stream';
  const r = await fetch(
    '/api/v1/media?title=' + encodeURIComponent(title) + '&group_id=' + encodeURIComponent(group),
    { method: 'POST', headers: { 'Content-Type': mime, 'X-WorkAssist': '1' }, body: file },
  );
  const j = await r.json();
  if (!r.ok) {
    if (r.status === 401) {
      resetSession();
      render();
    } else if (r.status === 403 && !doc) {
      libraryGroup = '';
      user = await api('/me');
      await loadLibrary();
      render();
    }
    throw Error(typeof j.detail === 'string' ? j.detail : 'Upload nicht möglich.');
  }
  if (!doc) libraryGroup = group;
  await loadLibrary();
  return j;
}
function attachAsset(a) {
  const s = doc.content.steps[selected];
  s.media ??= [];
  if (s.media.length >= 4) throw Error('Pro Schritt sind höchstens vier Medien möglich.');
  if (s.media.some((m) => m.asset_id === a.id)) throw Error('Dieses Medium ist bereits zugeordnet.');
  s.media.push({ asset_id: a.id, asset: a, description: a.title, markers: [] });
  dirty = true;
}
async function mediaAct(a, id) {
  if (a === 'medialibrary') {
    if (dirty && !confirm('Ungespeicherte Änderungen verwerfen?')) return;
    dirty = false;
    doc = null;
    page = 'media';
    await loadLibrary();
    render();
    return;
  }
  if (doc) capture();
  if (a === 'recordstart') {
    if (doc && (doc.content.steps[selected].media || []).length >= 4)
      throw Error('Pro Schritt sind höchstens vier Medien möglich.');
    if (recorder?.state === 'recording') return;
    if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder)
      throw Error(
        'Aufnahme nicht verfügbar. HTTPS oder localhost erforderlich. Alternativ Audiodatei hochladen.',
      );
    const targetGroup = uploadGroup(),
      account = user;
    recordingStream = await navigator.mediaDevices.getUserMedia({ audio: true });
    const chunks = [];
    try {
      recorder = new MediaRecorder(recordingStream);
    } catch (e) {
      recordingStream.getTracks().forEach((t) => t.stop());
      throw e;
    }
    recorder.ondataavailable = (e) => {
      if (e.data.size) chunks.push(e.data);
    };
    const originalDoc = doc,
      originalStep = selected,
      title = $('#medianame')?.value.trim() || 'Sprachaufnahme ' + new Date().toLocaleString('de-CH');
    const r = recorder;
    const picker = $('#librarygroup') || $('#editfields [name=group_id]');
    if (picker) picker.disabled = true;
    r.onstop = () => {
      recordingStream.getTracks().forEach((t) => t.stop());
      clearTimeout(r.limit);
      const blob = new Blob(chunks, { type: r.mimeType });
      guard(async () => {
        if (user !== account || user?.role !== 'editor') return;
        let a;
        try {
          a = await uploadBlob(blob, title, targetGroup);
        } finally {
          if (picker) picker.disabled = false;
        }
        if (doc === originalDoc && doc && selected === originalStep && page === 'edit') {
          capture();
          attachAsset(a);
        }
        render();
        message(
          'Sprachaufnahme gespeichert. Arbeitsgruppe ' +
            groupName(account.groups.find((g) => g.id === targetGroup)),
        );
      });
    };
    r.start();
    r.limit = setTimeout(() => {
      if (r.state === 'recording') r.stop();
    }, 120000);
    $('#recordstatus').textContent = 'Aufnahme läuft. Maximal 2 Minuten. Wähle Aufnahme stoppen.';
    return;
  }
  if (a === 'recordstop') {
    if (recorder?.state === 'recording') {
      recorder.stop();
      $('#recordstatus').textContent = 'Aufnahme wird gespeichert.';
    } else message('Keine laufende Aufnahme.');
    return;
  }
  if (a === 'mediaupload') {
    if (doc && (doc.content.steps[selected].media || []).length >= 4)
      throw Error('Pro Schritt sind höchstens vier Medien möglich.');
    const file = $('#mediafile')?.files[0] || $('#camerafile')?.files[0];
    const title = $('#medianame')?.value.trim() || file?.name || '';
    const group = uploadGroup(),
      picker = $('#librarygroup') || $('#editfields [name=group_id]');
    if (picker) picker.disabled = true;
    try {
      const asset = await uploadBlob(file, title, group);
      if (doc) {
        capture();
        attachAsset(asset);
      }
      render();
      message('Medium gespeichert. Arbeitsgruppe ' + groupName(user.groups.find((g) => g.id === group)));
    } finally {
      if (picker) picker.disabled = false;
    }
    return;
  }
  if (a === 'mediaattach') attachAsset(library.find((x) => x.id === id));
  else if (a === 'mediaremove') {
    doc.content.steps[selected].media.splice(Number(id), 1);
    dirty = true;
  } else if (a === 'markeradd') {
    const form = document.querySelector(`[data-marker-form="${id}"]`);
    const kind = form.querySelector('.mark-kind').value,
      x = Number(form.querySelector('.mark-x').value),
      y = Number(form.querySelector('.mark-y').value),
      number = Number(form.querySelector('.mark-number').value);
    if (
      ![x, y].every((v) => Number.isFinite(v) && v >= 5 && v <= 95) ||
      !Number.isInteger(number) ||
      number < 1 ||
      number > 99
    )
      throw Error('Position 5–95 %, Nummer 1–99 eingeben.');
    const m = doc.content.steps[selected].media[Number(id)];
    m.markers ??= [];
    if (m.markers.length >= 30) throw Error('Höchstens 30 Markierungen.');
    m.markers.push({ kind, x, y, number });
    dirty = true;
  } else if (a === 'markerremove') {
    const [i, j] = id.split(':').map(Number);
    doc.content.steps[selected].media[i].markers.splice(j, 1);
    dirty = true;
  }
  render();
}
document.addEventListener('input', (e) => {
  if (e.target.id === 'mediasearch') {
    mediaSearch = e.target.value;
    $('#mediaresults').innerHTML = libraryCards(
      library.filter(
        (a) =>
          (!doc || a.group_id === doc.group_id) &&
          a.title.toLowerCase().includes(mediaSearch.toLowerCase()),
      ),
      !!doc,
    );
  }
});
document.addEventListener('click', (e) => {
  const img = e.target.closest('.media-edit .marked-image');
  if (!img) return;
  const form = img.closest('.media-edit').querySelector('.marker-controls');
  if (!form) return;
  const r = img.getBoundingClientRect();
  form.querySelector('.mark-x').value = Math.max(
    5,
    Math.min(95, Math.round(((e.clientX - r.left) / r.width) * 100)),
  );
  form.querySelector('.mark-y').value = Math.max(
    5,
    Math.min(95, Math.round(((e.clientY - r.top) / r.height) * 100)),
  );
});
