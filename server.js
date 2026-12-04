import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { extname, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('.', import.meta.url));
const types = { '.html': 'text/html', '.css': 'text/css', '.js': 'text/javascript', '.svg': 'image/svg+xml', '.png': 'image/png', '.ico': 'image/x-icon', '.woff2': 'font/woff2' };
const port = Number(process.env.PORT ?? 5173);

const server = createServer(async (req, res) => {
  try {
    if (!['GET', 'HEAD'].includes(req.method)) {
      res.writeHead(405, { Allow: 'GET, HEAD' }).end();
      return;
    }
    const path = decodeURIComponent(new URL(req.url, 'http://localhost').pathname);
    const library = path.startsWith('/lib/');
    const base = resolve(root, library ? 'lib' : 'public');
    const name = path === '/' ? 'index.html' : path.slice(library ? 5 : 1);
    const file = resolve(base, name);
    const mime = types[extname(file)];
    if (!mime || !file.startsWith(base + sep)) {
      res.writeHead(404).end();
      return;
    }
    const body = await readFile(file);
    res.writeHead(200, {
      'Content-Type': mime + (mime.startsWith('text/') ? '; charset=utf-8' : ''),
      'X-Content-Type-Options': 'nosniff',
      'Cache-Control': 'no-cache'
    });
    res.end(req.method === 'HEAD' ? undefined : body);
  } catch {
    res.writeHead(404).end('File unavailable');
  }
});

server.on('error', error => {
  console.error(error.code === 'EADDRINUSE' ? 'Port is in use. Set PORT to another local port.' : error.message);
  process.exitCode = 1;
});
const bindAddress = process.env.BENCHSORT_BIND || '127.0.0.1';
server.listen(port, bindAddress, () => {
  console.log(`BenchSort is listening at http://${bindAddress}:${server.address().port}`);
});
