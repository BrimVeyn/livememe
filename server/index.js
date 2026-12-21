import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { execFile } from 'node:child_process';
import { promisify } from 'node:util';
import { WebSocketServer } from 'ws';
import { Client, Events, GatewayIntentBits, MessageFlags, SlashCommandBuilder } from 'discord.js';

const PORT = process.env.PORT || 3210;
const HOST = process.env.HOST; // 127.0.0.1 in production, behind the tunnel
const DATA_DIR = process.env.DATA_DIR || import.meta.dirname; // links.json + downloaded videos
const PUBLIC_URL = process.env.PUBLIC_URL || `http://localhost:${PORT}`; // how clients reach /media
const SEND_KEY = process.env.SEND_KEY; // protects POST /send (tests, future web UI)
const DELAY_MS = 2000; // every client preloads during this delay, then all play together
const MEDIA_DIR = path.join(DATA_DIR, 'media');
const run = promisify(execFile);

fs.rmSync(MEDIA_DIR, { recursive: true, force: true });
fs.mkdirSync(MEDIA_DIR);

const server = http.createServer((req, res) => {
  const { pathname } = new URL(req.url, 'http://x');
  if (req.method === 'GET' && pathname.startsWith('/media/')) return serveMedia(path.basename(pathname), req, res);
  if (req.method !== 'POST' || pathname !== '/send') return res.end('livememe\n');
  if (!SEND_KEY || req.headers.authorization !== SEND_KEY) return res.writeHead(401).end('unauthorized\n');
  let body = '';
  req.on('data', (c) => (body += c));
  req.on('end', async () => {
    try {
      const meme = JSON.parse(body);
      res.end(`sent to ${broadcast({ ...meme, ...(await resolveMedia(meme.url)) })}\n`);
    } catch (e) {
      res.writeHead(400).end(`${e.message}\n`);
    }
  });
});

// Direct image/video links go as-is. Anything else (TikTok, YouTube, X...) is
// downloaded by yt-dlp and served from here, so every client gets a plain mp4.
async function resolveMedia(url) {
  if (!/^https?:\/\//.test(url ?? '')) throw new Error('lien invalide');
  const head = await fetch(url, { method: 'HEAD', signal: AbortSignal.timeout(5000) }).catch(() => null);
  const type = head?.ok ? (head.headers.get('content-type') ?? '') : '';
  if (type.startsWith('image/')) return { url, kind: 'image' };
  if (type.startsWith('video/')) return { url, kind: 'video' };

  const id = crypto.randomUUID();
  try {
    await run('yt-dlp', [
      '--no-playlist', '--no-cache-dir', '--max-filesize', '80M', '--match-filter', 'duration <= 300',
      '-S', 'res:720,ext:mp4:m4a', '--merge-output-format', 'mp4',
      '-o', path.join(MEDIA_DIR, `${id}.%(ext)s`), url,
    ], { timeout: 90_000 });
  } catch (e) {
    console.error(`yt-dlp failed for ${url}:`, e.stderr?.trim().split('\n').at(-1) ?? e.message);
    throw new Error('impossible de récupérer cette vidéo');
  }
  const file = fs.readdirSync(MEDIA_DIR).find((f) => f.startsWith(id) && !f.endsWith('.part'));
  if (!file) throw new Error('vidéo trop longue (5 min max) ou trop lourde');
  setTimeout(() => fs.rmSync(path.join(MEDIA_DIR, file), { force: true }), 3600_000);
  return { url: `${PUBLIC_URL}/media/${file}`, kind: 'video' };
}

// Range support: Chromium needs it to start videos whose index sits at the end of the file.
function serveMedia(name, req, res) {
  const file = path.join(MEDIA_DIR, name);
  let size;
  try {
    size = fs.statSync(file).size;
  } catch {
    return res.writeHead(404).end();
  }
  const headers = { 'content-type': name.endsWith('.webm') ? 'video/webm' : 'video/mp4', 'accept-ranges': 'bytes' };
  const [, s, e] = /bytes=(\d+)-(\d*)/.exec(req.headers.range ?? '') ?? [];
  if (s === undefined) {
    res.writeHead(200, { ...headers, 'content-length': size });
    return fs.createReadStream(file).pipe(res);
  }
  const start = +s;
  const end = e ? Math.min(+e, size - 1) : size - 1;
  if (start >= size) return res.writeHead(416, { 'content-range': `bytes */${size}` }).end();
  res.writeHead(206, { ...headers, 'content-range': `bytes ${start}-${end}/${size}`, 'content-length': end - start + 1 });
  fs.createReadStream(file, { start, end }).pipe(res);
}

// Each app is linked once to a Discord account: it shows a code, the person
// types /lier <code>, the app gets a token it sends back on every connection.
const LINKS_FILE = path.join(DATA_DIR, 'links.json');
const links = (() => {
  try {
    return JSON.parse(fs.readFileSync(LINKS_FILE, 'utf8')); // token -> Discord user id
  } catch {
    return {};
  }
})();
const pending = new Map(); // code -> ws waiting for /lier
const send = (ws, msg) => ws.readyState === ws.OPEN && ws.send(JSON.stringify(msg));

const wss = new WebSocketServer({ server });
wss.on('connection', (ws) => {
  ws.on('message', (raw) => {
    let msg;
    try {
      msg = JSON.parse(raw);
    } catch {
      return;
    }
    if (msg.type !== 'hello') return;
    ws.userId = links[msg.token];
    console.log(`client connected (${ws.userId ? `user ${ws.userId}` : 'not linked'}, ${wss.clients.size} total)`);
    if (ws.userId) return send(ws, { type: 'linked' });
    do ws.code = String(crypto.randomInt(100000, 1000000));
    while (pending.has(ws.code));
    pending.set(ws.code, ws);
    send(ws, { type: 'code', code: ws.code });
  });
  ws.on('close', () => pending.delete(ws.code));
});
setInterval(() => wss.clients.forEach((ws) => ws.ping()), 30_000); // keeps proxies from closing idle sockets

function link(code, userId) {
  const ws = pending.get(code);
  if (!ws) return false;
  const token = crypto.randomUUID();
  links[token] = userId;
  fs.writeFileSync(LINKS_FILE, JSON.stringify(links, null, 2));
  pending.delete(code);
  ws.userId = userId;
  send(ws, { type: 'linked', token });
  return true;
}

// With a guild: only apps whose owner sits in one of its voice channels.
// Without (POST /send tests): every connected app.
function broadcast({ url, kind, caption = '', author = {} }, guild) {
  if (!/^https?:\/\//.test(url ?? '')) throw new Error('url must be http(s)');
  if (!['image', 'video'].includes(kind)) throw new Error('kind must be image or video');
  if (author.avatar && !/^https?:\/\//.test(author.avatar)) throw new Error('avatar must be http(s)');
  const msg = JSON.stringify({
    type: 'meme',
    url,
    kind,
    caption: String(caption).slice(0, 200),
    author: { name: String(author.name ?? '?').slice(0, 40), avatar: author.avatar ?? '' },
    delay: DELAY_MS,
  });
  const n = deliver(msg, guild);
  console.log(`meme from ${author.name} -> ${n} client(s)`);
  return n;
}

function deliver(msg, guild) {
  let n = 0;
  for (const ws of wss.clients) {
    if (ws.readyState !== ws.OPEN) continue;
    if (guild && !guild.voiceStates.cache.get(ws.userId)?.channelId) continue;
    ws.send(msg);
    n++;
  }
  return n;
}

server.listen(PORT, HOST, () => console.log(`listening on ${HOST ?? '*'}:${PORT}`));

if (process.env.DISCORD_TOKEN) {
  const command = new SlashCommandBuilder()
    .setName('meme')
    .setDescription("Affiche un mème sur l'écran des gens en vocal")
    .addAttachmentOption((o) => o.setName('fichier').setDescription('Image, gif ou vidéo'))
    .addStringOption((o) => o.setName('lien').setDescription('Lien TikTok, YouTube, image ou vidéo'))
    .addStringOption((o) => o.setName('legende').setDescription('Texte sous le mème').setMaxLength(200));
  const stopCommand = new SlashCommandBuilder().setName('stop').setDescription('Coupe le mème en cours chez tout le monde');
  const clearCommand = new SlashCommandBuilder()
    .setName('clearqueue')
    .setDescription("Coupe le mème en cours et vide la file d'attente chez tout le monde");
  const linkCommand = new SlashCommandBuilder()
    .setName('lier')
    .setDescription('Relie ton app LiveMeme à ton compte Discord')
    .addStringOption((o) => o.setName('code').setDescription("Le code affiché dans le menu de l'app").setRequired(true));

  const bot = new Client({ intents: [GatewayIntentBits.Guilds, GatewayIntentBits.GuildVoiceStates] });
  // Guild commands show up instantly, global ones can lag.
  const register = (g) =>
    g.commands.set([command, stopCommand, clearCommand, linkCommand]).then(
      () => console.log(`discord: commands ready on "${g.name}"`),
      (e) => console.error(`discord: /meme failed on "${g.name}": ${e.message}`),
    );
  bot.once(Events.ClientReady, () => {
    console.log(`discord: logged in as ${bot.user.tag}`);
    bot.guilds.cache.forEach(register);
  });
  bot.on(Events.GuildCreate, register);

  bot.on(Events.InteractionCreate, async (i) => {
    if (!i.isChatInputCommand()) return;
    if (i.commandName === 'lier') {
      const ok = link(i.options.getString('code').trim(), i.user.id);
      return i.reply({
        content: ok ? 'App liée à ton compte. Tu verras les mèmes quand tu es en vocal.' : "Code inconnu : regarde celui affiché dans le menu de l'app.",
        flags: MessageFlags.Ephemeral,
      });
    }
    if (i.commandName === 'stop' || i.commandName === 'clearqueue') {
      const n = deliver(JSON.stringify({ type: i.commandName === 'stop' ? 'stop' : 'clear' }), i.guild);
      const what = i.commandName === 'stop' ? 'Mème coupé' : 'File vidée';
      return i.reply({ content: `${what} pour ${n} personne(s) en vocal.`, flags: MessageFlags.Ephemeral });
    }
    if (i.commandName !== 'meme') return;
    const file = i.options.getAttachment('fichier');
    const url = file?.url ?? i.options.getString('lien');
    if (!url) return i.reply({ content: 'Il faut un fichier ou un lien.', flags: MessageFlags.Ephemeral });
    await i.deferReply({ flags: MessageFlags.Ephemeral }); // yt-dlp can take longer than Discord's 3s
    const who = i.member?.displayAvatarURL ? i.member : i.user;
    try {
      const n = broadcast({
        ...(await resolveMedia(url)),
        caption: i.options.getString('legende') ?? '',
        author: { name: i.member?.displayName ?? i.user.displayName, avatar: who.displayAvatarURL({ size: 128 }) },
      }, i.guild);
      await i.editReply(n ? `Affiché pour ${n} personne(s) en vocal.` : "Personne en vocal n'a l'app ouverte, rien d'affiché.");
    } catch (e) {
      await i.editReply(`Pas envoyé : ${e.message}`);
    }
  });

  bot.login(process.env.DISCORD_TOKEN);
} else {
  console.log('DISCORD_TOKEN missing: bot disabled, POST /send only');
}
