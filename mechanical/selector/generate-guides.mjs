import { writeFile } from 'node:fs/promises';

function corners(width, depth, z, centerX = 0) {
  return [
    [centerX - width / 2, -depth / 2, z],
    [centerX + width / 2, -depth / 2, z],
    [centerX + width / 2, depth / 2, z],
    [centerX - width / 2, depth / 2, z],
  ];
}

function quad(triangles, a, b, c, d) {
  triangles.push([a, b, c], [a, c, d]);
}

function walls(triangles, sections, inward = false) {
  for (let section = 1; section < sections.length; section++) {
    const [below, above] = sections.slice(section - 1, section + 1);
    for (let index = 0; index < 4; index++) {
      const next = (index + 1) % 4;
      const face = [below[index], below[next], above[next], above[index]];
      quad(triangles, ...(inward ? face.reverse() : face));
    }
  }
}

function ring({ bottomOuter, topOuter, bottomOpening, topOpening, height }) {
  const outer = [corners(...bottomOuter, 0), corners(...topOuter, height)];
  const inner = [corners(...bottomOpening, 0), corners(...topOpening, height)];
  const triangles = [];
  walls(triangles, outer);
  walls(triangles, inner, true);
  for (let index = 0; index < 4; index++) {
    const next = (index + 1) % 4;
    quad(triangles, outer[0][index], inner[0][index], inner[0][next], outer[0][next]);
    quad(triangles, outer[1][index], outer[1][next], inner[1][next], inner[1][index]);
  }
  return triangles;
}

function cheek() {
  const sections = [
    corners(1.1, 12.6, 0, 0.55),
    corners(1.1, 12.6, 20, 0.55),
    corners(0.35, 12.6, 25, 0.175),
  ];
  const triangles = [];
  walls(triangles, sections);
  quad(triangles, ...sections[0].toReversed());
  quad(triangles, ...sections.at(-1));
  return triangles;
}

function normal([a, b, c]) {
  const u = b.map((coordinate, index) => coordinate - a[index]);
  const v = c.map((coordinate, index) => coordinate - a[index]);
  const cross = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
  const magnitude = Math.hypot(...cross);
  if (magnitude === 0) throw new Error('Degenerate face');
  return cross.map(coordinate => coordinate / magnitude);
}

function stl(name, triangles) {
  const edges = new Map();
  let volumeTimesSix = 0;
  for (const [a, b, c] of triangles) {
    volumeTimesSix += a[0] * (b[1] * c[2] - b[2] * c[1]) +
      a[1] * (b[2] * c[0] - b[0] * c[2]) + a[2] * (b[0] * c[1] - b[1] * c[0]);
    for (const [start, end] of [[a, b], [b, c], [c, a]]) {
      const points = [start.join(','), end.join(',')];
      const direction = points[0] < points[1] ? 1 : -1;
      const key = points.sort().join('|');
      const [count = 0, sign = 0] = edges.get(key) ?? [];
      edges.set(key, [count + 1, sign + direction]);
    }
  }
  if (volumeTimesSix <= 0 || [...edges.values()].some(([count, sign]) => count !== 2 || sign !== 0)) {
    throw new Error(`${name} requires a closed, consistently oriented mesh`);
  }

  const buffer = Buffer.alloc(84 + 50 * triangles.length);
  buffer.write(name, 0, 80, 'ascii');
  buffer.writeUInt32LE(triangles.length, 80);
  for (const [index, points] of triangles.entries()) {
    const numbers = [...normal(points), ...points.flat()];
    for (const [position, number] of numbers.entries()) {
      buffer.writeFloatLE(number, 84 + 50 * index + 4 * position);
    }
  }
  return buffer;
}

const parts = {
  'outlet-cheek': cheek(),
  'station-catch-upper': ring({
    bottomOuter: [72.6, 18], topOuter: [72.6, 18],
    bottomOpening: [71, 14], topOpening: [71, 16], height: 11,
  }),
  'station-catch-lower': ring({
    bottomOuter: [68.6, 22], topOuter: [72.6, 24],
    bottomOpening: [66, 20], topOpening: [71, 22], height: 8,
  }),
};

await Promise.all(Object.entries(parts).map(([name, triangles]) =>
  writeFile(new URL(`./${name}.stl`, import.meta.url), stl(name, triangles)),
));
