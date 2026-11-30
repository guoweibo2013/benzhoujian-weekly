import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { chromium } from "playwright";

const baseDir = path.dirname(new URL(import.meta.url).pathname);
const archivePath = path.join(baseDir, "issues", "index.json");
const archive = JSON.parse(fs.readFileSync(archivePath, "utf8"));
const latest = archive[0];

if (!latest) {
  throw new Error("No issue is available for PDF rendering.");
}

const issueDir = path.join(baseDir, "issues", latest.id);
const htmlPath = path.join(issueDir, "print.html");
const pdfPath = path.join(issueDir, "benzhoujian.pdf");
const latestPath = path.join(baseDir, "downloads", "latest.pdf");

fs.mkdirSync(path.dirname(latestPath), { recursive: true });

const launchOptions = { headless: true };
if (process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH) {
  launchOptions.executablePath = process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH;
}
const browser = await chromium.launch(launchOptions);
try {
  const page = await browser.newPage({ viewport: { width: 1200, height: 1000 } });
  await page.goto(pathToFileURL(htmlPath).href, { waitUntil: "networkidle" });
  await page.waitForSelector(".brief-card");
  await page.emulateMedia({ media: "print" });
  await page.pdf({
    path: pdfPath,
    format: "A4",
    printBackground: true,
    preferCSSPageSize: true
  });
  fs.copyFileSync(pdfPath, latestPath);
  console.log(`Rendered ${latest.id} to ${pdfPath}`);
} finally {
  await browser.close();
}
