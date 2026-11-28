const {starter, reserve} = JSON.parse(document.querySelector('#demo-data').textContent);
const storageKey = 'home-credit-file-demo-v1';
const select = document.querySelector('#case-id');
const status = document.querySelector('#demo-status');
const result = document.querySelector('#score-result');
const formatPercent = new Intl.NumberFormat('vi', {style: 'percent', maximumFractionDigits: 2});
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

function render(selected) {
  const ids = [...starter, ...imported];
  select.replaceChildren(...ids.map(id => new Option('HC-' + id, id)));
  if (selected) select.value = selected;
  document.querySelector('#case-count').textContent = ids.length + ' hồ sơ';
  document.querySelector('#download-template').disabled = imported.size === reserve.length;
  showScore();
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
  } catch (error) {
    status.textContent = error.message;
  } finally {
    button.disabled = false;
  }
});

render();
