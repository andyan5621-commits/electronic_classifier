import { readFileSync } from 'node:fs';

const defaults = {
  plateWidth: 18,
  plateLength: 48,
  plateThickness: 3,
  tieHoleDiameter: 2.6,
  tiePitch: 8,
  lowerTieAboveDatum: 8,
  tieRowSpacing: 12,
  hoseOD: 4,
  hoseProjection: 6,
  tipProjection: 6,
  freeLip: 2,
  narrowOD: 1.6,
  narrowBore: 0.8,
  wideOD: 3,
  wideBore: 1.2,
};

function readSpec(args) {
  if (args.length > 1) throw new Error('Usage: node generate-coupon.mjs [spec.json]');
  const overrides = args.length ? JSON.parse(readFileSync(args[0], 'utf8')) : {};
  if (overrides === null || typeof overrides !== 'object' || Array.isArray(overrides)) {
    throw new Error('The spec must be a JSON object of dimensions in millimetres.');
  }
  for (const [name, value] of Object.entries(overrides)) {
    if (!Object.hasOwn(defaults, name) || !Number.isFinite(value) || value <= 0) {
      throw new Error(`Invalid dimension: ${name}. Use a listed key and a positive number.`);
    }
  }
  return { ...defaults, ...overrides };
}

function validate(spec) {
  const {
    plateWidth, plateLength, tieHoleDiameter, tiePitch, lowerTieAboveDatum,
    tieRowSpacing, hoseOD, hoseProjection, tipProjection, freeLip,
    narrowOD, narrowBore, wideOD, wideBore,
  } = spec;
  const holeRadius = tieHoleDiameter / 2;
  const webs = [
    (plateWidth - tiePitch) / 2 - holeRadius,
    lowerTieAboveDatum - holeRadius,
    plateLength - lowerTieAboveDatum - tieRowSpacing - holeRadius,
    tieRowSpacing - tieHoleDiameter,
  ];
  if (Math.min(...webs) < 2) throw new Error('Tie holes need at least 2 mm of material between holes or to a plate edge.');
  if (tiePitch - tieHoleDiameter - hoseOD < 1) {
    throw new Error('Keep at least 0.5 mm between the hose and each tie hole in the front view.');
  }
  if (Math.min(narrowOD - narrowBore, wideOD - wideBore) < 0.5 || narrowOD >= wideOD || wideOD > hoseOD) {
    throw new Error('Tips need at least 0.25 mm radial wall and narrowOD < wideOD <= hoseOD.');
  }
  if (freeLip >= tipProjection) throw new Error('The free lip must be shorter than the exposed tip.');
  if (plateWidth > 46 || plateLength > 84 || hoseProjection + tipProjection > 32 || hoseOD > 20 || wideOD > 8) {
    throw new Error('Geometry exceeds the space reserved on the A4 sheet.');
  }
}

function number(value) {
  return Number(value.toFixed(5));
}

function holder(spec) {
  const { plateWidth, plateLength, plateThickness, tieHoleDiameter, tiePitch,
    lowerTieAboveDatum, tieRowSpacing } = spec;
  const lowerTieY = plateLength - lowerTieAboveDatum;
  const holes = [lowerTieY - tieRowSpacing, lowerTieY].flatMap((y, row) =>
    [-tiePitch / 2, tiePitch / 2].map((x, col) => {
      const mark = Math.min(tieHoleDiameter / 3, 0.7);
      return `<circle id="tie-${row + 1}-${col + 1}" class="cut" cx="${number(x)}" cy="${number(y)}" r="${number(tieHoleDiameter / 2)}"/>
    <path class="fine" d="M${number(x - mark)} ${number(y)}H${number(x + mark)} M${number(x)} ${number(y - mark)}V${number(y + mark)}"/>`;
    }),
  );
  return `<text class="label middle" x="54" y="35">Holder transfer</text>
  <g transform="translate(54 42)">
    <rect id="plate" class="cut" x="${number(-plateWidth / 2)}" y="0" width="${number(plateWidth)}" height="${number(plateLength)}"/>
    <path class="ref" d="M0 0V${number(plateLength)}"/>
    ${holes.join('\n    ')}
    <text class="middle" x="0" y="${number(plateLength + 5)}">Lower edge datum</text>
  </g>
  <text class="middle" x="54" y="139">${plateWidth} × ${plateLength} × ${plateThickness} plate</text>
  <text class="middle" x="54" y="145">4 × Ø${tieHoleDiameter} through</text>
  <text class="middle" x="54" y="151">${tiePitch} across × ${tieRowSpacing} along</text>
  <text class="middle" x="54" y="157">Lower row ${lowerTieAboveDatum} above datum</text>`;
}

function tipView(id, label, x, od, bore, spec) {
  const { hoseOD, hoseProjection, tipProjection, freeLip } = spec;
  const reach = hoseProjection + tipProjection;
  const lipStart = reach - freeLip;
  return `<g id="tip-${id}" transform="translate(${x} 48)">
    <text class="label middle" y="-8">${label}</text>
    <path class="fine" d="M-12 0H12"/>
    <rect id="${id}-hose" class="ref" x="${number(-hoseOD / 2)}" y="0" width="${number(hoseOD)}" height="${number(hoseProjection)}"/>
    <rect id="${id}-profile" class="ref" x="${number(-od / 2)}" y="${number(hoseProjection)}" width="${number(od)}" height="${number(tipProjection)}"/>
    <path class="fine" d="M${number(-od / 2)} ${number(lipStart)}H${number(od / 2)}"/>
    <path id="${id}-face" class="cut" d="M${number(-od / 2)} ${number(reach)}H${number(od / 2)}"/>
    <circle id="${id}-od" class="fine" cy="42" r="${number(od / 2)}"/>
    <circle id="${id}-bore" class="fine" cy="42" r="${number(bore / 2)}"/>
    <text class="middle" y="51">Ø${od} face / Ø${bore} bore</text>
  </g>`;
}

function svg(spec) {
  const { hoseOD, hoseProjection, tipProjection, freeLip, narrowOD, narrowBore, wideOD, wideBore } = spec;
  return `<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297" role="img" aria-labelledby="title description">
  <title id="title">Manual pickup fit-test coupon</title>
  <desc id="description">Actual-size holder transfer, two pickup tip references and independent print scale bars.</desc>
  <style>
    text { font-family: Arial, sans-serif; font-size: 3.2px; fill: #000 }
    .title { font-size: 5.5px; font-weight: bold }
    .label { font-weight: bold }
    .middle { text-anchor: middle }
    .cut, .fine, .ref { fill: none; stroke: #000 }
    .cut { stroke-width: .2 }
    .fine, .ref { stroke-width: .12 }
    .ref { stroke-dasharray: .7 .35 }
  </style>
  <rect width="210" height="297" fill="#fff"/>
  <text class="title" x="29" y="17">Manual pickup fit-test coupon</text>
  <text x="29" y="24">A4 portrait · 100% (Actual Size) · Dimensions in millimetres</text>
  ${holder(spec)}
  <text class="label middle" x="137" y="35">Tip references · side and end</text>
  ${tipView('a', 'A · Narrow', 111, narrowOD, narrowBore, spec)}
  ${tipView('b', 'B · Wide', 163, wideOD, wideBore, spec)}
  <text x="95" y="109">Top line is the holder lower edge.</text>
  <text x="95" y="115">Ø${hoseOD} hose projects ${hoseProjection} below edge.</text>
  <text x="95" y="121">Tip projects ${tipProjection} below hose end.</text>
  <text x="95" y="127">Last ${freeLip} at face is soft and unsupported.</text>
  <text x="95" y="133">Face is ${number(hoseProjection + tipProjection)} below holder edge.</text>
  <text x="95" y="143">Tip profiles are fit references.</text>
  <text x="95" y="149">Measure the assembled shoulder and face.</text>
  <text class="label" x="31" y="173">Nominal resistor footprint</text>
  <rect id="resistor-footprint" class="ref" x="32" y="179" width="6" height="2"/>
  <text x="42" y="181">6 × 2 body · measure radius, usable crown and lead height on stock</text>
  <text x="31" y="194">Transfer the holder outline and the four hole centres. Dashes mark references.</text>
  <text x="31" y="200">Use insulating stock and smooth cut edges. Centre the hose on the dashed line.</text>
  <text x="31" y="206">Read both scale bars between end-tick centres before transferring the plate.</text>
  <path id="scale-y" class="cut" d="M16 114V214 M14 114H18 M14 214H18"/>
  <text class="middle label" transform="translate(11 164) rotate(-90)">Y · 100 mm</text>
  <path id="scale-x" class="cut" d="M55 241H155 M55 239V243 M155 239V243"/>
  <text class="middle label" x="105" y="237">X · 100 mm</text>
  <text class="middle" x="105" y="250">Both spans must measure 100.00 ± 0.25 mm.</text>
</svg>
`;
}

try {
  const spec = readSpec(process.argv.slice(2));
  validate(spec);
  process.stdout.write(svg(spec));
} catch (error) {
  process.stderr.write(`${error.message}\n`);
  process.exitCode = 1;
}
