import { mkdir, writeFile } from 'node:fs/promises';
import { join } from 'node:path';

const defaults = {
  'inner-radius': 320,
  'bin-span': 66,
  'bin-depth': 90,
  'bin-height': 38,
  'sensor-overhang': 10,
  'bed-width': 180,
  'bed-depth': 180
};
const usage = 'node mechanical/generate-bins.mjs <output-directory> [--inner-radius 320] [--bin-span 66] [--bin-depth 90] [--bin-height 38] [--sensor-overhang 10] [--bed-width 180] [--bed-depth 180]';
const [output, ...args] = process.argv.slice(2);
if (!output || output === '--help') {
  console.log(usage);
  process.exit(output ? 0 : 1);
}
const settings = { ...defaults };
for (let index = 0; index < args.length; index += 2) {
  const flag = args[index];
  const name = flag.slice(2);
  const value = Number(args[index + 1]);
  if (!flag.startsWith('--') || !Object.hasOwn(defaults, name) || !Number.isFinite(value) || value <= 0) {
    throw new Error(`Invalid parameter ${flag}.\n${usage}`);
  }
  settings[name] = value;
}

const span = settings['bin-span'];
const depth = settings['bin-depth'];
const height = settings['bin-height'];
const radius = settings['inner-radius'];
const sensorOverhang = settings['sensor-overhang'];
if (span < 63 || depth < 70 || height < 25) {
  throw new Error('Use at least 63 mm clear span, 70 mm outside depth, and 25 mm outside cup height.');
}

const wall = 2.6;
const floor = 3.2;
const base = 4;
const cupFront = 4;
const cupRear = cupFront + depth;
const stationDepth = cupRear + 10;
const innerHalf = span / 2;
const cupHalf = innerHalf + wall;
const runnerHalf = cupHalf + 0.6;
const pierInner = runnerHalf + 0.6;
const stationHalf = pierInner + 6.5;
const beamY = 18;
const beamZ = base + height + 13;
const pierTop = beamZ + 14;
const spoutHalfDepth = 6.5;
const stepAngle = 20;
const halfStep = stepAngle * Math.PI / 360;
const stationClearance = 2 * (radius * Math.sin(halfStep) - stationHalf * Math.cos(halfStep));
const sensorClearance = 2 * (
  (radius + beamY - 12) * Math.sin(halfStep) - (stationHalf + sensorOverhang) * Math.cos(halfStep)
);
const clearance = Math.min(stationClearance, sensorClearance);
if (clearance < 5) {
  const baseRadius = (stationHalf * Math.cos(halfStep) + 2.5) / Math.sin(halfStep);
  const sensorRadius = ((stationHalf + sensorOverhang) * Math.cos(halfStep) + 2.5) /
    Math.sin(halfStep) - (beamY - 12);
  throw new Error(`Use an inner radius of at least ${Math.ceil(Math.max(baseRadius, sensorRadius))} mm for 5 mm of separation. Increase radius if your sensor heads project farther than the configured allowance.`);
}

const block = (x0, x1, y0, y1, z0, z1) => [[x0, x1], [y0, y1], [z0, z1]];
const cupSolids = [
  block(-cupHalf, cupHalf, cupFront, cupRear, 0, height),
  block(-12, 12, cupRear, cupRear + 7, 0, 5)
];
const cupVoids = [block(-innerHalf, innerHalf, cupFront + wall, cupRear - wall, floor, height)];

const mountSolids = [
  block(-stationHalf, stationHalf, 0, stationDepth, 0, base),
  block(-stationHalf, -runnerHalf, 1, cupRear + 2.6, base, base + 3),
  block(runnerHalf, stationHalf, 1, cupRear + 2.6, base, base + 3),
  block(-runnerHalf, runnerHalf, 1, cupFront - 0.6, base, base + 3)
];
const mountVoids = [];
for (const side of [-1, 1]) {
  const [outside, inside] = [side * stationHalf, side * pierInner].sort((a, b) => a - b);
  mountSolids.push(block(outside, inside, beamY - 12, beamY + 12, base, pierTop));
  mountVoids.push(block(outside, inside, beamY - 4, beamY + 4, beamZ - 4, beamZ + 4));
  for (const strapY of [beamY - 8, beamY + 8]) {
    for (const strapZ of [beamZ - 7, beamZ + 7]) {
      mountVoids.push(block(outside, inside, strapY - 1.4, strapY + 1.4, strapZ - 1.5, strapZ + 1.5));
    }
  }
  const [stopX0, stopX1] = [side * (runnerHalf - 8), side * runnerHalf].sort((a, b) => a - b);
  mountSolids.push(block(stopX0, stopX1, cupRear + 0.6, cupRear + 2.6, base, base + 3));
}
const holes = [-22, 22].flatMap(x => [12, cupRear - 12].map(y => [x, y]));
for (const [x, y] of holes) {
  mountVoids.push(block(x - 1.75, x + 1.75, y - 1.75, y + 1.75, 0, base));
  mountVoids.push(block(x - 3.3, x + 3.3, y - 3.3, y + 3.3, base - 2.5, base));
}

const spoutSolids = [
  block(-cupHalf, cupHalf, -spoutHalfDepth - wall, spoutHalfDepth + wall, 0, 25),
  block(-cupHalf, cupHalf, -spoutHalfDepth - wall - 6, spoutHalfDepth + wall + 6, 0, 3)
];
const spoutVoids = [block(-innerHalf, innerHalf, -spoutHalfDepth, spoutHalfDepth, 0, 25)];
for (const x of [-23, 23]) {
  for (const y of [-spoutHalfDepth - wall - 3, spoutHalfDepth + wall + 3]) {
    spoutVoids.push(block(x - 1.75, x + 1.75, y - 1.75, y + 1.75, 0, 3));
  }
}

function mesh(solids, voids) {
  // Subdivide space at each box boundary so every exposed quad shares full edges.
  const boxes = [...solids, ...voids];
  const coordinates = [0, 1, 2].map(axis =>
    [...new Set(boxes.flatMap(box => box[axis]))].sort((a, b) => a - b));
  const sizes = coordinates.map(points => points.length - 1);
  const middle = coordinates.map(points => points.slice(1).map((value, i) => (points[i] + value) / 2));
  const cells = new Set();
  const key = position => position.join(',');
  const inside = (box, point) => box.every(([low, high], axis) => point[axis] > low && point[axis] < high);
  for (let x = 0; x < sizes[0]; x++) {
    for (let y = 0; y < sizes[1]; y++) {
      for (let z = 0; z < sizes[2]; z++) {
        const point = [middle[0][x], middle[1][y], middle[2][z]];
        if (solids.some(box => inside(box, point)) && !voids.some(box => inside(box, point))) {
          cells.add(key([x, y, z]));
        }
      }
    }
  }

  const triangles = [];
  for (const cell of cells) {
    const position = cell.split(',').map(Number);
    for (const axis of [0, 1, 2]) {
      const u = (axis + 1) % 3;
      const v = (axis + 2) % 3;
      for (const sign of [-1, 1]) {
        const neighbor = position.slice();
        neighbor[axis] += sign;
        if (cells.has(key(neighbor))) continue;
        const vertices = [[0, 0], [1, 0], [1, 1], [0, 1]].map(([du, dv]) => {
          const point = position.slice();
          point[axis] += Number(sign > 0);
          point[u] += du;
          point[v] += dv;
          return point.map((index, i) => coordinates[i][index]);
        });
        if (sign < 0) vertices.reverse();
        const normal = [0, 0, 0];
        normal[axis] = sign;
        triangles.push({ normal, points: [vertices[0], vertices[1], vertices[2]] });
        triangles.push({ normal, points: [vertices[0], vertices[2], vertices[3]] });
      }
    }
  }
  return triangles;
}

function validate(triangles, name) {
  const edges = new Map();
  const bound = [0, 1, 2].map(axis => {
    const values = triangles.flatMap(triangle => triangle.points.map(vertex => vertex[axis]));
    return Math.max(...values) - Math.min(...values);
  });
  let volumeTimesSix = 0;
  for (const { points } of triangles) {
    const [a, b, c] = points;
    volumeTimesSix += a[0] * (b[1] * c[2] - b[2] * c[1]) +
      a[1] * (b[2] * c[0] - b[0] * c[2]) + a[2] * (b[0] * c[1] - b[1] * c[0]);
    for (let i = 0; i < 3; i++) {
      const ends = [points[i], points[(i + 1) % 3]].map(point => point.join(','));
      const direction = ends[0] < ends[1] ? 1 : -1;
      const key = ends.sort().join('|');
      const counts = edges.get(key) ?? [0, 0];
      counts[0]++;
      counts[1] += direction;
      edges.set(key, counts);
    }
  }
  if (volumeTimesSix <= 0 || [...edges.values()].some(([count, balance]) => count !== 2 || balance !== 0)) {
    throw new Error(`${name} needs a closed mesh with outward-facing triangles.`);
  }
  const fits = (width, depth) => width <= settings['bed-width'] && depth <= settings['bed-depth'];
  if (!fits(bound[0], bound[1]) && !fits(bound[1], bound[0])) {
    throw new Error(`${name} needs a build area of at least ${bound[0].toFixed(1)} × ${bound[1].toFixed(1)} mm.`);
  }
  return bound;
}

function stl(triangles, name) {
  const data = Buffer.alloc(84 + triangles.length * 50);
  data.write(name, 0, 80, 'ascii');
  data.writeUInt32LE(triangles.length, 80);
  let offset = 84;
  for (const { normal, points } of triangles) {
    for (const value of [...normal, ...points.flat()]) {
      data.writeFloatLE(value, offset);
      offset += 4;
    }
    offset += 2;
  }
  return data;
}

const models = [
  ['review-and-value-bin.stl', cupSolids, cupVoids, 7],
  ['bin-station.stl', mountSolids, mountVoids, 7],
  ['chute-outlet.stl', spoutSolids, spoutVoids, 1]
].map(([name, solids, voids, copies]) => {
  const triangles = mesh(solids, voids);
  const bounds = validate(triangles, name);
  return { name, bounds, copies, data: stl(triangles, name) };
});

const rows = [];
for (let bin = 0; bin < 7; bin++) {
  const angleDegrees = (bin - 3) * stepAngle;
  const angle = angleDegrees * Math.PI / 180;
  for (const [point, x, y] of [['station-front-center', 0, 0], ['beam-center', 0, beamY],
    ...holes.map(([x, y], i) => [`m3-hole-${i + 1}`, x, y])]) {
    const globalX = x * Math.cos(angle) + (radius + y) * Math.sin(angle);
    const globalY = -x * Math.sin(angle) + (radius + y) * Math.cos(angle);
    rows.push([bin, angleDegrees, point, globalX.toFixed(2), globalY.toFixed(2)].join(','));
  }
}

await mkdir(output, { recursive: true });
await Promise.all([
  ...models.map(({ name, data }) => writeFile(join(output, name), data)),
  writeFile(join(output, 'drill-layout-mm.csv'), 'bin_id,clockwise_from_forward_deg,point,x_mm,y_mm\n' + rows.join('\n') + '\n')
]);
for (const { name, bounds, copies } of models) {
  console.log(`${copies} × ${name} (${bounds.map(value => value.toFixed(1)).join(' × ')} mm)`);
}
console.log(`Station front radius ${radius} mm. Minimum clearance including sensor heads ${clearance.toFixed(1)} mm.`);
console.log(`Beam axis is ${beamY} mm back from the station front at Z ${beamZ} mm. Place the rotating outlet bottom about Z ${beamZ + 18} mm.`);
