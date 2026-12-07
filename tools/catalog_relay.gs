/**
 * K-BUSINESS DAY 2026 — catalog relay (Google Apps Script, bound to the sheet
 * 「카탈로그 바이어 문의 기록 (K-BUSINESS DAY 2026)」).
 *
 * What it does
 *  1. "Send a message" on a company page → e-mails the company's meeting contact
 *     (reply-to = buyer, cc = 담당 PCO + 사무국) and writes a row to 「문의 기록」.
 *     The buyer never sees the company's address; the address is only in this sheet.
 *  2. Email / WhatsApp button clicks → one row each in 「버튼 클릭」 (no content).
 *  3. Company intake page (supply.html) → packing, MOQ and HS rows in 「포장 정보」,
 *     accepted only with the company's own key from 「기업 연락처」.
 *
 * Install (once): 확장 프로그램 > Apps Script > paste this file > 배포 > 새 배포 >
 *   유형 "웹 앱", 실행 계정 "나", 액세스 "모든 사용자" > 배포 > 권한 허용 >
 *   웹 앱 URL을 Claude에게 전달(카탈로그 MSG_ENDPOINT에 넣음).
 * To change the sending account later: install the same script from the other account
 *   (or set 「설정」 보내는 주소 to a Gmail "다른 주소에서 보내기" alias) and send the new URL.
 */
const TAB = { set: '설정', co: '기업 연락처', log: '문의 기록', clk: '버튼 클릭', sup: '포장 정보' };
const LIMIT_PER_BUYER_HOUR = 5, LIMIT_PER_DAY = 400;

function doPost(e) {
  let d = {};
  try { d = JSON.parse(e.postData.contents || '{}'); } catch (err) { return out({ ok: false, error: 'bad request' }); }
  try {
    if (d.type === 'message') return out(message(d));
    if (d.type === 'track') return out(track(d));
    if (d.type === 'supply') return out(supply(d));
    if (d.type === 'supplyCheck') return out(supplyCheck(d));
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
const clip = (s, n) => String(s || '').replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F]/g, '').trim().slice(0, n);
const okMail = s => /^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$/.test(s);
const html = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c])).replace(/\n/g, '<br>');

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
    `<hr><p style="color:#666;font-size:12px">K-BUSINESS DAY 2026 · 22–23 December 2026 · COEX Conference E, Seoul</p>`;
  const opt = { to: c['담당자 이메일'], subject, htmlBody: body, replyTo: b.email, name: s['보내는 사람 이름'] || 'K-BUSINESS DAY 2026 Catalog' };
  if (cc) opt.cc = cc;
  let result = 'sent';
  try {
    if (s['보내는 주소']) GmailApp.sendEmail(opt.to, subject, '', { htmlBody: body, replyTo: b.email, cc: opt.cc, name: opt.name, from: s['보내는 주소'] });
    else MailApp.sendEmail(opt);
    MailApp.sendEmail({ to: b.email, name: opt.name, subject: `Your message to ${c['회사명']} – K-BUSINESS DAY 2026`,
      htmlBody: `<p>Dear ${html(b.name)},</p><p>Your message has been sent to <b>${html(c['회사명'])}</b>. The company will reply to this e-mail address.</p>` +
                `<p>Meeting schedules for 22–23 December are arranged by the organizer.</p><hr><p>${html(b.text)}</p>` });
  } catch (err) { result = 'failed: ' + err; }
  cache.put(key, String(nb + 1), 3600); cache.put(day, String(nd + 1), 86400);
  sh(TAB.log).appendRow([new Date(), id, c['회사명'], c['담당 PCO'], b.name, b.company, b.country, b.email, b.wa, b.lang, b.text, en || b.text, ko, result]);
  return { ok: result === 'sent', error: result === 'sent' ? '' : 'send' };
}

function track(d) {
  const id = clip(d.id, 12), btn = clip(d.btn, 12);
  if (!/^[A-Z]{3}-K-\d{3}$/.test(id) || !/^(mail|gmail|outlook|copy|wa)$/.test(btn)) return { ok: false };
  sh(TAB.clk).appendRow([new Date(), id, btn, clip(d.lang, 10)]);
  return { ok: true };
}

function supplyCheck(d) {
  const c = company(clip(d.id, 12));
  return { ok: !!(c && c['입력 키'] && c['입력 키'] === clip(d.key, 40)), company: c ? c['회사명'] : '' };
}
function supply(d) {
  const id = clip(d.id, 12), c = company(id);
  if (!c || !c['입력 키'] || c['입력 키'] !== clip(d.key, 40)) return { ok: false, error: 'key' };
  const rows = (d.products || []).slice(0, 2).map(p => [new Date(), id, c['회사명'], clip(p.n, 2), clip(p.name, 200),
    clip(p.unit, 30), clip(p.moq, 60), clip(p.l, 10), clip(p.w, 10), clip(p.h, 10), clip(p.kg, 10), clip(p.perBox, 20),
    clip(p.box20, 20), clip(p.box40, 20), clip(p.hs, 40), clip(d.by, 60), clip(p.note, 300)]);
  rows.forEach(r => sh(TAB.sup).appendRow(r));
  return { ok: true, saved: rows.length };
}
