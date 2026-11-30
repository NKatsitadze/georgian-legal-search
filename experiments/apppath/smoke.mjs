// Browser smoke test of the site (default http://localhost:8765; pass a URL as the second argument): real Chrome, real model download, one search,
// one article. Screenshots go to the folder given as the first argument.
import puppeteer from "puppeteer-core";
// Protected Vercel previews: with VERCEL_BYPASS set, the first visit sets Vercel's bypass cookie.
const bypass = async (page, url) => { if (process.env.VERCEL_BYPASS) await page.goto(`${url}?x-vercel-protection-bypass=${process.env.VERCEL_BYPASS}&x-vercel-set-bypass-cookie=true`); };
const out = process.argv[2];
const SITE = process.argv[3] || "http://localhost:8765/";
const browser = await puppeteer.launch({ executablePath: "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", headless: true });
const errors = [];
for (const [name, vp] of [["desktop", { width: 1280, height: 900 }], ["phone", { width: 390, height: 844, isMobile: true, deviceScaleFactor: 2 }]]) {
  const page = await browser.newPage();
  page.on("pageerror", (e) => errors.push(`${name}: ${e.message}`));
  page.on("console", (m) => m.type() === "error" && errors.push(`${name} console: ${m.text()}`));
  await page.setViewport(vp);
  await bypass(page, SITE);
  await page.goto(SITE, { waitUntil: "networkidle0" });
  await page.screenshot({ path: `${out}/${name}-start.png` });
  const t0 = Date.now();
  await page.click(".examples button");
  await page.waitForSelector(".hit", { timeout: 180000 });
  console.log(`${name}: first results (incl. model) ${((Date.now() - t0) / 1000).toFixed(1)} s`);
  // the search is finished when the button is enabled again (after Claude's reordering)
  await page.waitForFunction(() => !document.querySelector("#go").disabled, { timeout: 60000 });
  console.log(`${name}: first search done (incl. reordering) ${((Date.now() - t0) / 1000).toFixed(1)} s`);
  const titles = await page.$$eval(".hit h3", (xs) => xs.slice(0, 5).map((x) => x.textContent));
  console.log(titles.join("\n"));
  await page.screenshot({ path: `${out}/${name}-results.png`, fullPage: false });
  await page.type("#q", ""); await page.$eval("#q", (e) => { e.value = "რა ვადაში უნდა დამიბრუნოს მაღაზიამ ფული?"; });
  const t1 = Date.now();
  await page.click("#go");
  await page.waitForFunction(() => document.querySelector("#go").disabled || document.querySelector("#status").textContent);
  await page.waitForFunction(() => !document.querySelector("#go").disabled && document.querySelectorAll(".hit").length, { timeout: 60000 });
  console.log(`${name}: second search ${(Date.now() - t1)} ms`);
  await page.click(".hit .actions button");
  await page.waitForSelector("#sheet:not([hidden]) #article h2");
  console.log(`${name}: article opened: ${await page.$eval("#article h2", (e) => e.textContent)}`);
  await page.screenshot({ path: `${out}/${name}-article.png` });
  await page.close();
}
await browser.close();
console.log(errors.length ? "ERRORS:\n" + errors.join("\n") : "no page errors");
