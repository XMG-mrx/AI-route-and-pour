import { readFileSync } from 'fs';
const pcb = readFileSync('C:\\Users\\runxun.ma\\.openclaw\\workspace\\placement\\S23XP_Hyd_Boost.kicad_pcb', 'utf8');

// Extract footprint blocks by finding all "(at " positions within (footprint) blocks
// Each footprint: (footprint "..." ... (at X Y [ROT]) ... (property "Reference" "REF") (property "Value" "VAL") ... )
const fpBlocks = [];
let idx = 0;
while ((idx = pcb.indexOf('(footprint', idx)) !== -1) {
    // Find end of this block by counting parens
    let depth = 0;
    let start = idx;
    let end = idx;
    for (let i = idx; i < pcb.length; i++) {
        if (pcb[i] === '(') depth++;
        if (pcb[i] === ')') {
            depth--;
            if (depth <= 0) {
                end = i + 1;
                break;
            }
        }
    }
    const block = pcb.substring(start, end);
    
    // Extract reference, value, description, at position
    const refM = block.match(/property "Reference"\s+"([^"]+)"/);
    const valM = block.match(/property "Value"\s+"([^"]+)"/);
    const descM = block.match(/property "Description"\s+"([^"]*)"/);
    const atM = block.match(/\(at\s+([\d.-]+)\s+([\d.-]+)(?:\s+(\d+))?/);
    const fpNameM = block.match(/\(footprint "([^"]+)"/);
    const layerM = block.match(/layer\s+"([^"]+)"/);
    const attrM = block.match(/attr\s+\((\w+)\)/);
    
    if (refM) {
        fpBlocks.push({
            fp: fpNameM?.[1] || '?',
            ref: refM[1],
            val: valM?.[1] || '?',
            desc: descM ? descM[1].substring(0, 80) : '',
            x: atM ? parseFloat(atM[1]) : NaN,
            y: atM ? parseFloat(atM[2]) : NaN,
            rot: atM && atM[3] ? parseInt(atM[3]) : 0,
            layer: layerM?.[1] || '?',
            attr: attrM?.[1] || '?'
        });
    }
    idx = end;
}

console.log(`=== FOOTPRINTS: ${fpBlocks.length} ===`);
fpBlocks.forEach(f => {
    console.log(`${f.ref.padEnd(4)} | ${f.val.padEnd(25)} | pos=(${String(f.x).padStart(6)},${String(f.y).padStart(6)}) rot=${String(f.rot).padStart(3)}° | ${f.attr} | ${f.layer}`);
    if (f.desc && !f.desc.includes('Description')) console.log(`     ${f.desc}`);
});

// Now extract tracks
const trackRegex = /\(segment\s+\(\s*start\s+([\d.-]+)\s+([\d.-]+)\)\s*end\s+([\d.-]+)\s+([\d.-]+)\)\s+\(width\s+([\d.]+)\)\s+\(layer\s+"([^"]+)"\)/g;
let tMatch;
const tracks = [];
while ((tMatch = trackRegex.exec(pcb)) !== null) {
    tracks.push({
        x1: parseFloat(tMatch[1]), y1: parseFloat(tMatch[2]),
        x2: parseFloat(tMatch[3]), y2: parseFloat(tMatch[4]),
        w: parseFloat(tMatch[5]), layer: tMatch[6]
    });
}
console.log(`\n=== TRACKS: ${tracks.length} segments ===`);
if (tracks.length > 0) {
    tracks.slice(0, 30).forEach((t, i) => {
        console.log(`${i+1}: (${t.x1},${t.y1})->(${t.x2},${t.y2}) w=${t.w} ${t.layer}`);
    });
    if (tracks.length > 30) console.log(`... and ${tracks.length-30} more`);
}

// Zones
let zCount = 0;
let zIndex = 0;
while ((zIndex = pcb.indexOf('(zone', zIndex)) !== -1) {
    zCount++;
    zIndex += 6;
}
console.log(`\n=== ZONES: ${zCount} ===`);
// Extract zone details
let zi = 0;
while ((zi = pcb.indexOf('(zone', zi)) !== -1) {
    let depth = 0;
    let s = zi;
    for (let i = zi; i < pcb.length; i++) {
        if (pcb[i] === '(') depth++;
        if (pcb[i] === ')') { depth--; if (depth <= 0) break; }
    }
    const zoneBlock = pcb.substring(zi, i+1);
    const nameM = zoneBlock.match(/name\s+"([^"]+)"/);
    const netM = zoneBlock.match(/net_ref\s+"([^"]+)"/);
    const layM = zoneBlock.match(/\(layer\s+"([^"]+)"/);
    console.log(`  zone: "${nameM?.[1]||'?'}" net="${netM?.[1]||'?'}" layer="${layM?.[1]||'?'}"`);
    zi = i + 1;
}

// Vias
const viaRegex = /\(via\s+(through|micro|blind_buried)\s+\(\s*start\s+([\d.-]+)\s+([\d.-]+)\)\s+\(size\s+([\d.]+)\)\s+\(drill\s+([\d.]+)\)\s+\(layers\s+\(([^)]+)\)\)/g;
let vMatch2;
const vias = [];
while ((vMatch2 = viaRegex.exec(pcb)) !== null) {
    vias.push({ type: vMatch2[1], x: parseFloat(vMatch2[2]), y: parseFloat(vMatch2[3]), size: parseFloat(vMatch2[4]), drill: parseFloat(vMatch2[5]), layers: vMatch2[6] });
}
console.log(`\n=== VIAS: ${vias.length} ===`);
if (vias.length > 0) {
    vias.slice(0, 20).forEach((v, i) => {
        console.log(`${i+1}: ${v.type} (${v.x},${v.y}) size=${v.size} drill=${v.drill} [${v.layers}]`);
    });
}

// No-connect / unconnected
const ncCount = (pcb.match(/\(no_connect\)/g) || []).length;
const ucCount = (pcb.match(/\(unconnected\)/g) || []).length;
console.log(`\n=== NO_CONNECT: ${ncCount} | UNCONNECTED: ${ucCount} ===`);

// Board outline dimension
const dimMatches = pcb.match(/\(dimension[^)]*\)\s+\(text\s+"([^"]+)"\)/g);
console.log(`\n=== DIMENSIONS: ${dimMatches?.length || 0} ===`);
if (dimMatches) dimMatches.forEach(d => console.log(`  ${d.substring(0, 100)}`));
