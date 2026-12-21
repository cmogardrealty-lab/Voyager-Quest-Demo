/* Pirate Dice Run Logs: Google Apps Script web app that receives runs posted by index.html.
   Setup: open the "Pirate Dice Run Logs" sheet, Extensions > Apps Script, paste this file, then
   Deploy > New deployment > Web app, Execute as: Me, Who has access: Anyone. Copy the /exec URL into
   TELEMETRY_WEBHOOK_URL in index.html. After editing this script, deploy a new version of the same deployment.

   Payload (JSON sent as text/plain): {v, runId, tag, runHeaders, run, turnHeaders, turns}
   The Runs tab gets one row per run and the Turns tab one row per roll. Both start with Received At and Tester Tag,
   then the game's own columns (the same ones as the CSV export). Columns are matched by header name, so new game
   columns are appended to the right automatically. A run ID seen again replaces its earlier rows, so an ABANDONED
   run that is later finished is not counted twice. An ABANDONED copy that arrives after its run's WIN or LOSS
   (out of order) is ignored, so a finished run is never overwritten. */

const LEAD = ['Received At', 'Tester Tag'];

function doPost(e) {
  const lock = LockService.getScriptLock();
  lock.waitLock(20000);
  try {
    const p = JSON.parse(e.postData.contents);
    if (!p || !p.runId || !Array.isArray(p.run)) return out_('bad payload');
    const ss = SpreadsheetApp.getActiveSpreadsheet();
    const now = new Date(), tag = String(p.tag || 'anonymous').slice(0, 24);
    const runs = sheet_(ss, 'Runs', p.runHeaders || []);
    const turns = sheet_(ss, 'Turns', p.turnHeaders || []);
    if (resultOf_(p.runHeaders, p.run) === 'ABANDONED' && /^(WIN|LOSS)$/.test(storedResult_(runs, p.runId))) return out_('ok');
    dropRun_(runs, p.runId);
    dropRun_(turns, p.runId);
    append_(runs, p.runHeaders, [p.run], now, tag);
    if (Array.isArray(p.turns) && p.turns.length) append_(turns, p.turnHeaders, p.turns, now, tag);
    return out_('ok');
  } catch (err) {
    return out_('error: ' + err);
  } finally {
    lock.releaseLock();
  }
}

function sheet_(ss, name, headers) {
  const sh = ss.getSheetByName(name) || ss.insertSheet(name);
  const have = sh.getLastColumn() ? sh.getRange(1, 1, 1, sh.getLastColumn()).getValues()[0] : [];
  const want = LEAD.concat(headers).filter(h => have.indexOf(h) < 0);
  if (want.length) {
    sh.getRange(1, have.length + 1, 1, want.length).setValues([want]).setFontWeight('bold');
    sh.setFrozenRows(1);
  }
  return sh;
}

function append_(sh, headers, rows, now, tag) {
  const head = sh.getRange(1, 1, 1, sh.getLastColumn()).getValues()[0];
  const data = rows.map(r => head.map(h => {
    if (h === 'Received At') return now;
    if (h === 'Tester Tag') return tag;
    const i = headers.indexOf(h);
    return i < 0 ? '' : r[i];
  }));
  sh.getRange(sh.getLastRow() + 1, 1, data.length, head.length).setValues(data);
}

function dropRun_(sh, runId) {
  const last = sh.getLastRow();
  if (last < 2) return;
  const head = sh.getRange(1, 1, 1, sh.getLastColumn()).getValues()[0];
  const col = head.indexOf('Run ID') + 1;
  if (!col) return;
  const ids = sh.getRange(2, col, last - 1, 1).getValues();
  for (let i = ids.length - 1; i >= 0; i--) if (String(ids[i][0]) === String(runId)) sh.deleteRow(i + 2);
}

function resultOf_(headers, row) {
  const i = (headers || []).indexOf('Result');
  return i < 0 ? '' : String(row[i] || '');
}

function storedResult_(sh, runId) {
  const last = sh.getLastRow();
  if (last < 2) return '';
  const head = sh.getRange(1, 1, 1, sh.getLastColumn()).getValues()[0];
  const id = head.indexOf('Run ID'), res = head.indexOf('Result');
  if (id < 0 || res < 0) return '';
  const rows = sh.getRange(2, 1, last - 1, head.length).getValues();
  for (const r of rows) if (String(r[id]) === String(runId)) return String(r[res] || '');
  return '';
}

function out_(msg) {
  return ContentService.createTextOutput(msg).setMimeType(ContentService.MimeType.TEXT);
}
