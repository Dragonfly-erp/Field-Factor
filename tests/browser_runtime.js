'use strict';
const fs = require('fs');
function chromiumPath(playwright) {
  const exists = p => { try { return !!p && fs.statSync(p).isFile(); } catch { return false; } };
  if (process.env.FF_CHROME) {
    if (!exists(process.env.FF_CHROME)) throw new Error('FF_CHROME does not identify a browser executable');
    return process.env.FF_CHROME;
  }
  return [playwright && playwright.chromium.executablePath(),
    'C:/Program Files/Google/Chrome/Application/chrome.exe',
    'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
    '/opt/pw-browsers/chromium-1194/chrome-linux/chrome',
    '/opt/pw-browsers/chromium/chrome-linux/chrome'].find(exists);
}
module.exports = {chromiumPath};
