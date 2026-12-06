/* The public runtime contains interface code. Catalogs remain at their original origins. */
import {createHash} from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import {fileURLToPath} from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const read = file => fs.readFileSync(path.join(root, file), "utf8").replace(/\r\n/g, "\n");
const [mode, directory] = process.argv.slice(2);
const output = directory ? path.resolve(directory) : path.join(root, "docs/reader-runtime");
const source = [
  '(() => { "use strict"; const module = {exports:{}};',
  read("docs/shared/reader-ui.js"),
  'globalThis.acceptLiteraryReader?.({contract:1,ui:module.exports,',
  `commonStyle:${JSON.stringify(read("shared/common.css"))},`,
  `editionStyle:${JSON.stringify(read("shared/reader-ui.css"))}});`,
  '})();\n'
].join("\n");
const asset = `reader-${createHash("sha256").update(source).digest("hex")}.js`;
const integrity = "sha384-" + createHash("sha384").update(source).digest("base64");
const current = JSON.stringify({contract:1,asset,integrity}, null, 2) + "\n";

if (mode === "--check") {
  for (const [file, contents] of [[asset, source], ["current.json", current]]) {
    const actual = fs.readFileSync(path.join(output, file), "utf8").replace(/\r\n/g, "\n");
    if (actual !== contents) throw new Error(`Regenerate the runtime: ${file}`);
  }
} else {
  fs.mkdirSync(output, {recursive:true});
  const target = path.join(output, asset);
  if (!fs.existsSync(target)) fs.writeFileSync(target, source, {flag:"wx"});
  fs.writeFileSync(path.join(output, "current.json"), current);
}
console.log(asset);
