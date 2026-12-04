const { chromium } = require("./.qa/node_modules/playwright");
const fs = require("fs"),
  path = require("path"),
  assert = require("assert");
(async () => {
  const browser = await chromium.launch({
    executablePath:
      "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
    headless: true,
    args: ["--disable-gpu"],
    downloadsPath: path.join(__dirname, "fixtures", "downloads"),
  });
  const context = await browser.newContext({
    viewport: { width: 1360, height: 1000 },
    acceptDownloads: true,
  });
  const page = await context.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  try {
    await page.goto("http://127.0.0.1:18767");
    await page.locator("#unit").fill("marker-step");
    await page.locator("#compare").click();
    await page.waitForFunction(() =>
      document.querySelector("#status").textContent.includes("reference"),
    );
    for (const [key, offset, scale] of [
      ["reference", 0, 10],
      ["build", 2, 12],
    ]) {
      const section = page.locator(".track." + key);
      await section
        .locator(".file")
        .setInputFiles(path.join(__dirname, "fixtures", key + ".mkv"));
      await page.waitForFunction(() =>
        document.querySelector("#status").textContent.startsWith("Clip ready"),
      );
      async function frame(n) {
        await section.locator(".frame").fill(String(n));
        await section.locator(".frame").press("Tab");
        await page.waitForFunction(
          ({ key, n }) =>
            states[key].img &&
            states[key].img.src.endsWith("/" + n) &&
            states[key].frame === n,
          { key, n },
        );
      }
      async function point(x, y) {
        const r = await section.locator("canvas").boundingBox();
        await section
          .locator("canvas")
          .click({
            position: { x: (x * r.width) / 240, y: (y * r.height) / 120 },
          });
      }
      await frame(offset);
      await section.locator(".calibrate").click();
      await point(20, 100);
      await point(20 + scale, 100);
      assert(
        Math.abs(+(await section.locator(".scale").inputValue()) - scale) < 0.3,
      );
      await section.locator(".scale").fill(String(scale));
      await section.locator(".scale").press("Tab");
      for (const n of [offset, offset + 1, offset + 9]) {
        await frame(n);
        await point(20 + scale * (n - offset), 60);
        if (n === offset + 1) await section.locator(".event").click();
      }
    }
    await page.locator("#compare").click();
    await page.waitForTimeout(200);
    await page.waitForFunction(
      () =>
        document
          .querySelector("#status")
          .textContent.startsWith("Comparison ready"),
      null,
      { timeout: 3000 },
    );
    const r = await page.evaluate(() => report);
    assert(
      Math.abs(
        r.differences_build_minus_reference.event_video_offset_seconds - 0.2,
      ) < 1e-9,
    );
    assert(
      Math.abs(r.differences_build_minus_reference.sampled_path_units) < 0.1,
    );
    await page.locator("#forward").click();
    assert(
      (await page.locator("#alignedTime").textContent()).includes(
        "reference: frame",
      ),
    );
    await page.locator("#speed").selectOption("0.25");
    await page.locator("#play").click();
    await page.waitForTimeout(450);
    await page.locator("#play").click();
    await page.locator("#save").click();
    await page.waitForFunction(() =>
      document.querySelector("#status").textContent.startsWith("Saved to"),
    );
    await page.reload();
    await page.locator("#restore").click();
    await page.waitForFunction(() =>
      document
        .querySelector("#status")
        .textContent.startsWith("Saved work restored"),
    );
    await page.locator("#compare").click();
    await page.waitForTimeout(200);
    await page.waitForFunction(
      () =>
        document
          .querySelector("#status")
          .textContent.startsWith("Comparison ready"),
      null,
      { timeout: 3000 },
    );
    const downloadPromise = page.waitForEvent("download");
    await page.locator("#export").click();
    const download = await downloadPromise;
    const target = path.join(__dirname, "fixtures", "browser-export.json");
    await download.saveAs(target);
    const exported = JSON.parse(fs.readFileSync(target));
    assert.equal(exported.schema, "feelprint-report-v1");
    await page.screenshot({
      path: path.join(__dirname, "fixtures", "desktop-check.png"),
      fullPage: true,
    });
    await page.setViewportSize({ width: 780, height: 1000 });
    assert(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= window.innerWidth,
      ),
    );
    await page.screenshot({
      path: path.join(__dirname, "fixtures", "compact-check.png"),
      fullPage: true,
    });
    const blocked = await context.request.post(
      "http://127.0.0.1:18767/api/save",
      { data: { hello: "world" } },
    );
    assert.equal(blocked.status(), 403);
    await page.locator("#demo").click();
    await page.waitForFunction(() =>
      document
        .querySelector("#status")
        .textContent.startsWith("Controlled synthetic demo"),
    );
    assert.deepEqual(errors, []);
    console.log(
      JSON.stringify(
        {
          ok: true,
          checks: [
            "upload both generated clips",
            "manual landmark clicks",
            "independent two-click scales",
            "independent event alignment",
            "known .2s offset and zero normalized travel difference",
            "aligned frame scrub",
            "quarter-speed playback",
            "save and restore",
            "JSON download",
            "desktop and compact layout",
            "session token required",
            "no JavaScript errors",
          ],
          export: target,
        },
        null,
        2,
      ),
    );
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
