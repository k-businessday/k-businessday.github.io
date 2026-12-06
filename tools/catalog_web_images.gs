/**
 * K-BUSINESS DAY 2026 — 카탈로그 웹이미지 만들기 (Google Apps Script)
 *
 * 하는 일
 *  - 「00_참여기업 제품 목록 (선정 737개사)」에서 기업별 로고·제품1·제품2 사진 파일명을 읽고,
 *  - 「참여기업 제품 사진 (바이어 공유용)」의 기업 폴더에서 그 파일을 찾아,
 *  - 긴 변 800픽셀 웹용 축소본(작은 PNG는 원본 그대로)을 새 폴더 「카탈로그 웹이미지」에 `관리번호_LOGO/P1/P2` 이름으로 만들고,
 *  - 사진마다 원래 크기·판정을 「카탈로그 웹이미지 기록」 시트에 남기고,
 *  - 끝나면 축소본을 9MB 이하 ZIP 묶음으로 만든다.
 *  원본 파일·폴더·시트는 읽기만 하고 바꾸지 않는다.
 *
 * 실행: 함수 `start2`를 한 번 실행(권한 허락). 6분 제한 때문에 1분 뒤 자동으로 이어서 돈다.
 *       진행 상황은 `status2` 실행 또는 기록 시트 맨 위 줄에서 확인.
 *       처음부터 다시 하려면 `start2`를 다시 실행(이전 결과 폴더는 그대로 두고 새 폴더를 만든다).
 */
// v2 (12/6 16:30): 투명 배경 보존 — 작은 PNG는 원본 복사, 축소본은 형식 지정 없이 받음. 함수 이름 start2/work2/status2.
const CONFIG = {
  PRODUCT_LIST_ID: '147-wNBKZXkT2KFTajSsaSwhGpofmGvlkzoBM16x4cqs',
  PRODUCT_TAB: '참여기업 제품 목록',
  PHOTO_ROOT_ID: '1srQr8iY8gotVuhdGcKkQ4q2iG0xYQWxW',   // 참여기업 제품 사진 (바이어 공유용)
  OUTPUT_PARENT_ID: '1l6PmW-vyS2S_Ti_GgPu03cTmYnuVWwQI', // 00_주관·관리
  OUTPUT_NAME: '카탈로그 웹이미지',
  SIZE: 800,                       // 긴 변 픽셀
  COPY_PNG_MAX: 1.5 * 1024 * 1024, // 이보다 작은 PNG는 원본 그대로 복사(투명 배경 유지)
  SMALL_SHORT_EDGE: 500,           // 짧은 변이 이보다 작으면 "작음"
  ZIP_LIMIT: 9 * 1024 * 1024,      // ZIP 하나 최대 용량
  TIME_LIMIT_MS: 4.5 * 60 * 1000,  // 한 번 실행에서 쓰는 시간
};
const H = { id: '관리번호', receipt: '접수번호 (참고용)', logo: '대표 로고 파일', p1: '대표 제품 1 사진 파일',
            p2: '대표 제품 2 사진 파일', p2name: '대표 제품 2 (영문)' };
const LOG_HEADER = ['관리번호', '접수번호', '구분', '원본 파일명', '원본 형식', '원본 크기(px)', '원본 용량(MB)',
                    '결과', '결과 파일', '결과 형식', '판정', '처리 시각'];

/* ---------- 실행용 ---------- */
function start2() {
  const props = PropertiesService.getUserProperties();
  deleteTriggers_();
  const parent = DriveApp.getFolderById(CONFIG.OUTPUT_PARENT_ID);
  const stamp = Utilities.formatDate(new Date(), 'Asia/Seoul', 'MMdd_HHmm');
  const out = parent.createFolder(`${CONFIG.OUTPUT_NAME}_${stamp}`);
  const zipFolder = out.createFolder('ZIP 묶음');
  const ss = SpreadsheetApp.create(`카탈로그 웹이미지 기록_${stamp}`);
  DriveApp.getFileById(ss.getId()).moveTo(out);
  const sh = ss.getSheets()[0];
  sh.setName('기록');
  sh.getRange(1, 1).setValue('상태: 준비 중');
  sh.getRange(2, 1, 1, LOG_HEADER.length).setValues([LOG_HEADER]).setFontWeight('bold');
  sh.setFrozenRows(2);

  const jobs = buildJobs_();
  const jobFile = out.createFile('작업목록.json', JSON.stringify(jobs), MimeType.PLAIN_TEXT);
  props.setProperties({ OUT: out.getId(), ZIP: zipFolder.getId(), LOG: ss.getId(), JOBS: jobFile.getId(),
                        NEXT: '0', TOTAL: String(jobs.length), PHASE: 'images' });
  sh.getRange(1, 1).setValue(`상태: 진행 중 0 / ${jobs.length}`);
  console.log(`작업 시작: 사진 ${jobs.length}개. 결과 폴더: ${out.getUrl()}`);
  work2();
}

function status2() {
  const p = PropertiesService.getUserProperties().getProperties();
  const msg = `단계 ${p.PHASE || '-'} / 처리 ${p.NEXT || 0} / 전체 ${p.TOTAL || 0}` +
              (p.OUT ? `\n결과 폴더: https://drive.google.com/drive/folders/${p.OUT}` : '');
  console.log(msg);
  return msg;
}

/* ---------- 자동으로 이어서 도는 부분 ---------- */
function work2() {
  const t0 = Date.now();
  const props = PropertiesService.getUserProperties();
  const p = props.getProperties();
  deleteTriggers_();
  if (p.PHASE === 'zip') return makeZips_(t0);
  if (p.PHASE === 'done') return;

  const jobs = JSON.parse(DriveApp.getFileById(p.JOBS).getBlob().getDataAsString());
  const out = DriveApp.getFolderById(p.OUT);
  const sh = SpreadsheetApp.openById(p.LOG).getSheets()[0];
  const folders = folderMap_();
  let i = Number(p.NEXT);
  const rows = [];
  while (i < jobs.length && Date.now() - t0 < CONFIG.TIME_LIMIT_MS) {
    rows.push(processJob_(jobs[i], folders, out));
    i++;
    if (rows.length >= 25) { flush_(sh, rows); props.setProperty('NEXT', String(i)); }
  }
  flush_(sh, rows);
  props.setProperty('NEXT', String(i));
  sh.getRange(1, 1).setValue(`상태: 진행 중 ${i} / ${jobs.length}`);
  if (i >= jobs.length) {
    props.setProperty('PHASE', 'zip');
    props.setProperty('ZIPNEXT', '0');
    sh.getRange(1, 1).setValue(`상태: 축소 끝 ${jobs.length}개 — ZIP 묶는 중`);
  }
  ScriptApp.newTrigger('work2').timeBased().after(60 * 1000).create();
}

/* ---------- 작업 목록 ---------- */
function buildJobs_() {
  const sh = SpreadsheetApp.openById(CONFIG.PRODUCT_LIST_ID).getSheetByName(CONFIG.PRODUCT_TAB);
  const v = sh.getDataRange().getDisplayValues();
  const hdr = v[0].map(s => String(s).trim());
  const col = {};
  Object.keys(H).forEach(k => {
    col[k] = hdr.indexOf(H[k]);
    if (col[k] < 0) throw new Error('제품 목록에서 머리글을 찾지 못함: ' + H[k]);
  });
  const jobs = [];
  v.slice(1).forEach(r => {
    const id = String(r[col.id]).trim();
    if (!id) return;
    const receipt = String(r[col.receipt]).trim();
    jobs.push({ id, receipt, kind: 'LOGO', name: String(r[col.logo]).trim() });
    jobs.push({ id, receipt, kind: 'P1', name: String(r[col.p1]).trim() });
    if (String(r[col.p2name]).trim()) jobs.push({ id, receipt, kind: 'P2', name: String(r[col.p2]).trim() });
  });
  return jobs;
}

function folderMap_() {
  const cache = CacheService.getScriptCache();
  const hit = cache.get('FOLDERS');
  if (hit) return JSON.parse(hit);
  const map = {};
  const it = DriveApp.getFolderById(CONFIG.PHOTO_ROOT_ID).getFolders();
  while (it.hasNext()) {
    const f = it.next();
    const m = f.getName().match(/접수0*(\d+)_/);
    if (m) map[m[1]] = f.getId();
  }
  cache.put('FOLDERS', JSON.stringify(map), 21600);
  return map;
}

/* ---------- 사진 한 장 ---------- */
function processJob_(job, folders, out) {
  const now = Utilities.formatDate(new Date(), 'Asia/Seoul', 'MM-dd HH:mm');
  const row = (fname, mime, px, mb, result, outName, outType, verdict) =>
    [job.id, job.receipt, job.kind, fname, mime, px, mb, result, outName, outType, verdict, now];
  if (!job.name) return row('', '', '', '', '건너뜀', '', '', '파일명 없음');
  if (/보완|요청 중/.test(job.name) && !/\.\w{2,4}$/.test(job.name))
    return row(job.name, '', '', '', '건너뜀', '', '', '보완 요청 중');
  const fid = folders[job.receipt];
  if (!fid) return row(job.name, '', '', '', '실패', '', '', '기업 사진 폴더 없음');
  const file = findFile_(fid, job.name);
  if (!file) return row(job.name, '', '', '', '실패', '', '', '폴더에 파일 없음');

  let meta;
  try { meta = driveMeta_(file.getId()); } catch (e) { return row(job.name, '', '', '', '실패', '', '', '정보 읽기 실패: ' + e); }
  const w = meta.imageMediaMetadata && meta.imageMediaMetadata.width;
  const h = meta.imageMediaMetadata && meta.imageMediaMetadata.height;
  const px = w && h ? `${w}×${h}` : '';
  const mb = meta.size ? (Number(meta.size) / 1048576).toFixed(1) : '';
  const isImage = /^image\//.test(meta.mimeType || '');
  let verdict = isImage ? '정상' : '사진 아님(' + (meta.mimeType || '?') + ')';
  if (isImage && w && h && Math.min(w, h) < CONFIG.SMALL_SHORT_EDGE) verdict = `작음(짧은 변 ${Math.min(w, h)}px)`;
  if (!meta.thumbnailLink && !(meta.mimeType === 'image/png' && Number(meta.size) <= CONFIG.COPY_PNG_MAX))
    return row(job.name, meta.mimeType, px, mb, '실패', '', '', verdict + ' / 축소본 없음');

  let blob = null, how = '';
  if (meta.mimeType === 'image/png' && Number(meta.size) <= CONFIG.COPY_PNG_MAX) {
    blob = file.getBlob(); how = '원본 복사';
  } else {
    const target = w && h ? Math.min(CONFIG.SIZE, Math.max(w, h)) : CONFIG.SIZE;
    blob = fetchThumb_(meta.thumbnailLink, target); how = '축소본';
  }
  if (!blob) return row(job.name, meta.mimeType, px, mb, '실패', '', '', verdict + ' / 축소본 받기 실패');
  const type = blob.getContentType() || '';
  const ext = type.indexOf('webp') >= 0 ? 'webp' : type.indexOf('png') >= 0 ? 'png' : 'jpg';
  const outName = `${job.id}_${job.kind}.${ext}`;
  const old = out.getFilesByName(outName);
  while (old.hasNext()) old.next().setTrashed(true);
  out.createFile(blob.setName(outName));
  return row(job.name, meta.mimeType, px, mb, '완료(' + how + ')', outName, type, verdict);
}

function findFile_(folderId, name) {
  const folder = DriveApp.getFolderById(folderId);
  const exact = folder.getFilesByName(name);
  if (exact.hasNext()) return exact.next();
  const want = name.toLowerCase().replace(/\s+/g, '');
  const it = folder.getFiles();
  while (it.hasNext()) {
    const f = it.next();
    if (f.getName().toLowerCase().replace(/\s+/g, '') === want) return f;
  }
  return null;
}

function driveMeta_(id) {
  const url = `https://www.googleapis.com/drive/v3/files/${id}?fields=mimeType,size,thumbnailLink,imageMediaMetadata(width,height)&supportsAllDrives=true`;
  const res = UrlFetchApp.fetch(url, { headers: { Authorization: 'Bearer ' + ScriptApp.getOAuthToken() }, muteHttpExceptions: true });
  if (res.getResponseCode() !== 200) throw new Error(res.getResponseCode() + ' ' + res.getContentText().slice(0, 120));
  return JSON.parse(res.getContentText());
}

function fetchThumb_(link, size) {
  const url = link.replace(/=s\d+[^/]*$/, `=s${size}`);
  const tries = [{ muteHttpExceptions: true },
                 { muteHttpExceptions: true, headers: { Authorization: 'Bearer ' + ScriptApp.getOAuthToken() } }];
  for (const opt of tries) {
    try {
      const res = UrlFetchApp.fetch(url, opt);
      if (res.getResponseCode() === 200 && /^image\//.test(res.getBlob().getContentType() || '')) return res.getBlob();
    } catch (e) { /* 다음 방법 */ }
  }
  return null;
}

function flush_(sh, rows) {
  if (!rows.length) return;
  sh.getRange(sh.getLastRow() + 1, 1, rows.length, LOG_HEADER.length).setValues(rows);
  rows.length = 0;
}

/* ---------- ZIP 묶음 ---------- */
function makeZips_(t0) {
  const props = PropertiesService.getUserProperties();
  const p = props.getProperties();
  const out = DriveApp.getFolderById(p.OUT);
  const zipFolder = DriveApp.getFolderById(p.ZIP);
  const sh = SpreadsheetApp.openById(p.LOG).getSheets()[0];
  const names = [];
  const it = out.getFiles();
  while (it.hasNext()) {
    const f = it.next();
    if (/^[A-Z]{3}-K-\d{3}_(LOGO|P1|P2)\./.test(f.getName())) names.push([f.getName(), f.getId(), f.getSize()]);
  }
  names.sort((a, b) => a[0] < b[0] ? -1 : 1);
  let k = Number(p.ZIPNEXT || 0), n = Math.floor(Number(p.ZIPCOUNT || 0));
  while (k < names.length && Date.now() - t0 < CONFIG.TIME_LIMIT_MS) {
    const blobs = []; let bytes = 0;
    while (k < names.length && (bytes + names[k][2] <= CONFIG.ZIP_LIMIT || !blobs.length)) {
      blobs.push(DriveApp.getFileById(names[k][1]).getBlob().setName(names[k][0]));
      bytes += names[k][2]; k++;
    }
    n++;
    zipFolder.createFile(Utilities.zip(blobs, `웹이미지_${String(n).padStart(2, '0')}.zip`));
    props.setProperties({ ZIPNEXT: String(k), ZIPCOUNT: String(n) });
  }
  if (k >= names.length) {
    props.setProperty('PHASE', 'done');
    sh.getRange(1, 1).setValue(`상태: 완료 — 축소본 ${names.length}개, ZIP ${n}개 (${Utilities.formatDate(new Date(), 'Asia/Seoul', 'MM-dd HH:mm')})`);
    console.log('완료');
    return;
  }
  sh.getRange(1, 1).setValue(`상태: ZIP 묶는 중 ${k} / ${names.length}`);
  ScriptApp.newTrigger('work2').timeBased().after(60 * 1000).create();
}

function deleteTriggers_() {
  ScriptApp.getProjectTriggers().forEach(t => { if ((t.getHandlerFunction() === 'work' || t.getHandlerFunction() === 'work2')) ScriptApp.deleteTrigger(t); });
}
