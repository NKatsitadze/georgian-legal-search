import puppeteer from "puppeteer-core";
// Protected Vercel previews: with VERCEL_BYPASS set, the first visit sets Vercel's bypass cookie.
const bypass = async (page, url) => { if (process.env.VERCEL_BYPASS) await page.goto(`${url}?x-vercel-protection-bypass=${process.env.VERCEL_BYPASS}&x-vercel-set-bypass-cookie=true`); };
const browser = await puppeteer.launch({ executablePath: "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", headless: true });
const page = await browser.newPage();
const errors = []; page.on("pageerror", (e) => errors.push(e.message)); page.on("console", (m) => m.type() === "error" && errors.push(m.text()));
await bypass(page, process.argv[3] || "https://georgian-legal-search-web.vercel.app/");
await page.goto(process.argv[3] || "https://georgian-legal-search-web.vercel.app/", { waitUntil: "networkidle0" }); // optional URL argument
await page.$eval("#q", (e) => { e.value = "მანქანამ დამარტყა, მისი ბრალი იყო, ადგილზე შევთანხმდით რომ ამინაზღაურებდა და წავედით, მას შემდეგ 1 კვირა გავიდა ვურეკავ ტელეფონზე და არ იღებს."; });
const t0 = Date.now();
await page.click("#go");
await page.waitForFunction(() => !document.querySelector("#go").disabled && document.querySelectorAll(".hit").length, { timeout: 60000 });
console.log(`search took ${Date.now() - t0} ms`);
console.log("rewrite line:", await page.$eval(".rw", (e) => e.textContent).catch(() => "NONE (fell back to free search)"));
const hits = await page.$$eval(".hit", (xs) => xs.map((x) => x.querySelector(".law").textContent + " · " + x.querySelector("h3").textContent));
hits.forEach((h, i) => console.log(`${i + 1}. ${h}`));
await page.screenshot({ path: process.argv[2] });
console.log(errors.length ? "ERRORS: " + errors.join("; ") : "no page errors");
await browser.close();
