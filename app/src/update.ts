// Code updates: the server announces a version, we fetch that bundle (under 1 MB), check its
// signature, unpack it next to the others and restart into it when nothing is on screen.
import { app } from 'electron';
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';

// The private half lives only on the release machine (.release-key.pem): neither the server
// nor its send key can push code to people's computers.
const PUBLIC_KEY = 'MCowBQYDK2VwAyEAwKslEBNW1fMwgialSGPWxGDwqpiPLSxpiNZg/JmzFGQ=';

const dir = path.join(app.getPath('userData'), 'code');
const stateFile = path.join(dir, 'state.json');

export const newer = (a: string, b: string) => a.localeCompare(b, undefined, { numeric: true }) > 0;

interface Bundle {
  version: string;
  shell: string; // oldest installed app able to run it
  files: Record<string, string>; // path -> base64
}

function verify(raw: string): Bundle {
  const { data, sig } = JSON.parse(raw) as { data: string; sig: string };
  const key = crypto.createPublicKey({ key: Buffer.from(PUBLIC_KEY, 'base64'), format: 'der', type: 'spki' });
  const bytes = Buffer.from(data, 'base64');
  if (!crypto.verify(null, bytes, key, Buffer.from(sig, 'base64'))) throw new Error('bad signature');
  return JSON.parse(zlib.gunzipSync(bytes).toString()) as Bundle;
}

// Resolves to true once the version is ready to start.
export async function fetchBundle(base: string, version: string): Promise<boolean> {
  try {
    const last = JSON.parse(fs.readFileSync(stateFile, 'utf8')) as { version: string; tries: number };
    if (last.version === version && last.tries > 0) return false; // already failed to start here
  } catch {}
  const res = await fetch(`${base}/bundle/${version}`, { signal: AbortSignal.timeout(60_000) });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  const bundle = verify(await res.text());
  if (bundle.version !== version || !/^\d+\.\d+\.\d+$/.test(version)) throw new Error('version mismatch');
  if (newer(bundle.shell, app.getVersion())) return false; // needs the full installer first

  const target = path.join(dir, version);
  fs.rmSync(target, { recursive: true, force: true });
  for (const [name, content] of Object.entries(bundle.files)) {
    const file = path.join(target, name);
    if (!file.startsWith(target + path.sep)) throw new Error(`bad path ${name}`);
    fs.mkdirSync(path.dirname(file), { recursive: true });
    fs.writeFileSync(file, Buffer.from(content, 'base64'));
  }
  fs.writeFileSync(stateFile, JSON.stringify({ version, tries: 0 })); // last: a half-written bundle never starts
  return true;
}

// Older bundles are dead weight once this one runs.
export function cleanBundles(running: string) {
  try {
    for (const name of fs.readdirSync(dir)) {
      if (/^\d/.test(name) && newer(running, name)) fs.rmSync(path.join(dir, name), { recursive: true, force: true });
    }
  } catch {}
}
