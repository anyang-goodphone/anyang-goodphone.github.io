/**
 * 우리동네 착한휴대폰 · 실제 개통 후기 API (Google Apps Script 웹 앱)
 *
 * 이 파일은 홈페이지 저장소의 `docs/review-api.gs` 사본입니다.
 * Apps Script 프로젝트를 새로 만들 때 이 내용을 그대로 붙여넣고
 * [배포] → [새 배포] → 유형 '웹 앱' / 실행 계정 '나' / 액세스 '모든 사용자'로 배포한 뒤,
 * 나오는 웹 앱 URL(.../exec)을 `index.html`·`vip/index.html`의 `REVIEW_API_URL`에 넣습니다.
 *
 * 데이터: 구글 시트 '우리동네 착한휴대폰_개통후기' (아래 SPREADSHEET_ID)
 *   후기 탭  A ID / B 작성일시 / C 닉네임 / D 한줄평 / E 개통기종 / F 상태 / G 비고
 *            F 상태가 '숨김'인 줄은 홈페이지에 나오지 않습니다.
 *   설정 탭  B1 = 관리자 키 (/admin/ 페이지에 내장 — 2026-12-18부터 별도 입력 없음)
 */

var SPREADSHEET_ID = '1J9SXW1HMg7Jq2xd-hfU38MnlV00YaZRDfFghu7FDDlI';
var SHEET_NAME = '후기';
var SETUP_SHEET = '설정';
var CODE_VERSION = '2026-12-19-2';

var MAX_NICK = 12;
var MAX_BODY = 300;
var MAX_MODEL = 40;
var DUP_WINDOW_MS = 90 * 1000;

function doGet(e) {
  var p = (e && e.parameter) || {};
  var action = p.action || 'list';
  if (action === 'ping') return json_({ ok: true, service: 'review-api', version: CODE_VERSION });
  if (action === 'list') return json_(publicList_());
  return json_({ ok: false, error: 'unknown_action' });
}

function doPost(e) {
  var body = {};
  try {
    body = JSON.parse((e && e.postData && e.postData.contents) || '{}');
  } catch (err) {
    return json_({ ok: false, error: 'bad_json' });
  }
  var action = body.action || 'add';
  try {
    if (action === 'add') return json_(addReview_(body));
    if (action === 'admin_list') {
      if (!isAdmin_(body.key)) return json_({ ok: false, error: 'auth' });
      return json_(adminList_());
    }
    if (action === 'set_state') {
      if (!isAdmin_(body.key)) return json_({ ok: false, error: 'auth' });
      return json_(setState_(body));
    }
    if (action === 'delete') {
      if (!isAdmin_(body.key)) return json_({ ok: false, error: 'auth' });
      return json_(remove_(body));
    }
    return json_({ ok: false, error: 'unknown_action' });
  } catch (err) {
    return json_({ ok: false, error: 'server_error', message: String(err) });
  }
}

/* ===== 내부 ===== */

function isAdmin_(key) {
  var saved = adminKey_();
  return !!saved && String(key || '') === saved;
}

function adminKey_() {
  try {
    var ss = SpreadsheetApp.openById(SPREADSHEET_ID);
    var sh = ss.getSheetByName(SETUP_SHEET);
    if (!sh) return '';
    return String(sh.getRange('B1').getValue() || '').trim();
  } catch (err) {
    return '';
  }
}

function json_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}

function sheet_() {
  var ss = SpreadsheetApp.openById(SPREADSHEET_ID);
  var sh = ss.getSheetByName(SHEET_NAME);
  if (!sh) {
    sh = ss.insertSheet(SHEET_NAME);
    sh.appendRow(['ID', '작성일시', '닉네임', '한줄평', '개통기종', '상태', '비고']);
  }
  if (sh.getLastRow() === 0) {
    sh.appendRow(['ID', '작성일시', '닉네임', '한줄평', '개통기종', '상태', '비고']);
  }
  return sh;
}

function nowText_() {
  return Utilities.formatDate(new Date(), 'Asia/Seoul', 'yyyy-MM-dd HH:mm');
}

function clean_(v, max) {
  // 한 줄 후기라 줄바꿈·연속 공백은 한 칸으로 눌러 준다 (HTML 태그 제거 포함)
  var s = String(v == null ? '' : v).replace(/<[^>]*>/g, ' ');
  s = s.replace(/[\u0000-\u001f\u007f]/g, ' ').replace(/\s+/g, ' ').trim();
  return s.slice(0, max);
}

function shortDate_(text) {
  var m = String(text || '').match(/^\d{4}-(\d{2})-(\d{2})/);
  if (!m) return String(text || '');
  return Number(m[1]) + '.' + Number(m[2]);
}

// 작성일시는 시트가 날짜 값(Date)으로 바꿔 저장한 경우가 있다(예: '2026-12-19 10:41' → 자동 변환).
// 그때는 시트 시간대 기준으로 'yyyy-MM-dd HH:mm' 문자열로 되살린다 (Date.toString() 금지).
function dateText_(v, tz) {
  if (v instanceof Date) return Utilities.formatDate(v, tz || 'Asia/Seoul', 'yyyy-MM-dd HH:mm');
  return String(v == null ? '' : v).trim();
}

function rows_() {
  var sh = sheet_();
  var tz = '';
  try { tz = sh.getParent().getSpreadsheetTimeZone(); } catch (err) { tz = ''; }
  var last = sh.getLastRow();
  if (last < 2) return [];
  var values = sh.getRange(2, 1, last - 1, 7).getValues();
  var out = [];
  for (var i = 0; i < values.length; i++) {
    var r = values[i];
    var id = String(r[0] || '').trim();
    if (!id) continue;
    out.push({
      row: i + 2,
      id: id,
      date: dateText_(r[1], tz),
      nick: String(r[2] || '').trim(),
      body: String(r[3] || '').trim(),
      model: String(r[4] || '').trim(),
      state: String(r[5] || '').trim() || '공개',
      memo: String(r[6] || '').trim()
    });
  }
  return out;
}

function publicList_() {
  var list = rows_().filter(function (r) { return r.state !== '숨김' && r.nick && r.body; });
  list.reverse();
  var items = list.map(function (r) {
    return { id: r.id, date: shortDate_(r.date), dateFull: r.date, nick: r.nick, body: r.body, model: r.model };
  });
  return { ok: true, version: CODE_VERSION, count: items.length, reviews: items };
}

function adminList_() {
  var list = rows_();
  list.reverse();
  return {
    ok: true,
    version: CODE_VERSION,
    count: list.length,
    reviews: list.map(function (r) {
      return { id: r.id, date: r.date, nick: r.nick, body: r.body, model: r.model, state: r.state, memo: r.memo };
    })
  };
}

function addReview_(body) {
  var nick = clean_(body.nick, MAX_NICK);
  var text = clean_(body.body, MAX_BODY);
  var model = clean_(body.model, MAX_MODEL);
  if (!nick) return { ok: false, error: 'nick_required', message: '닉네임을 입력해 주세요.' };
  if (!text) return { ok: false, error: 'body_required', message: '한줄평을 입력해 주세요.' };
  var links = (text.match(/https?:\/\//gi) || []).length;
  if (links > 1) return { ok: false, error: 'spam', message: '링크가 많은 글은 등록할 수 없습니다.' };

  var lock = LockService.getScriptLock();
  lock.waitLock(15000);
  try {
    var list = rows_();
    var now = new Date().getTime();
    for (var i = list.length - 1; i >= 0 && i >= list.length - 30; i--) {
      var r = list[i];
      if (r.nick === nick && r.body === text) {
        var t = new Date(String(r.date).replace(' ', 'T') + ':00+09:00').getTime();
        if (now - t < DUP_WINDOW_MS) {
          return { ok: true, duplicate: true, id: r.id, date: r.date, message: '이미 등록된 후기입니다.' };
        }
      }
    }
    var id = 'R' + now.toString(36).toUpperCase() + Math.floor(Math.random() * 46656).toString(36).toUpperCase();
    var dateText = nowText_();
    var sh = sheet_();
    var newRow = sh.getLastRow() + 1;
    // 작성일시 칸을 '일반 텍스트'(@)로 먼저 바꿔야 시트가 날짜 값으로 자동 변환하지 않는다.
    sh.getRange(newRow, 2).setNumberFormat('@');
    sh.getRange(newRow, 1, 1, 7).setValues([[id, dateText, nick, text, model, '공개', '']]);
    return { ok: true, id: id, date: dateText, shortDate: shortDate_(dateText), nick: nick, body: text, model: model };
  } finally {
    lock.releaseLock();
  }
}

function setState_(body) {
  var id = String(body.id || '').trim();
  var state = String(body.state || '').trim() === '숨김' ? '숨김' : '공개';
  if (!id) return { ok: false, error: 'id_required' };
  var sh = sheet_();
  var list = rows_();
  for (var i = 0; i < list.length; i++) {
    if (list[i].id === id) {
      sh.getRange(list[i].row, 6).setValue(state);
      return { ok: true, id: id, state: state };
    }
  }
  return { ok: false, error: 'not_found' };
}

function remove_(body) {
  var id = String(body.id || '').trim();
  if (!id) return { ok: false, error: 'id_required' };
  var sh = sheet_();
  var list = rows_();
  for (var i = 0; i < list.length; i++) {
    if (list[i].id === id) {
      sh.deleteRow(list[i].row);
      return { ok: true, id: id, deleted: true };
    }
  }
  return { ok: false, error: 'not_found' };
}
