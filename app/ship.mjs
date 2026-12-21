// npm run ship: signs our code and hands it to the server, which tells every open app.
// Bump "version" first. No installer, no GitHub release: that is `npm run release`,
// only for a new Electron or a change in boot.ts (then raise "shell" to that version).
import crypto from 'node:crypto';
import fs from 'node:fs';
import zlib from 'node:zlib';

process.chdir(import.meta.dirname);
const { version, shell } = JSON.parse(fs.readFileSync('package.json', 'utf8'));
const names = [
  ...fs.readdirSync('.').filter((f) => /\.(html|png|webp)$/.test(f)),
  ...fs.readdirSync('out').filter((f) => f.endsWith('.js')).map((f) => `out/${f}`),
  'config.json',
  'package.json',
];
const files = Object.fromEntries(names.map((f) => [f, fs.readFileSync(f, 'base64')]));
const data = zlib.gzipSync(JSON.stringify({ version, shell, files }), { level: 9 });
const sig = crypto.sign(null, data, fs.readFileSync('../.release-key.pem'));
const body = JSON.stringify({ version, data: data.toString('base64'), sig: sig.toString('base64') });

const env = (name, file) => process.env[name] ?? fs.readFileSync(file, 'utf8').match(new RegExp(`^${name}=(.*)$`, 'm'))?.[1];
const url = process.env.SHIP_URL ?? JSON.parse(files['config.json'] && fs.readFileSync('config.json', 'utf8')).server.replace(/^ws/, 'http');
const res = await fetch(`${url}/bundle`, { method: 'POST', headers: { authorization: env('PROD_SEND_KEY', '../.env') }, body });
console.log(`${version}, ${(body.length / 1024).toFixed(0)} KB -> ${res.status} ${(await res.text()).trim()}`);
process.exit(res.ok ? 0 : 1);
