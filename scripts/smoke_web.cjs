// Run against the built examples/portable.py distribution.
const {chromium} = require("../build/web-tools/node_modules/playwright-core");
const http = require("node:http");
const fs = require("node:fs");
const path = require("node:path");
const assert = require("node:assert/strict");
const root = path.resolve(process.argv[2] || "build/yuktara/web");
const server = http.createServer((req,res) => {
  const name = decodeURIComponent(new URL(req.url,"http://localhost").pathname.slice(1)) || "index.html";
  const file = path.resolve(root,name);
  if (!file.startsWith(root + path.sep) || !fs.existsSync(file) ||
      !fs.statSync(file).isFile()) return res.writeHead(404).end();
  const types = {".wasm":"application/wasm",".js":"text/javascript",".html":"text/html",
    ".json":"application/json"};
  res.setHeader("Content-Type", types[path.extname(file)] ||
    (path.extname(file)===".mp3"?"audio/mpeg":path.extname(file)===".mp4"?"video/mp4":"application/octet-stream"));
  fs.createReadStream(file).pipe(res);
});

async function check() {
  const browser = await chromium.launch({channel:"chrome",headless:true});
  try {
    const errors = [];
    const gallery = process.argv.includes("--gallery");
    const context = await browser.newContext(gallery ? {viewport:{width:1320,height:850}} :
      {viewport:{width:390,height:720},hasTouch:true,deviceScaleFactor:2});
    const page = await context.newPage();
    page.on("pageerror",e => errors.push(String(e)));
    page.on("console", msg => {if (msg.type() === "error") console.error(msg.text())});
    await context.route("**/canvaskit.js", async route => {
      const source = fs.readFileSync(path.join(root, "canvaskit.js"), "utf8");
      await route.fulfill({contentType:"application/javascript", body:source + `
        window.labels = {};
        const init = CanvasKitInit;
        CanvasKitInit = async (...args) => {
          const kit = await init(...args);
          const original = kit.Canvas.prototype.drawText;
          kit.Canvas.prototype.drawText = function(text,x,y,...args) {
            window.labels[text] = [x,y-5];
            return original.call(this,text,x,y,...args);
          };
          return kit;
        };`});
    });
    await page.goto("http://127.0.0.1:" + server.address().port);
    await page.waitForFunction(() => document.querySelector("#status").hidden ||
      !document.querySelector("#status").textContent.startsWith("Loading"),null,{timeout:45000});
    const error = await page.locator("#status").evaluate(el => el.hidden ? "" : el.textContent);
    if (error) throw Error(error);
    await page.waitForFunction(() => Object.keys(window.labels).length > 0);
    const labels = await page.evaluate(() => window.labels);
    if (process.argv.includes("--counter")) {
      assert.equal(await page.evaluate(() => app.runtime.root.children.get(0).text), "Count: 0");
      assert.ok(labels["0"] && labels.Increment);
      await page.mouse.click(...labels.Increment);
      await page.waitForFunction(() => window.labels["1"] && app.runtime.root.children.get(0).text === "Count: 1", null, {timeout:5000});
      await page.mouse.move(360,680);
      await page.waitForTimeout(1000);
      const before = await page.evaluate(() => app.runtime.frame_count);
      await page.waitForTimeout(300);
      assert.equal(await page.evaluate(() => app.runtime.frame_count), before, "Idle counter repainted");
      const bounds = await page.evaluate(() => {
        const box = app.runtime.root.children.get(1).bounds;
        return [box.x,box.y,box.width,box.height];
      });
      assert.deepEqual(errors,[]);
      assert.deepEqual(bounds, [0,56,390,48]);
      console.log("Web counter, layout and idle frames passed", bounds);
      return;
    }
    if (process.argv.includes("--media")) {
      await page.waitForFunction(() => document.querySelector("audio")?.src.endsWith("/media/music.mp3")
        && document.querySelector("video")?.src.endsWith("/media/music-video.mp4"), null,
        {timeout:10000});
      assert.equal(await page.locator("audio").evaluate(el => el.controls), true);
      assert.equal(await page.locator("video").evaluate(el => el.controls), true);
      assert.ok(await page.evaluate(() => app.runtime.root));
      assert.deepEqual(errors,[]);
      console.log("Bundled MP3 and MP4 player elements passed");
      return;
    }
    if (gallery) {
      await page.waitForTimeout(500);
      await page.screenshot({path:"build/gallery-overview.png"});
      for (let i = 1; i < 8; ++i) {
        await page.mouse.click(102,191 + 42*i);
        await page.waitForTimeout(350);
        await page.screenshot({path:"build/gallery-" + i + ".png"});
        assert.deepEqual(errors,[]);
        const current = await page.evaluate(() => app.runtime.root.children.get(2).children.get(0).text);
        assert.equal(current, "Viewing " + ["Overview", "Buttons & Actions", "Selection & Sliders",
          "Inputs & Forms", "Navigation & Cards", "Data, Charts & Media", "Overlays & Dialogs",
          "All Components"][i]);
        if (i === 3) {
          await page.mouse.click(347,185);
          await page.keyboard.type("Ada");
          assert.deepEqual(errors,[]);
          await page.waitForFunction(() => "Ada" in window.labels, null, {timeout:5000});
          await page.mouse.click(...await page.evaluate(() => window.labels["Save review"]));
          await page.waitForFunction(() =>
            JSON.parse(localStorage.getItem("yuktara.component-reviews.v1"))?.reviews.Button?.reviewer === "Ada",
            null, {timeout:5000});
        }
      }
      await page.mouse.click(1185,43);
      await page.waitForTimeout(300);
      assert.deepEqual(errors,[]);
      assert.match(await page.evaluate(() => app.runtime.root.children.get(2).children.get(2).text), /^Dark/);
      await page.reload();
      await page.waitForFunction(() => document.querySelector("#status").hidden ||
        !document.querySelector("#status").textContent.startsWith("Loading"), null, {timeout:45000});
      await page.waitForFunction(() => Object.keys(window.labels).length > 0);
      await page.screenshot({path:"build/gallery-reopened.png"});
      assert.equal(await page.locator("#status").evaluate(el => el.hidden ? "" : el.textContent), "");
      assert.ok(await page.evaluate(() => Object.keys(window.labels).join(" ").includes("Edit review")),
        "Saved review missing from dashboard");
      await page.mouse.click(102,317);
      await page.waitForFunction(() => window.labels.Ada);
      await page.mouse.click(102,233);
      const clickLabel = async (label, tab=page) => {
        await tab.waitForFunction(key => window.labels[key], label, {timeout:5000});
        const bounds = await tab.locator("#surface").boundingBox();
        const [x,y] = await tab.evaluate(key => window.labels[key], label);
        await tab.mouse.click(bounds.x+x, bounds.y+y);
      };
      await page.context().grantPermissions(["clipboard-read", "clipboard-write"]);
      await clickLabel("Copy import");
      await page.waitForFunction(async () =>
        await navigator.clipboard.readText() === "from component import Button", null, {timeout:5000});
      const download = page.waitForEvent("download", {timeout:5000});
      await clickLabel("Export JSON");
      const exported = JSON.parse(fs.readFileSync(await (await download).path(), "utf8"));
      assert.equal(exported.reviews.Button.reviewer, "Ada");
      await clickLabel("Toggle fullscreen");
      await page.waitForFunction(() => !!document.fullscreenElement, null, {timeout:5000});
      await page.evaluate(() => document.exitFullscreen());
      await page.emulateMedia({colorScheme:"dark"});
      await clickLabel("Use system theme");
      await page.waitForFunction(() =>
        app.runtime.root.children.get(2).children.get(2).text.startsWith("Dark"), null, {timeout:5000});
      await page.screenshot({path:"build/gallery-appearance.png"});
      await clickLabel("Mica Alt");
      await clickLabel("Vibrancy");
      await clickLabel("Glass");
      await page.waitForFunction(() => document.documentElement.dataset.frame === "glass" &&
        app.runtime.height === document.querySelector("#surface").clientHeight, null, {timeout:5000});
      assert.ok(await page.locator("#web-toolbar").isVisible());
      assert.match(await page.locator("#web-frame").evaluate(el => getComputedStyle(el).backdropFilter), /blur/);
      await page.screenshot({path:"build/gallery-glass.png"});
      await page.locator("#web-fullscreen").focus();
      await page.keyboard.press("Enter");
      await page.waitForFunction(() => !!document.fullscreenElement, null, {timeout:5000});
      await page.locator("#web-fullscreen").click();
      await page.waitForFunction(() => !document.fullscreenElement, null, {timeout:5000});
      await clickLabel("Save appearance");
      await page.waitForFunction(() =>
        JSON.parse(localStorage.getItem("yuktara.component-reviews.v1")).appearance?.dark,
        null, {timeout:5000});
      assert.deepEqual(await page.evaluate(() =>
        JSON.parse(localStorage.getItem("yuktara.component-reviews.v1")).appearance),
        {windows:"mica_alt", macos:"vibrancy", dark:true, web:"glass"});
      await page.reload();
      await page.waitForFunction(() => document.querySelector("#status").hidden, null, {timeout:45000});
      assert.equal(await page.locator("html").getAttribute("data-frame"), "glass");
      assert.match(await page.evaluate(() => app.runtime.root.children.get(2).children.get(2).text), /^Dark/);
      const other = await context.newPage();
      other.on("pageerror",e => errors.push(String(e)));
      await other.goto(page.url());
      await other.waitForFunction(() => document.querySelector("#status").hidden, null, {timeout:45000});
      for (const [tab, name] of [[page, "Lovelace"], [other, "Grace"]]) {
        await tab.bringToFront();
        await tab.locator("#surface").click({position:{x:102,y:317}});
        await clickLabel("Ada", tab);
        await tab.keyboard.press("Control+a");
        await tab.keyboard.insertText(name);
        await tab.waitForFunction(name => window.labels[name], name, {timeout:5000});
      }
      await Promise.all([clickLabel("Save review"), clickLabel("Pin", other)]);
      await page.waitForFunction(() => {
        const state = JSON.parse(localStorage.getItem("yuktara.component-reviews.v1"));
        return state.pins.includes("Button") && state.reviews.Button.reviewer === "Lovelace";
      }, null, {timeout:5000});
      await other.waitForFunction(() => window.labels["Unpin"], null, {timeout:5000});
      await clickLabel("Save review", other);
      await other.waitForFunction(() => window.labels["Keep my draft"], null, {timeout:5000});
      assert.equal(await other.evaluate(() =>
        JSON.parse(localStorage.getItem("yuktara.component-reviews.v1")).reviews.Button.reviewer), "Lovelace");
      await clickLabel("Keep my draft", other);
      await clickLabel("Save review", other);
      await other.waitForFunction(() =>
        JSON.parse(localStorage.getItem("yuktara.component-reviews.v1")).reviews.Button.reviewer === "Grace",
        null, {timeout:5000});
      await other.evaluate(() => {
        Storage.prototype.setItem = () => {throw new DOMException("Storage full", "QuotaExceededError")};
      });
      await clickLabel("Unpin", other);
      await other.waitForFunction(() =>
        app.runtime.root.children.get(2).children.get(0).text.includes("Could not save changes"),
        null, {timeout:5000});
      assert.deepEqual(await other.evaluate(() =>
        JSON.parse(localStorage.getItem("yuktara.component-reviews.v1")).pins), ["Button"]);
      await other.close();
      assert.deepEqual(errors,[]);
      console.log("Gallery persistence, two-tab conflict handling, clipboard, download, fullscreen and theme passed");
      return;
    }
    assert.ok(labels["Add one"] && labels["Type here"]);
    await page.touchscreen.tap(...labels["Add one"]);
    await page.waitForFunction(() => labels["1"],null,{timeout:3000});
    await page.mouse.click(...labels["Type here"]);
    await page.keyboard.type("Ada");
    await page.waitForFunction(() => labels.Ada,null,{timeout:3000});
    await page.keyboard.press("Home");
    await page.keyboard.press("Shift+ArrowRight");
    await page.keyboard.press("Shift+ArrowRight");
    await page.keyboard.insertText("Z");
    await page.waitForFunction(() => labels.Za,null,{timeout:3000});
    await page.mouse.click(...labels["1.5"]);
    await page.keyboard.press("Control+a");
    await page.keyboard.insertText("2.75");
    await page.waitForFunction(() => labels["2.75"],null,{timeout:3000});
    await page.setViewportSize({width:780,height:480});
    await page.waitForFunction(() => document.querySelector("canvas").width === 1560);
    await page.screenshot({path:"build/browser-smoke.png"});
    assert.deepEqual(errors,[]);
    console.log("Browser input, touch, text and high-DPI resize passed");
  } finally {await browser.close();}
}
server.listen(0,"127.0.0.1",() => check().catch(e => {
  console.error(e); process.exitCode=1;
}).finally(() => server.close()));
