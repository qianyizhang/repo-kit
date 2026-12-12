// Run from the repo root with a local Playwright installation, e.g.
// NODE_PATH=plugins/repo-workbench/node_modules node --test tests/ui-discussion-browser.cjs
const { test } = require("node:test");
const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const path = require("node:path");
const { chromium } = require("playwright");

function fixture() {
  const template = readFileSync(
    path.join(__dirname, "../skills/ui-discussion/assets/index.html"),
    "utf8",
  );
  const image =
    "data:image/svg+xml," +
    encodeURIComponent(
      '<svg xmlns="http://www.w3.org/2000/svg" width="640" height="480"/>',
    );
  const screens = ["original", "proposal", "alternate"].map((id, i) => ({
    id,
    name: id,
    kind: i ? "proposed" : "current",
    image,
    width: 640,
    height: 480,
    pixelRatio: 1,
    marks: [
      { element: "save", x: 10, y: 25, w: 10, h: 10 },
      { element: "cancel", x: 25, y: 25, w: 10, h: 10 },
    ],
  }));
  const step = {
    name: "Submit",
    screen: "original",
    elements: ["save"],
    action: "Save",
    after: "Saved",
  };
  const findings = ["Accepted", "First", "Second", "Third", "Fourth"].map(
    (title, i) => ({
      id: String(i),
      title,
      decision: i ? "open" : "accepted",
      elements: ["save"],
      screen: "original",
      journey: "draft",
      step: 0,
      evidence: "Save stays visible",
      effect: "The draft can be saved",
      proposal: "Keep Save",
    }),
  );
  Object.assign(findings[2], {
    proposedScreen: "proposal",
    alternatives: [
      {
        proposedScreen: "alternate",
        proposal: "Use alternate",
        tradeoff: "Less space",
      },
    ],
  });
  const model = {
    screens,
    findings,
    elements: [
      { id: "bar", name: "Bar" },
      { id: "save", name: "Save", parent: "bar" },
      { id: "cancel", name: "Cancel", parent: "bar" },
    ],
    journeys: [{ id: "draft", name: "Draft", steps: [step] }],
  };
  return template.replace(
    /(<script id="review-data" type="application\/json">)[\s\S]*?<\/script>/,
    (_, tag) => tag + JSON.stringify(model) + "</script>",
  );
}
test("review keeps one problem and its selected comparison through exploration", async (t) => {
  const browser = await chromium.launch({ channel: "chrome" });
  t.after(() => browser.close());
  const page = await browser.newPage({
    viewport: { width: 1200, height: 800 },
  });
  page.setDefaultTimeout(3000);
  const errors = [];
  page.on("pageerror", (error) => errors.push(error.message));
  const byName = (name) => page.getByRole("button", { name, exact: true });
  await page.setContent(fixture());
  await page.locator("#current-stage .roi").first().waitFor();
  assert.deepEqual(
    await page.locator("#review-list > button").allTextContents(),
    ["First", "Second", "Third"],
  );
  assert.equal(await page.locator("#current-stage .roi").count(), 1);
  assert.match(await page.locator("#case-details").innerText(), /Keep Save/);
  await byName("Second").press("Enter");
  await byName("Pair").click();
  await page.getByLabel("Alternative").selectOption("1");
  assert.match(
    await page.locator("#case-details").innerText(),
    /Use alternate/,
  );
  await byName("Journey →").click();
  assert.match(
    await page.locator(".journey-step[aria-pressed=true]").innerText(),
    /Submit/,
  );
  await byName("Review").click();
  assert.equal(await byName("Pair").getAttribute("aria-pressed"), "true");
  assert.equal(
    await page.locator("#proposed-stage").getAttribute("data-screen"),
    "alternate",
  );
  await byName("In context").click();
  assert.equal(
    await page
      .locator("#component-tree [aria-current]")
      .getAttribute("aria-label"),
    "Save",
  );
  await byName("Review").click();
  await page.setViewportSize({ width: 720, height: 720 });
  await page.getByText(/More findings/).click();
  await byName("Fourth").click();
  assert.equal(await page.locator("#selection-title").innerText(), "Fourth");
  assert.equal(await page.locator("#proposed-panel").isVisible(), false);
  await page.getByText(/Decisions ·/).click();
  await byName("Accepted").click();
  assert.match(await page.locator("#case-details").innerText(), /Accepted/);
  assert.deepEqual(errors, []);
});
