import http from 'node:http';
import { WebSocketServer } from 'ws';
import { Client, Events, GatewayIntentBits, MessageFlags, SlashCommandBuilder } from 'discord.js';

const PORT = process.env.PORT || 3210;
const SEND_KEY = process.env.SEND_KEY; // protects POST /send (tests, future web UI)
const DELAY_MS = 2000; // every client preloads during this delay, then all play together

const server = http.createServer((req, res) => {
  if (req.method !== 'POST' || req.url !== '/send') return res.end('livememe\n');
  if (!SEND_KEY || req.headers.authorization !== SEND_KEY) return res.writeHead(401).end('unauthorized\n');
  let body = '';
  req.on('data', (c) => (body += c));
  req.on('end', () => {
    try {
      res.end(`sent to ${broadcast(JSON.parse(body))}\n`);
    } catch (e) {
      res.writeHead(400).end(`${e.message}\n`);
    }
  });
});

const wss = new WebSocketServer({ server });
wss.on('connection', () => console.log(`client connected (${wss.clients.size})`));
setInterval(() => wss.clients.forEach((ws) => ws.ping()), 30_000); // keeps proxies from closing idle sockets

function broadcast({ url, kind, caption = '', author = {} }) {
  if (!/^https?:\/\//.test(url ?? '')) throw new Error('url must be http(s)');
  if (!['image', 'video'].includes(kind)) throw new Error('kind must be image or video');
  if (author.avatar && !/^https?:\/\//.test(author.avatar)) throw new Error('avatar must be http(s)');
  const msg = JSON.stringify({
    url,
    kind,
    caption: String(caption).slice(0, 200),
    author: { name: String(author.name ?? '?').slice(0, 40), avatar: author.avatar ?? '' },
    delay: DELAY_MS,
  });
  let n = 0;
  for (const ws of wss.clients) if (ws.readyState === ws.OPEN) ws.send(msg), n++;
  console.log(`meme from ${author.name} -> ${n} client(s)`);
  return n;
}

server.listen(PORT, () => console.log(`listening on :${PORT}`));

if (process.env.DISCORD_TOKEN) {
  const command = new SlashCommandBuilder()
    .setName('meme')
    .setDescription("Affiche un mème sur l'écran de tout le monde")
    .addAttachmentOption((o) => o.setName('fichier').setDescription('Image, gif ou vidéo'))
    .addStringOption((o) => o.setName('lien').setDescription('Lien direct vers une image ou une vidéo'))
    .addStringOption((o) => o.setName('legende').setDescription('Texte sous le mème').setMaxLength(200));

  const bot = new Client({ intents: [GatewayIntentBits.Guilds] });
  // Guild commands show up instantly, global ones can lag.
  bot.once(Events.ClientReady, () => {
    console.log(`discord: logged in as ${bot.user.tag}`);
    bot.guilds.cache.forEach((g) => g.commands.set([command]));
  });
  bot.on(Events.GuildCreate, (g) => g.commands.set([command]));

  bot.on(Events.InteractionCreate, async (i) => {
    if (!i.isChatInputCommand() || i.commandName !== 'meme') return;
    const file = i.options.getAttachment('fichier');
    const url = file?.url ?? i.options.getString('lien');
    const reply = (content) => i.reply({ content, flags: MessageFlags.Ephemeral });
    if (!url) return reply('Il faut un fichier ou un lien.');
    const isVideo = file ? file.contentType?.startsWith('video/') : /\.(mp4|webm|mov)(\?|$)/i.test(url);
    const who = i.member?.displayAvatarURL ? i.member : i.user;
    try {
      const n = broadcast({
        url,
        kind: isVideo ? 'video' : 'image',
        caption: i.options.getString('legende') ?? '',
        author: { name: i.member?.displayName ?? i.user.displayName, avatar: who.displayAvatarURL({ size: 128 }) },
      });
      await reply(n ? `Envoyé sur ${n} écran(s).` : "Envoyé, mais personne n'a l'app ouverte.");
    } catch (e) {
      await reply(`Pas envoyé : ${e.message}`);
    }
  });

  bot.login(process.env.DISCORD_TOKEN);
} else {
  console.log('DISCORD_TOKEN missing: bot disabled, POST /send only');
}
