const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

const script = fs.readFileSync(path.join(__dirname, "../site.js"), "utf8");

function openPage(pathname, search = "") {
  const calls = [];
  const window = {
    location: { pathname, search, replace: (target) => calls.push(target) },
    addEventListener() {},
  };
  const document = {
    querySelectorAll: () => [],
    querySelector: () => null,
    getElementById: () => null,
    addEventListener() {},
  };
  vm.runInNewContext(script, { window, document, URLSearchParams, HTMLElement: class {} });
  return calls;
}

test("legacy App Store links dispatch to the requested first-party platform route", () => {
  assert.deepEqual(openPage("/r/app-store/", "?platform=ios"), ["/r/app-store/ios/"]);
  assert.deepEqual(openPage("/r/app-store/", "?platform=mac"), ["/r/app-store/mac/"]);
});

test("store picker prompts for a platform and platform pages stay in place before launch", () => {
  assert.deepEqual(openPage("/r/app-store/"), []);
  assert.deepEqual(openPage("/r/app-store/", "?platform=unknown"), []);
  assert.deepEqual(openPage("/r/app-store/ios/"), []);
  assert.deepEqual(openPage("/r/app-store/mac/"), []);
});
