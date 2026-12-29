// VeriDocs AI — Multi-step Application Form

let currentStep = 0;
let totalSteps = 0;
let appId = null;
let serviceType = null;
let formData = {};

function initForm(aid, service, steps) {
  appId = aid;
  serviceType = service;
  totalSteps = steps;
  showStep(0);
  loadSavedData();
}

function showStep(step) {
  document.querySelectorAll('.form-step').forEach((el, i) => {
    el.style.display = i === step ? 'block' : 'none';
  });
  document.querySelectorAll('.step-nav-item').forEach((el, i) => {
    el.classList.toggle('active', i === step);
    el.classList.toggle('completed', i < step);
  });
  currentStep = step;
  updateProgressBar();
  updateNavButtons();
  window.scrollTo({ top: 0, behavior: 'smooth' });
}

function updateProgressBar() {
  const pct = totalSteps > 1 ? Math.round((currentStep / (totalSteps - 1)) * 100) : 0;
  const bar = document.getElementById('progress-fill');
  const label = document.getElementById('progress-label');
  if (bar) bar.style.width = pct + '%';
  if (label) label.textContent = `Step ${currentStep + 1} of ${totalSteps}`;
}

function updateNavButtons() {
  const prev = document.getElementById('btn-prev');
  const next = document.getElementById('btn-next');
  const submit = document.getElementById('btn-submit-form');
  if (prev) prev.disabled = currentStep === 0;
  if (next) next.style.display = currentStep < totalSteps - 1 ? 'inline-flex' : 'none';
  if (submit) submit.style.display = currentStep === totalSteps - 1 ? 'inline-flex' : 'none';
}

function nextStep() {
  if (!validateCurrentStep()) return;
  collectStepData();
  if (currentStep < totalSteps - 1) showStep(currentStep + 1);
  saveDraft();
}

function prevStep() {
  collectStepData();
  if (currentStep > 0) showStep(currentStep - 1);
}

function validateCurrentStep() {
  const stepEl = document.querySelectorAll('.form-step')[currentStep];
  if (!stepEl) return true;
  let valid = true;
  stepEl.querySelectorAll('[required]').forEach(input => {
    input.style.borderColor = '';
    if (!input.value.trim()) {
      input.style.borderColor = '#dc2626';
      if (valid) input.focus();
      valid = false;
    }
  });
  if (!valid && typeof showNotification === 'function') {
    showNotification('Please fill in all required fields.', 'error');
  }
  return valid;
}

function collectStepData() {
  const stepEl = document.querySelectorAll('.form-step')[currentStep];
  if (!stepEl) return;
  stepEl.querySelectorAll('input, select, textarea').forEach(el => {
    if (el.name) {
      if (el.type === 'checkbox') formData[el.name] = el.checked;
      else formData[el.name] = el.value;
    }
  });
  const sameAddr = document.getElementById('same_address');
  if (sameAddr && sameAddr.checked) {
    ['house', 'street', 'city', 'state', 'pin', 'country'].forEach(f => {
      formData[`perm_${f}`] = formData[`present_${f}`] || '';
    });
  }
}

async function saveDraft() {
  if (!appId) return;
  const res = await fetch((window.APP_BASE||'')+`/api/applications/${appId}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ form_data: formData }),
  });
  if (res && res.ok) {
    const indicator = document.getElementById('save-indicator');
    if (indicator) {
      indicator.textContent = '✓ Saved';
      indicator.style.color = '#059669';
      setTimeout(() => { indicator.textContent = ''; }, 2000);
    }
  }
}

async function loadSavedData() {
  if (!appId) return;
  const res = await fetch((window.APP_BASE||'')+`/api/applications/${appId}`);
  if (!res || !res.ok) return;
  const app = await res.json();
  formData = app.form_data || {};
  Object.entries(formData).forEach(([key, val]) => {
    const el = document.querySelector(`[name="${key}"]`);
    if (el) {
      if (el.type === 'checkbox') el.checked = val;
      else el.value = val;
    }
  });
}

async function submitForm() {
  if (!validateCurrentStep()) return;
  collectStepData();
  await saveDraft();
  window.location.href = `/application/${appId}/upload`;
}

function toggleSameAddress(checked) {
  const permFields = document.getElementById('perm-address-fields');
  if (permFields) permFields.style.display = checked ? 'none' : 'block';
}

// ---- initApplicationForm: called from application_form.html ----
async function initApplicationForm(aid) {
  if (!aid) {
    // No app ID - redirect to service selection
    window.location.href = (window.APP_BASE||'')+'/services';
    return;
  }
  appId = aid;

  const res = await fetch((window.APP_BASE||'')+`/api/applications/${appId}`);
  if (!res || !res.ok) { window.location.href = (window.APP_BASE||'')+'/dashboard'; return; }
  const app = await res.json();
  serviceType = app.service_type || 'passport';
  formData = app.form_data || {};

  document.getElementById('form-title').textContent =
    serviceType.replace(/_/g,' ').replace(/\b\w/g,c=>c.toUpperCase()) + ' Application';
  document.getElementById('form-subtitle').textContent =
    (app.application_type||'').replace(/_/g,' ').replace(/\b\w/g,c=>c.toUpperCase());
  document.getElementById('next-step-btn').style.display = 'inline-flex';
  document.getElementById('next-step-btn').href = `/application/${appId}/upload`;

  const sections = getFormSectionsForService(serviceType);
  totalSteps = sections.length;
  renderFormSections(sections);
  renderProgressSteps(sections);
  populateFromData(formData);
  showStep(0);
}

function getFormSectionsForService(svc) {
  const passport = [
    { title: 'A. Personal Information', fields: [
      {name:'given_name',label:'Given Name',type:'text',required:true},
      {name:'surname',label:'Surname',type:'text',required:true},
      {name:'dob',label:'Date of Birth',type:'text',placeholder:'DD/MM/YYYY',required:true},
      {name:'place_of_birth',label:'Place of Birth',type:'text',required:true},
      {name:'gender',label:'Gender',type:'select',options:['Male','Female','Other'],required:true},
      {name:'marital_status',label:'Marital Status',type:'select',options:['Single','Married','Divorced','Widowed']},
      {name:'citizenship',label:'Citizenship',type:'text',placeholder:'Indian',required:true},
    ]},
    { title: 'B. Family Information', fields: [
      {name:'father_name',label:"Father's Full Name",type:'text'},
      {name:'mother_name',label:"Mother's Full Name",type:'text'},
      {name:'spouse_name',label:'Spouse Name (if married)',type:'text'},
    ]},
    { title: 'C. Contact Information', fields: [
      {name:'mobile',label:'Mobile Number',type:'tel',required:true},
      {name:'email',label:'Email Address',type:'email',required:true},
      {name:'alt_contact',label:'Alternative Contact',type:'text'},
    ]},
    { title: 'D. Present Address', fields: [
      {name:'present_house',label:'House/Flat No',type:'text',required:true},
      {name:'present_street',label:'Street / Colony',type:'text',required:true},
      {name:'present_city',label:'City',type:'text',required:true},
      {name:'present_state',label:'State',type:'text',required:true},
      {name:'present_pin',label:'PIN Code',type:'text',required:true},
      {name:'present_country',label:'Country',type:'text',placeholder:'India'},
    ]},
    { title: 'E. Permanent Address', fields: [
      {name:'same_address_check',label:'Same as Present Address',type:'checkbox'},
      {name:'perm_house',label:'House/Flat No',type:'text'},
      {name:'perm_street',label:'Street / Colony',type:'text'},
      {name:'perm_city',label:'City',type:'text'},
      {name:'perm_state',label:'State',type:'text'},
      {name:'perm_pin',label:'PIN Code',type:'text'},
    ]},
    { title: 'F. Previous Passport', fields: [
      {name:'existing_passport',label:'Do you have an existing passport?',type:'select',options:['No','Yes - Valid','Yes - Expired']},
      {name:'passport_number',label:'Passport Number (if any)',type:'text'},
      {name:'passport_issue_date',label:'Issue Date',type:'text',placeholder:'DD/MM/YYYY'},
      {name:'passport_expiry_date',label:'Expiry Date',type:'text',placeholder:'DD/MM/YYYY'},
    ]},
    { title: 'G. Application Details', fields: [
      {name:'application_category',label:'Application Category',type:'select',options:['Normal','Tatkal']},
      {name:'passport_type',label:'Passport Type',type:'select',options:['Ordinary','Official','Diplomatic']},
      {name:'booklet_preference',label:'Booklet Preference',type:'select',options:['36 Pages','60 Pages']},
    ]},
    { title: 'H. Supporting Documents', fields: [
      {name:'id_proof_type',label:'Identity Proof Type',type:'select',options:['Aadhaar Card','Voter ID','PAN Card','Driving Licence']},
      {name:'address_proof_type',label:'Address Proof Type',type:'select',options:['Aadhaar Card','Utility Bill','Bank Statement','Rental Agreement']},
      {name:'dob_proof_type',label:'Date of Birth Proof',type:'select',options:['Birth Certificate','Matriculation Certificate','PAN Card']},
    ]},
  ];

  const generic = [
    { title: 'Personal Information', fields: [
      {name:'full_name',label:'Full Name',type:'text',required:true},
      {name:'dob',label:'Date of Birth',type:'text',placeholder:'DD/MM/YYYY',required:true},
      {name:'mobile',label:'Mobile Number',type:'tel',required:true},
      {name:'email',label:'Email Address',type:'email',required:true},
    ]},
    { title: 'Address Details', fields: [
      {name:'present_address',label:'Present Address',type:'textarea',required:true},
      {name:'city',label:'City',type:'text',required:true},
      {name:'state',label:'State',type:'text',required:true},
      {name:'pin_code',label:'PIN Code',type:'text',required:true},
    ]},
    { title: 'Supporting Documents', fields: [
      {name:'id_proof_type',label:'Identity Proof',type:'select',options:['Aadhaar Card','PAN Card','Voter ID','Passport']},
      {name:'address_proof_type',label:'Address Proof',type:'select',options:['Aadhaar Card','Utility Bill','Bank Statement']},
    ]},
  ];

  return svc === 'passport' ? passport : generic;
}

function renderFormSections(sections) {
  const container = document.getElementById('form-container');
  container.innerHTML = sections.map((sec, i) => `
    <div class="form-step" id="step-${i}" style="display:none;">
      <div class="card" style="padding:1.5rem;margin-bottom:1rem;">
        <h3 style="margin-bottom:1.25rem;color:var(--secondary);border-bottom:2px solid #eef2ff;padding-bottom:0.5rem;">${sec.title}</h3>
        <div class="fields-grid" style="display:grid;grid-template-columns:repeat(2,1fr);gap:1rem;">
          ${sec.fields.map(f => renderFormField(f)).join('')}
        </div>
      </div>
      <div style="display:flex;justify-content:space-between;margin-top:1rem;">
        ${i > 0 ? '<button type="button" onclick="prevStep()" class="btn btn-outline" id="btn-prev">← Previous</button>' : '<span></span>'}
        <div style="display:flex;gap:0.75rem;align-items:center;">
          <span id="save-indicator" style="font-size:0.85rem;color:var(--success);"></span>
          <button type="button" onclick="saveDraft()" class="btn btn-outline btn-sm">Save Draft</button>
          ${i < sections.length - 1
            ? '<button type="button" onclick="nextStep()" class="btn btn-primary" id="btn-next">Next →</button>'
            : '<button type="button" onclick="submitForm()" class="btn btn-primary" id="btn-submit-form">Save & Upload Documents →</button>'}
        </div>
      </div>
    </div>
  `).join('');
}

function renderFormField(f) {
  const req = f.required ? 'required' : '';
  const ph = f.placeholder ? `placeholder="${f.placeholder}"` : '';
  if (f.type === 'select') {
    const opts = (f.options||[]).map(o => `<option value="${o}">${o}</option>`).join('');
    return `<div class="form-group"><label>${f.label}${f.required?' <span style="color:var(--error)">*</span>':''}</label><select name="${f.name}" ${req}><option value="">Select…</option>${opts}</select></div>`;
  }
  if (f.type === 'checkbox') {
    return `<div class="form-group" style="grid-column:1/-1;display:flex;align-items:center;gap:0.75rem;"><input type="checkbox" name="${f.name}" id="${f.name}" onchange="toggleSameAddress(this.checked)"><label for="${f.name}" style="margin:0;font-weight:500;">${f.label}</label></div>`;
  }
  if (f.type === 'textarea') {
    return `<div class="form-group" style="grid-column:1/-1;"><label>${f.label}${f.required?' <span style="color:var(--error)">*</span>':''}</label><textarea name="${f.name}" rows="3" ${req} ${ph}></textarea></div>`;
  }
  return `<div class="form-group"><label>${f.label}${f.required?' <span style="color:var(--error)">*</span>':''}</label><input type="${f.type}" name="${f.name}" ${req} ${ph}></div>`;
}

function renderProgressSteps(sections) {
  const container = document.getElementById('progress-steps');
  if (!container) return;
  container.innerHTML = sections.map((sec, i) => `
    <div class="step-nav-item" onclick="showStep(${i})" style="cursor:pointer;padding:0.4rem 0.75rem;font-size:0.8rem;border-radius:4px;white-space:nowrap;">
      <span style="font-weight:700;margin-right:0.3rem;">${i+1}.</span>${sec.title.split('.').pop().trim()}
    </div>
  `).join('');
}

function populateFromData(data) {
  if (!data) return;
  Object.entries(data).forEach(([key, val]) => {
    const el = document.querySelector(`[name="${key}"]`);
    if (el) {
      if (el.type === 'checkbox') el.checked = val;
      else el.value = val || '';
    }
  });
}
