const {starter, reserve, details} = JSON.parse(document.querySelector('#demo-data').textContent);
const storageKey = 'home-credit-file-demo-v1';
const select = document.querySelector('#case-id');
const status = document.querySelector('#demo-status');
const result = document.querySelector('#score-result');
const formatPercent = new Intl.NumberFormat('vi', {style: 'percent', maximumFractionDigits: 2});
const profileDetails = new Map(details.map(row => [row.SK_ID_CURR, row]));
const formatNumber = new Intl.NumberFormat('vi');
const pageSize = 25;
let page = 0;
let stored;
try {
  stored = JSON.parse(localStorage.getItem(storageKey)) || {};
} catch {
  stored = {};
}
const imported = new Set((Array.isArray(stored.imported) ? stored.imported : []).filter(id => reserve.includes(id)));
const scores = new Map(Object.entries(stored.scores || {}));

function save() {
  try {
    localStorage.setItem(storageKey, JSON.stringify({imported: [...imported], scores: Object.fromEntries(scores)}));
  } catch {
    status.textContent += ' Trình duyệt không lưu được thay đổi sau khi tải lại trang.';
  }
}

function showScore() {
  const prediction = scores.get(select.value);
  result.textContent = prediction
    ? 'Điểm rủi ro ' + formatPercent.format(prediction.score) + ' · Ngưỡng ' +
      formatPercent.format(prediction.threshold) + (prediction.alert ? ' · Cần rà soát' : ' · Dưới ngưỡng cảnh báo')
    : 'Chưa chấm điểm hồ sơ này.';
}

function renderRows() {
  const ids = [...starter, ...imported];
  const pages = Math.ceil(ids.length / pageSize);
  const rows = ids.slice(page * pageSize, (page + 1) * pageSize).map(id => {
    const row = document.createElement('tr');
    const profile = profileDetails.get(id);
    const score = scores.get(String(id));
    const button = Object.assign(document.createElement('button'), {
      type: 'button', className: 'button small', textContent: 'HC-' + id
    });
    button.addEventListener('click', () => {
      select.value = id;
      showScore();
      select.focus();
    });
    row.insertCell().append(button);
    for (const value of [profile.credit, profile.income]) {
      row.insertCell().textContent = value == null ? '—' : formatNumber.format(value);
    }
    row.insertCell().textContent = score ? formatPercent.format(score.score) : 'Chưa chấm';
    return row;
  });
  document.querySelector('#case-rows').replaceChildren(...rows);
  document.querySelector('#case-page').textContent = (page + 1) + ' / ' + pages;
  document.querySelector('#previous-cases').disabled = page === 0;
  document.querySelector('#next-cases').disabled = page + 1 === pages;
}

document.querySelector('#previous-cases').onclick = () => { page -= 1; renderRows(); };
document.querySelector('#next-cases').onclick = () => { page += 1; renderRows(); };

function render(selected) {
  const ids = [...starter, ...imported];
  select.replaceChildren(...ids.map(id => new Option('HC-' + id, id)));
  if (selected) { select.value = selected; page = Math.floor(ids.indexOf(selected) / pageSize); }
  document.querySelector('#case-count').textContent = ids.length + ' hồ sơ';
  document.querySelector('#download-template').disabled = imported.size === reserve.length;
  showScore();
  renderRows();
}

async function send(url, body) {
  const response = await fetch(url, {method: 'POST', body});
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || 'Thao tác thất bại.');
  return data;
}

document.querySelector('#download-template').addEventListener('click', () => {
  const ids = reserve.filter(id => !imported.has(id)).slice(0, 3);
  const file = new Blob(['source_application_id\r\n' + ids.join('\r\n') + '\r\n'], {type: 'text/csv'});
  const url = URL.createObjectURL(file);
  const link = Object.assign(document.createElement('a'), {href: url, download: 'ho-so-du-phong.csv'});
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});

document.querySelector('#import-form').addEventListener('submit', async event => {
  event.preventDefault();
  const button = event.submitter;
  button.disabled = true;
  status.textContent = 'Đang kiểm tra file…';
  try {
    const {ids} = await send('/api/demo/import', new FormData(event.currentTarget));
    if (ids.some(id => imported.has(id))) throw new Error('File chứa mã đã nhập. Hãy tải mẫu mới.');
    ids.forEach(id => imported.add(id));
    status.textContent = 'Đã nhập ' + ids.length + ' hồ sơ.';
    save();
    render(ids[0]);
  } catch (error) {
    status.textContent = error.message;
  } finally {
    button.disabled = false;
  }
});

select.addEventListener('change', showScore);
document.querySelector('#score-form').addEventListener('submit', async event => {
  event.preventDefault();
  const button = event.submitter;
  const id = select.value;
  button.disabled = true;
  status.textContent = 'Đang chấm điểm…';
  try {
    scores.set(id, await send('/api/demo/score/' + id));
    status.textContent = 'Đã chấm điểm HC-' + id + '.';
    save();
    showScore();
    renderRows();
  } catch (error) {
    status.textContent = error.message;
  } finally {
    button.disabled = false;
  }
});

render();
