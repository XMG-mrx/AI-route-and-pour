import { readFileSync } from 'fs';

const pcb = readFileSync('C:\\Users\\runxun.ma\\.openclaw\\workspace\\placement\\S23XP_Hyd_Boost.kicad_pcb', 'utf8');

// Extract board thickness
const thickMatch = pcb.match(/\(thickness\s+(\S+)\)/);
console.log(`=== THICKNESS: ${thickMatch?.[1] || 'unknown'} ===`);

// Footprints
const fpRegex = /\(footprint "([^"]+)"([\s\S]*?)\(attr/;
const fps = [];
let match;
let remaining = pcb;
while ((match = pcb.match(fpRegex)) !== null) {
    const block = match[0];
    const refMatch = block.match(/property "Reference" "([^"]+)"/);
    const valMatch = block.match(/property "Value" "([^"]+)"/);
    const descMatch = block.match(/property "Description" "([^"]+)"/);
    const atMatch = block.match(/\(at\s+([\d.-]+)\s+([\d.-]+)(?:\s+(\d+))?/);
    fps.push({
        fp: match[1],
        ref: refMatch ? refMatch[1] : '?',
        val: valMatch ? valMatch[1] : '?',
        desc: descMatch ? descMatch[1] : '',
        x: atMatch ? parseFloat(atMatch[1]) : NaN,
        y: atMatch ? parseFloat(atMatch[2]) : NaN,
        rot: atMatch && atMatch[3] ? parseInt(atMatch[3]) : 0
    });
    // Remove matched portion to find next
    remaining = pcb.substring(pcb.indexOf(match[0]) + match[0].length);
    if (remaining.length < 50) break;
}
console.log(`\n=== FOOTPRINTS: ${fps.length} ===`);
fps.forEach(f => {
    console.log(`  ${f.ref}: ${f.val} | rot=${f.rot} | (${f.x.toFixed(1)}, ${f.y.toFixed(1)}) | fp=${f.fp}`);
    if (f.desc) console.log(`    desc: ${f.desc.substring(0, 80)}`);
});

// Track segments
const segRegex = /\(segment\s+\(\s*start\s+([\d.-]+)\s+([\d.-]+)\)\s+end\s+([\d.-]+)\s+([\d.-]+)\)\s+\(width\s+([\d.]+)\)\s+\(layer\s+"([^"]+)"\)/g;
const segments = [];
let sMatch;
while ((sMatch = segRegex.exec(pcb)) !== null) {
    segments.push({
        x1: parseFloat(sMatch[1]), y1: parseFloat(sMatch[2]),
        x2: parseFloat(sMatch[3]), y2: parseFloat(sMatch[4]),
        w: parseFloat(sMatch[5]), layer: sMatch[6]
    });
}
console.log(`\n=== TRACKS: ${segments.length} segments ===`);
if (segments.length > 0 && segments.length <= 100) {
    segments.forEach((s, i) => {
        console.log(`  ${i+1}: (${s.x1},${s.y1})->(${s.x2},${s.y2}) w=${s.w} ${s.layer}`);
    });
} else if (segments.length > 100) {
    console.log(`  First 20:`);
    segments.slice(0, 20).forEach((s, i) => {
        console.log(`  ${i+1}: (${s.x1},${s.y1})->(${s.x2},${s.y2}) w=${s.w} ${s.layer}`);
    });
    console.log(`  ... and ${segments.length - 20} more`);
}

// Zones
const zoneRegex = /\(zone\s+\(([\s\S]*?)\n\t\)/;
const zones = [];
zoneRegex.lastIndex = 0;
while ((zoneRegex.exec(pcb)) !== null) {
    // Use a different approach for nested parens
}
// Better zone detection
const zonePositions = [];
let zIdx = 0;
while ((zIdx = pcb.indexOf('(zone', zIdx)) !== -1) {
    zonePositions.push(zIdx);
    zIdx += 6;
}
console.log(`\n=== ZONES: ${zonePositions.length} ===`);
zonePositions.forEach(zp => {
    const start = zp;
    // Find the end of this zone by matching parenthesis depth
    let depth = 0;
    let i = start;
    let layer = '';
    const name = pcb.substring(start, Math.min(start + 300)).match(/name\s+"([^"]+)"/);
    const netMatch = pcb.substring(start, Math.min(start + 300)).match(/net_ref\s+"([^"]+)"/);
    const layerMatch = pcb.substring(start, Math.min(start + 300)).match(/(F\.Cu|B\.Cu|In\d+\.Cu)/);
    if (name) console.log(`  zone: "${name[1]}" net="${netMatch?.[1]||'?'}" layer="${layerMatch?.[1]||'?'}"`);
});

// Vias
const viaRegex = /\(via\s+(through|micro|blind_buried)\s+\(\s*start\s+([\d.-]+)\s+([\d.-]+)\)\s+\(size\s+([\d.]+)\)\s+\(drill\s+([\d.]+)\)\s+\(layers\s+\(([^)]+)\)\)/g;
const vias = [];
let vMatch;
while ((vMatch = viaRegex.exec(pcb)) !== null) {
    vias.push({ type: vMatch[1], x: parseFloat(vMatch[2]), y: parseFloat(vMatch[3]), size: parseFloat(vMatch[4]), drill: parseFloat(vMatch[5]), layers: vMatch[6] });
}
console.log(`\n=== VIAS: ${vias.length} ===`);
if (vias.length > 0 && vias.length <= 50) {
    vias.forEach((v, i) => console.log(`  ${i+1}: ${v.type} (${v.x},${v.y}) size=${v.size} drill=${v.drill} layers=[${v.layers}]`));
}

// No-connect
const ncCount = (pcb.match(/\(no_connect\)/g) || []).length;
console.log(`\n=== NO_CONNECT: ${ncCount} ===`);
