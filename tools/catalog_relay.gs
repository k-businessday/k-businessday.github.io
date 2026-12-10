/**
 * K-BUSINESS DAY 2026 — catalog relay (Google Apps Script, bound to the sheet
 * 「카탈로그 바이어 문의 기록 (K-BUSINESS DAY 2026)」).
 *
 * What it does
 *  1. "Send a message" on a company page → e-mails the company's meeting contact
 *     (reply-to = buyer, cc = 담당 PCO + 사무국) and writes a row to 「문의 기록」.
 *     The buyer never sees the company's address; the address is only in this sheet.
 *  2. Email / WhatsApp button clicks → one row each in 「버튼 클릭」 (no content).
 *  3. Company intake page (supply.html) → 「제품 정보」 (per product), 「회사 정보」 (per company),
 *     uploaded photos / brochures → Drive folder 「카탈로그 기업 제출 파일」 + 「제출 파일」 rows.
 *     Accepted only with the company's own key from 「기업 연락처」.
 *
 * Install (once): 확장 프로그램 > Apps Script > paste this file > 저장 > 배포 > 새 배포 >
 *   유형 "웹 앱", 실행 계정 "나", 액세스 "모든 사용자" > 배포 > 권한 허용 >
 *   웹 앱 URL을 Claude에게 전달(카탈로그 config.json에 넣음).
 * After editing this code: 배포 > 배포 관리 > 연필 > 버전 "새 버전" > 배포 (URL은 그대로).
 * To change the sending account later: install the same script from the other account
 *   (or set 「설정」 보내는 주소 to a Gmail "다른 주소에서 보내기" alias) and send the new URL.
 */
const TAB = { set: '설정', co: '기업 연락처', log: '문의 기록', clk: '버튼 클릭', prod: '제품 정보', comp: '회사 정보', file: '제출 파일' };
const LIMIT_PER_BUYER_HOUR = 5, LIMIT_PER_DAY = 400, MAX_FILE_MB = 15;
const FOLDER_NAME = '카탈로그 기업 제출 파일';

function doPost(e) {
  let d = {};
  try { d = JSON.parse(e.postData.contents || '{}'); } catch (err) { return out({ ok: false, error: 'bad request' }); }
  try {
    if (d.type === 'message') return out(message(d));
    if (d.type === 'inquiry') return out(inquiry(d));
    if (d.type === 'track') return out(track(d));
    if (d.type === 'supplyCheck') return out(supplyCheck(d));
    if (d.type === 'supply') return out(supply(d));
    if (d.type === 'upload') return out(upload(d));
    return out({ ok: false, error: 'unknown type' });
  } catch (err) {
    console.error(err);
    return out({ ok: false, error: 'server' });
  }
}
function doGet() { return out({ ok: true, service: 'K-BUSINESS DAY 2026 catalog relay' }); }
function out(o) { return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON); }

function settings() {
  const v = sh(TAB.set).getRange('A2:B30').getValues(), s = {};
  v.forEach(r => { if (r[0]) s[String(r[0]).trim()] = String(r[1]).trim(); });
  return s;
}
function sh(name) { return SpreadsheetApp.getActiveSpreadsheet().getSheetByName(name); }
function company(id) {
  const v = sh(TAB.co).getDataRange().getValues(), h = v[0];
  const i = v.findIndex((r, n) => n > 0 && String(r[0]).trim() === id);
  if (i < 0) return null;
  const o = {}; h.forEach((k, j) => o[k] = String(v[i][j]).trim()); return o;
}
const clip = (s, n) => String(s == null ? '' : s).replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F]/g, '').trim().slice(0, n);
const okMail = s => /^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$/.test(s);
const html = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c])).replace(/\n/g, '<br>');
const keyOk = d => { const c = company(clip(d.id, 12)); return c && c['입력 키'] && c['입력 키'] === clip(d.key, 40) ? c : null; };

/* ---------- 1. buyer message ---------- */
function message(d) {
  if (d.website) return { ok: true };                       // honeypot: bots fill hidden field
  const b = { name: clip(d.name, 80), company: clip(d.company, 120), country: clip(d.country, 60),
              email: clip(d.email, 120), wa: clip(d.wa, 30), text: clip(d.text, 3000), lang: clip(d.lang, 10) };
  const id = clip(d.id, 12);
  if (!b.name || !b.company || !b.country || !okMail(b.email) || b.text.length < 5 || d.consent !== true) return { ok: false, error: 'missing' };
  const c = company(id);
  if (!c || !okMail(c['담당자 이메일'])) return { ok: false, error: 'company' };

  const cache = CacheService.getScriptCache(), key = 'b:' + b.email.toLowerCase(), day = 'day:' + Utilities.formatDate(new Date(), 'Asia/Seoul', 'yyyyMMdd');
  const nb = Number(cache.get(key) || 0), nd = Number(cache.get(day) || 0);
  if (nb >= LIMIT_PER_BUYER_HOUR || nd >= LIMIT_PER_DAY) return { ok: false, error: 'limit' };

  const s = settings();
  let en = '', ko = '';
  try { if (b.lang !== 'en') en = LanguageApp.translate(b.text, '', 'en'); } catch (err) {}
  try { ko = LanguageApp.translate(b.text, '', 'ko'); } catch (err) {}
  const cc = [s['사무국 참조 메일'], c['담당 PCO'] === '와이즈온' ? s['와이즈온 참조 메일'] : s['프리미어앙트 참조 메일']].filter(okMail).join(',');
  const subject = `[K-BUSINESS DAY 2026] 바이어 문의 / Buyer inquiry – ${c['회사명']} (${id})`;
  const body =
    `<p>K-BUSINESS DAY 2026 온라인 카탈로그를 통해 바이어 문의가 도착했습니다.<br>` +
    `<b>이 메일에 답장하면 바이어에게 바로 전달됩니다.</b> 상담 일정 변경은 담당 PCO(${html(c['담당 PCO'])})와 협의해 주세요.</p>` +
    `<table cellpadding="4" style="border-collapse:collapse;font-size:14px">` +
    `<tr><td><b>Buyer</b></td><td>${html(b.name)}</td></tr><tr><td><b>Company</b></td><td>${html(b.company)}</td></tr>` +
    `<tr><td><b>Country</b></td><td>${html(b.country)}</td></tr><tr><td><b>Email</b></td><td>${html(b.email)}</td></tr>` +
    (b.wa ? `<tr><td><b>WhatsApp</b></td><td>${html(b.wa)}</td></tr>` : '') + `</table>` +
    `<h3 style="font-size:15px">Message (original)</h3><p>${html(b.text)}</p>` +
    (ko ? `<h3 style="font-size:15px">한국어 번역 (자동 번역, 참고용)</h3><p>${html(ko)}</p>` : '') +
    (en ? `<h3 style="font-size:15px">English (machine translation)</h3><p>${html(en)}</p>` : '') +
    `<hr><p style="color:#666;font-size:12px">K-BUSINESS DAY 2026 · 22–23 December 2026 · COEX Conference Room E, Seoul</p>`;
  const name = s['보내는 사람 이름'] || 'K-BUSINESS DAY 2026 Catalog';
  let result = 'sent';
  try {
    if (s['보내는 주소']) GmailApp.sendEmail(c['담당자 이메일'], subject, '', { htmlBody: body, replyTo: b.email, cc: cc || undefined, name, from: s['보내는 주소'] });
    else MailApp.sendEmail(Object.assign({ to: c['담당자 이메일'], subject, htmlBody: body, replyTo: b.email, name }, cc ? { cc } : {}));
    MailApp.sendEmail({ to: b.email, name, subject: `Your message to ${c['회사명']} – K-BUSINESS DAY 2026`,
      htmlBody: `<p>Dear ${html(b.name)},</p><p>Your message has been sent to <b>${html(c['회사명'])}</b>. The company will reply to this e-mail address.</p>` +
                `<p>K-BUSINESS DAY 2026 Secretariat</p>` });
  } catch (err) { result = 'failed: ' + err; }
  cache.put(key, String(nb + 1), 3600); cache.put(day, String(nd + 1), 86400);
  sh(TAB.log).appendRow([new Date(), id, c['회사명'], c['담당 PCO'], b.name, b.company, b.country, b.email, b.wa, b.lang, b.text, en || b.text, ko, result]);
  return { ok: result === 'sent', error: result === 'sent' ? '' : 'send' };
}

/* ---------- 1-2. website Contact form → 사무국 ---------- */
function inquiry(d) {
  if (d.website) return { ok: true };
  const b = { name: clip(d.name, 80), company: clip(d.company, 120), country: clip(d.country, 60),
              email: clip(d.email, 120), topic: clip(d.topic, 60), text: clip(d.text, 3000), lang: clip(d.lang, 10) };
  if (!b.name || !b.company || !okMail(b.email) || b.text.length < 5 || d.consent !== true) return { ok: false, error: 'missing' };
  const cache = CacheService.getScriptCache(), key = 'b:' + b.email.toLowerCase(), day = 'day:' + Utilities.formatDate(new Date(), 'Asia/Seoul', 'yyyyMMdd');
  const nb = Number(cache.get(key) || 0), nd = Number(cache.get(day) || 0);
  if (nb >= LIMIT_PER_BUYER_HOUR || nd >= LIMIT_PER_DAY) return { ok: false, error: 'limit' };
  const s = settings();
  let en = '', ko = '';
  try { ko = LanguageApp.translate(b.text, '', 'ko'); en = LanguageApp.translate(b.text, '', 'en'); } catch (err) {}
  const to = okMail(s['사무국 참조 메일']) ? s['사무국 참조 메일'] : 'info@globalfairs.co.kr';
  let result = 'sent';
  try {
    MailApp.sendEmail({ to, replyTo: b.email, name: s['보내는 사람 이름'] || 'K-BUSINESS DAY 2026',
      subject: `[K-BUSINESS DAY 2026] 사이트 문의: ${b.topic} – ${b.company}`,
      htmlBody: `<p><b>이 메일에 답장하면 문의한 분에게 바로 전달됩니다.</b></p>` +
        `<p>${html(b.name)} / ${html(b.company)} / ${html(b.country)}<br>${html(b.email)}<br>${html(b.topic)}</p>` +
        `<h3 style="font-size:15px">문의 내용(원문)</h3><p>${html(b.text)}</p>` +
        (ko ? `<h3 style="font-size:15px">한국어 번역 (자동 번역, 참고용)</h3><p>${html(ko)}</p>` : '') });
  } catch (err) { result = 'failed: ' + err; }
  cache.put(key, String(nb + 1), 3600); cache.put(day, String(nd + 1), 86400);
  const safe = v => /^[=+\-@]/.test(v) ? "'" + v : v;
  sh(TAB.log).appendRow([new Date(), 'SITE', '사무국 (' + b.topic + ')', '', b.name, b.company, b.country, b.email, '', b.lang, b.text, en, ko, result].map(v => typeof v === 'string' ? safe(v) : v));
  return { ok: true };
}

/* ---------- 2. button clicks ---------- */
function track(d) {
  const id = clip(d.id, 12), btn = clip(d.btn, 12);
  if (!/^[A-Z]{3}-K-\d{3}$/.test(id) || !/^(mail|gmail|outlook|copy|wa)$/.test(btn)) return { ok: false };
  sh(TAB.clk).appendRow([new Date(), id, btn, clip(d.lang, 10)]);
  return { ok: true };
}

/* ---------- 3. company intake ---------- */
function supplyCheck(d) { const c = keyOk(d); return { ok: !!c, company: c ? c['회사명'] : '' }; }

const PROD_COLS = ['n', 'name', 'unit', 'moq', 'l', 'w', 'h', 'kg', 'perBox', 'box20', 'box40', 'hs',
  'lead', 'cap', 'capUnit', 'sample', 'sampleNote', 'shelf', 'storage', 'certs', 'material', 'fobMin', 'fobMax', 'fobCur', 'fobUnit', 'note'];
const COMP_COLS = ['incoterms', 'payment', 'oem', 'att1Ko', 'att1En', 'att1Title', 'att1Phone', 'att1Email', 'att1Days',
  'att2Ko', 'att2En', 'att2Title', 'att2Phone', 'att2Email', 'att2Days', 'sampleIn', 'sampleBoxes', 'sampleNote', 'interp', 'requests'];

function supply(d) {
  const c = keyOk(d); if (!c) return { ok: false, error: 'key' };
  const id = clip(d.id, 12), now = new Date(), by = clip(d.by, 60);
  (d.products || []).slice(0, 2).forEach(p => {
    sh(TAB.prod).appendRow([now, id, c['회사명']].concat(PROD_COLS.map(k => clip(p[k], k === 'note' || k === 'material' ? 500 : 200))).concat([by]));
  });
  const m = d.company || {};
  sh(TAB.comp).appendRow([now, id, c['회사명']].concat(COMP_COLS.map(k => clip(m[k], 500))).concat([by]));
  return { ok: true };
}

function folder() {
  const file = DriveApp.getFileById(SpreadsheetApp.getActiveSpreadsheet().getId());
  const parent = file.getParents().hasNext() ? file.getParents().next() : DriveApp.getRootFolder();
  const it = parent.getFoldersByName(FOLDER_NAME);
  return it.hasNext() ? it.next() : parent.createFolder(FOLDER_NAME);
}
function upload(d) {
  const c = keyOk(d); if (!c) return { ok: false, error: 'key' };
  const id = clip(d.id, 12), kind = clip(d.kind, 20), name = clip(d.name, 120).replace(/[\\/:*?"<>|]/g, '_');
  const mime = clip(d.mime, 80);
  if (!/^(image\/(jpeg|png|webp)|application\/pdf)$/.test(mime)) return { ok: false, error: 'type' };
  const bytes = Utilities.base64Decode(String(d.data || ''));
  if (!bytes.length || bytes.length > MAX_FILE_MB * 1024 * 1024) return { ok: false, error: 'size' };
  const sub = (() => { const f = folder(), it = f.getFoldersByName(id); return it.hasNext() ? it.next() : f.createFolder(id); })();
  const stamp = Utilities.formatDate(new Date(), 'Asia/Seoul', 'MMdd_HHmm');
  const f = sub.createFile(Utilities.newBlob(bytes, mime, `${id}_${kind}_${stamp}_${name}`));
  sh(TAB.file).appendRow([new Date(), id, c['회사명'], kind, name, Math.round(bytes.length / 1024), f.getUrl(), clip(d.by, 60)]);
  return { ok: true };
}
