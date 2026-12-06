/**
 * K-BUSINESS DAY 2026 — 카탈로그 큰 원본 사진 조각내기 (함수: splitBig)
 *
 * 구글이 축소본을 만들지 못한 초대형 PNG 7장을 8MB 조각으로 나눠
 * 「카탈로그 웹이미지_1206_1622」 폴더 안 「큰 원본 조각」 폴더에 저장한다.
 * 원본 파일은 읽기만 하고 바꾸지 않는다. 다시 실행하면 이미 만든 조각은 건너뛴다.
 */
var BIG_OUT_PARENT = '1H2cYELSB3zzddP3PTNxB4vMdmEfJRhE4'; // 카탈로그 웹이미지_1206_1622
var BIG_CHUNK = 8 * 1024 * 1024;
var BIG_FILES = [
  ['BEA-K-048_P1', '1FbI0lZ7u1jX15TY23px6Ch34_54jw6nN'],
  ['BEA-K-164_P1', '1RvVNEGlugvvXrM5zdbdgc4cbvgejrn1Z'],
  ['BEA-K-164_P2', '1yH5_zOBTOmC_rsdAg5u6qQoVg99Owl7K'],
  ['BEA-K-184_P1', '1jjvz4biE_YMTNKgJGLGHLEm_CSA5xSXK'],
  ['BEA-K-184_P2', '1aFN73GAwWIfD4feiPhZSxxvMnuAfhzFQ'],
  ['FOD-K-050_P1', '1-jcwC2CgRMTkfiS-QE9hK66rbBJC8dS-'],
  ['MED-K-018_P1', '1u-3fCJJ2xX5LQO8brIHgx68JkwHdBJV5']
];

function splitBig() {
  var t0 = Date.now();
  var parent = DriveApp.getFolderById(BIG_OUT_PARENT);
  var it = parent.getFoldersByName('큰 원본 조각');
  var out = it.hasNext() ? it.next() : parent.createFolder('큰 원본 조각');
  var have = {};
  var fi = out.getFiles();
  while (fi.hasNext()) { var f = fi.next(); have[f.getName()] = f; }
  var token = ScriptApp.getOAuthToken();
  var made = 0, total = 0;

  for (var i = 0; i < BIG_FILES.length; i++) {
    var key = BIG_FILES[i][0], id = BIG_FILES[i][1];
    var size = Number(DriveApp.getFileById(id).getSize());
    var n = Math.ceil(size / BIG_CHUNK);
    total += n;
    for (var p = 0; p < n; p++) {
      var name = key + '.part' + ('0' + (p + 1)).slice(-2) + 'of' + ('0' + n).slice(-2);
      var from = p * BIG_CHUNK, to = Math.min(size, from + BIG_CHUNK) - 1;
      var want = to - from + 1;
      if (have[name]) {
        if (Number(have[name].getSize()) === want) continue;
        have[name].setTrashed(true); // 크기가 맞지 않는 조각(스크립트가 만든 것)은 버리고 다시 만듦
      }
      if (Date.now() - t0 > 4.5 * 60 * 1000) {
        Logger.log('시간이 다 되어 멈춤: 이번에 ' + made + '개. splitBig을 한 번 더 실행하세요.');
        return;
      }
      var ok = false;
      for (var tries = 0; tries < 3 && !ok; tries++) {
        var res = UrlFetchApp.fetch('https://www.googleapis.com/drive/v3/files/' + id + '?alt=media', {
          headers: { Authorization: 'Bearer ' + token, Range: 'bytes=' + from + '-' + to },
          muteHttpExceptions: true
        });
        var code = res.getResponseCode();
        var bytes = (code === 206 || code === 200) ? res.getContent() : null;
        if (bytes && bytes.length === want) {
          out.createFile(Utilities.newBlob(bytes, 'application/octet-stream', name));
          ok = true;
        } else {
          Logger.log('다시 시도 ' + (tries + 1) + ' (' + name + '): 응답 ' + code + ', 받은 크기 ' + (bytes ? bytes.length : 0));
          Utilities.sleep(2000);
        }
      }
      if (!ok) { Logger.log('실패: ' + name + ' — splitBig을 한 번 더 실행하세요.'); return; }
      made++;
    }
  }
  Logger.log('완료: 조각 ' + total + '개 중 이번에 ' + made + '개 만듦. 이제 Claude에게 "조각 끝났어"라고 알려 주세요.');
}
