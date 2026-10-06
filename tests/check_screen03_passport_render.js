"use strict";

// Contract guard for the real Report shell seam.  The interactive localhost
// acceptance separately verifies the resulting DOM with current farm data.
const assert = require("assert");
const fs = require("fs");
const path = require("path");

const root = path.resolve(__dirname, "..");
const decodeCp866 = (file) => new TextDecoder("ibm866").decode(fs.readFileSync(file));
const screen03 = decodeCp866(path.join(root, "app", "web", "звіт-03.js"));

assert.ok(
  screen03.includes('data-screen03-passport="1"'),
  "Screen 03 must emit a stable passport DOM marker"
);
assert.ok(
  screen03.includes("function passportMarkup(passport)"),
  "Screen 03 must render the existing паспорт_даних contract"
);
assert.ok(
  screen03.includes("passportMarkup(screen[\"\\u043f\\u0430\\u0441\\u043f\\u043e\\u0440\\u0442_\\u0434\\u0430\\u043d\\u0438\\u0445\"])"),
  "A constructed passport must be inserted into the returned Screen 03 report payload"
);
assert.ok(screen03.includes("return screen;"), "Screen 03 must return the payload containing passport markup");

console.log("PASS: Screen 03 data passport is wired into its returned report-shell payload");
