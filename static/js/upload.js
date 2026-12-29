// VeriDocs AI — Document Upload

let appId = null;
let uploadedDocs = [];

function initUpload(aid) {
  appId = aid;
  loadUploadedDocs();
  setupDropZone();
}

function setupDropZone() {
  const zone = document.getElementById('drop-zone');
  if (!zone) return;
  ['dragenter', 'dragover'].forEach(e =>
    zone.addEventListener(e, ev => { ev.preventDefault(); zone.classList.add('drag-over'); })
  );
  ['dragleave', 'dragend'].forEach(e =>
    zone.addEventListener(e, () => zone.classList.remove('drag-over'))
  );
  zone.addEventListener('drop', ev => {
    ev.preventDefault();
    zone.classList.remove('drag-over');
    Array.from(ev.dataTransfer.files).forEach(f => uploadFile(f));
  });
}

async function loadUploadedDocs() {
  if (!appId) return;
  const base = window.APP_BASE || '';
  const res = await fetch(`${base}/api/applications/${appId}/documents`);
  if (!res || !res.ok) return;
  uploadedDocs = await res.json();
  renderDocList();
}

function renderDocList() {
  const list = document.getElementById('uploaded-docs-list');
  if (!list) return;
  if (!uploadedDocs.length) {
    list.innerHTML = '<div style="text-align:center;padding:1.5rem;color:#64748b;">No documents uploaded yet</div>';
    const btn = document.getElementById('btn-proceed');
    if (btn) btn.disabled = true;
    return;
  }
  list.innerHTML = uploadedDocs.map(doc => `
    <div class="doc-item" id="doc-item-${doc.id}" style="display:flex;align-items:center;gap:0.75rem;padding:0.75rem;background:#f8fafc;border:1px solid #e2e8f0;border-radius:8px;margin-bottom:0.5rem;">
      <span style="font-size:1.5rem;">${getDocIcon(doc.mime_type)}</span>
      <div style="flex:1;min-width:0;">
        <div style="font-weight:600;font-size:0.9rem;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${doc.original_filename}</div>
        <div style="font-size:0.75rem;color:#64748b;">${doc.document_category} · ${formatFileSize(doc.file_size || 0)}</div>
      </div>
      <span style="font-size:0.7rem;padding:0.15rem 0.5rem;border-radius:999px;background:#dcfce7;color:#166534;">${doc.upload_status}</span>
      <button onclick="removeDoc(${doc.id})" style="background:none;border:none;color:#dc2626;cursor:pointer;font-size:1.2rem;line-height:1;">×</button>
    </div>
  `).join('');
  const btn = document.getElementById('btn-proceed');
  if (btn) btn.disabled = false;
}

function getDocIcon(mime) {
  if (!mime) return '📄';
  if (mime.includes('pdf')) return '📋';
  if (mime.includes('image')) return '🖼️';
  return '📄';
}

function formatFileSize(bytes) {
  if (bytes < 1024) return bytes + ' B';
  if (bytes < 1048576) return (bytes / 1024).toFixed(1) + ' KB';
  return (bytes / 1048576).toFixed(1) + ' MB';
}

async function uploadFile(file) {
  const ALLOWED = ['application/pdf', 'image/jpeg', 'image/png'];
  const MAX_SIZE = 16 * 1024 * 1024;
  if (!ALLOWED.includes(file.type)) {
    if (typeof showNotification === 'function') showNotification('Invalid file type. Use PDF, JPG, or PNG.', 'error');
    return;
  }
  if (file.size > MAX_SIZE) {
    if (typeof showNotification === 'function') showNotification('File too large. Maximum 16MB.', 'error');
    return;
  }
  const category = document.getElementById('doc-category')?.value || 'supporting_proof';
  const progressItem = addProgressItem(file.name);
  const fd = new FormData();
  fd.append('file', file);
  fd.append('document_category', category);
  const base = window.APP_BASE || '';
  const uploadUrl = `${base}/api/applications/${appId}/documents`;

  const xhr = new XMLHttpRequest();
  xhr.upload.onprogress = e => {
    if (e.lengthComputable) updateProgressItem(progressItem, Math.round((e.loaded / e.total) * 100), 'uploading');
  };
  xhr.onload = () => {
    if (xhr.status === 201) {
      updateProgressItem(progressItem, 100, 'done');
      loadUploadedDocs();
      // Fire event so required-docs list can mark item as uploaded
      try {
        const data = JSON.parse(xhr.responseText);
        document.dispatchEvent(new CustomEvent('docUploaded', {detail: {category: fd.get('document_category'), doc: data}}));
      } catch(e) {}
      if (typeof showNotification === 'function') showNotification(`${file.name} uploaded successfully`, 'success');
    } else {
      updateProgressItem(progressItem, 0, 'error');
      let msg = 'Upload failed';
      try { msg = JSON.parse(xhr.responseText).error || msg; } catch(e) {}
      if (typeof showNotification === 'function') showNotification(msg + ': ' + file.name, 'error');
    }
    setTimeout(() => progressItem.remove(), 2000);
  };
  xhr.onerror = () => {
    updateProgressItem(progressItem, 0, 'error');
    if (typeof showNotification === 'function') showNotification('Network error uploading ' + file.name, 'error');
  };
  xhr.open('POST', uploadUrl);
  xhr.send(fd);
}

function addProgressItem(filename) {
  const container = document.getElementById('upload-progress-list');
  const el = document.createElement('div');
  el.style.cssText = 'background:#f8fafc;border-radius:8px;padding:0.75rem;margin-bottom:0.5rem;';
  el.innerHTML = `
    <div style="display:flex;justify-content:space-between;margin-bottom:0.3rem;">
      <span style="font-size:0.85rem;font-weight:500;">${filename}</span>
      <span class="progress-pct" style="font-size:0.8rem;color:#64748b;">0%</span>
    </div>
    <div style="height:4px;background:#e2e8f0;border-radius:999px;overflow:hidden;">
      <div class="progress-fill" style="height:100%;width:0%;background:linear-gradient(135deg,#4f46e5,#7c3aed);border-radius:999px;transition:width 0.3s;"></div>
    </div>
  `;
  if (container) container.appendChild(el);
  return el;
}

function updateProgressItem(el, pct, status) {
  const fill = el.querySelector('.progress-fill');
  const pctEl = el.querySelector('.progress-pct');
  if (fill) {
    fill.style.width = pct + '%';
    if (status === 'done') fill.style.background = '#059669';
    if (status === 'error') fill.style.background = '#dc2626';
  }
  if (pctEl) pctEl.textContent = status === 'done' ? '✓' : status === 'error' ? '✗' : pct + '%';
}

function removeDoc(docId) {
  uploadedDocs = uploadedDocs.filter(d => d.id !== docId);
  renderDocList();
}

function handleFileInput(input) {
  Array.from(input.files).forEach(f => uploadFile(f));
  input.value = '';
}
