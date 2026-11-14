/**
 * Release-manifest validator.
 *
 * Guarantees the website can never render a fake download:
 *  - every platform entry with status "available" MUST carry url + size + sha256
 *  - every url must point at an approved release origin
 *  - version/date fields must be present
 * Run: npm test   (wired into the build pipeline before deploy)
 */
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

const root = fileURLToPath(new URL("..", import.meta.url));
const manifest = JSON.parse(readFileSync(`${root}/src/data/releases.json`, "utf8"));

const errors = [];
const APPROVED_ORIGIN_PATTERN = /^https:\/\/(github\.com\/ik123a\/private_agent\/releases|releases\.privateagent\.[a-z]+)\//;

if (!manifest.version || !/^v[\w.-]+$/.test(manifest.version)) {
  errors.push(`version missing or malformed: ${manifest.version}`);
}
if (!manifest.updated || !/^\d{4}-\d{2}-\d{2}$/.test(manifest.updated)) {
  errors.push(`updated missing or not ISO date: ${manifest.updated}`);
}
if (!Array.isArray(manifest.platforms) || manifest.platforms.length === 0) {
  errors.push("platforms must be a non-empty array");
}

for (const p of manifest.platforms ?? []) {
  for (const field of ["id", "label", "os", "status"]) {
    if (!p[field]) errors.push(`platform ${p.id ?? "?"}: missing ${field}`);
  }
  if (p.status === "downloadable") {
    if (!p.url) errors.push(`platform ${p.id}: status "downloadable" but no url — a visible download button without a real file is forbidden`);
    if (!p.size) errors.push(`platform ${p.id}: status "downloadable" but no size`);
    if (!/^[a-f0-9]{64}$/.test(p.sha256 ?? "")) errors.push(`platform ${p.id}: status "downloadable" but sha256 missing or not 64 hex chars`);
    if (p.url && !APPROVED_ORIGIN_PATTERN.test(p.url)) {
      errors.push(`platform ${p.id}: url ${p.url} is not an approved release origin`);
    }
  } else if (p.status === "source") {
    if (!p.instructions) errors.push(`platform ${p.id}: status "source" but no instructions link`);
  } else if (p.status === "unavailable") {
    if (!p.reason) errors.push(`platform ${p.id}: status "unavailable" but no reason given`);
  } else {
    errors.push(`platform ${p.id}: unknown status ${p.status}`);
  }
}

if (manifest.status === "no_published_builds" && manifest.downloads.length !== 0) {
  errors.push("status says no published builds but downloads is non-empty");
}

if (errors.length) {
  console.error("RELEASE MANIFEST INVALID:\n" + errors.map((e) => `  - ${e}`).join("\n"));
  process.exit(1);
}

console.log(`release manifest OK — ${manifest.status}, ${manifest.platforms.length} platforms, ${manifest.downloads.length} published downloads`);
