/**
 * The per-chunk gzip budget (NFR13.6). A warning in the build output is not a gate;
 * this is. Run after `vite build`.
 */
import { createGzip } from 'node:zlib';
import { mkdtempSync, readFileSync, readdirSync, statSync, createWriteStream } from 'node:fs';
import { join, resolve } from 'node:path';
import { tmpdir } from 'node:os';
import { pipeline } from 'node:stream/promises';
import { Readable } from 'node:stream';

const DIST = resolve(process.cwd(), 'dist', 'assets');

//: The entry is the only chunk a signed-in person must download, so it is the only
//: one with a hard budget. Everything else is reported, and the 3D vendor chunk is
//: allowed to be large because only a visitor on `/` fetches it.
const BUDGETS = [
  { match: /^index-.*\.js$/, kib: 200, what: 'the entry chunk (shell, router, screens)' },
];

async function gzipSize(path) {
  const dir = mkdtempSync(join(tmpdir(), 'bundle-'));
  const target = join(dir, 'out.gz');
  await pipeline(Readable.from(readFileSync(path)), createGzip(), createWriteStream(target));
  return statSync(target).size;
}

async function main() {
  let failed = false;
  const files = readdirSync(DIST).filter((name) => name.endsWith('.js'));

  for (const file of files.sort()) {
    const kib = (await gzipSize(join(DIST, file))) / 1024;
    const budget = BUDGETS.find((entry) => entry.match.test(file));
    if (!budget) {
      console.log(`${file}: ${kib.toFixed(1)} KiB gzip (no budget)`);
      continue;
    }
    const verdict = kib <= budget.kib ? 'ok' : 'OVER';
    console.log(`${file}: ${kib.toFixed(1)} KiB gzip / ${budget.kib} KiB ${verdict} — ${budget.what}`);
    if (kib > budget.kib) failed = true;
  }

  if (failed) {
    console.error('Bundle budget exceeded. Move code to a lazy route rather than raising the budget.');
    process.exit(1);
  }
}

main().catch((error) => {
  console.error(`bundle check failed: ${error.message}`);
  process.exit(1);
});
