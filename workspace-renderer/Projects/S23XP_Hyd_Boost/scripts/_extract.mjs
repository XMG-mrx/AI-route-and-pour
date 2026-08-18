import { readFileSync } from 'fs';
const pcb = readFileSync('S23XP_Hyd_Boost.kicad_pcb', 'utf-8');
const lines = pcb.split('\n');

// --- Basic Stats ---
console.log('=== BASIC STATS ===');
const thickness = pcb.match(/thickness\s+(\S+)/)?.[1];
const layers = pcb.match(/copper_layer_layers\s+\(([^)]+)\)/)?.[1] || '?';
const trackCount = (pcb.match(/\(track/g) || []).length;
const segmentCount = (pcb.match(/\(segment/g) || []).length;
const zoneCount = pcb.split('(zone').length - 1;
let viaCount = 0;
for (let i = 0; i < pcb.length; i++) {
    if (pcb.substring(i, i+5) === '(via ') {
        const rest = pcb.substring(i).match(/^\(via\s+(through|micro|blind_buried)\s/);
        if (rest && ['through','micro','blind_buried'].includes(rest[1])) viaCount++;
    }
}
console.log(`Thickness: ${thickness}`);
console.log(`Layers: ${layers}`);
console.log(`Tracks: ${trackCount}, Segments: ${segmentCount}, Zones: ${zoneCount}, Vias: ${viaCount}`);

// --- Board Outline ---
console.log('\n=== BOARD OUTLINE ===');
const outlineMatch = pcb.match(/\(outline\s+\(([\s\S]*?)\n\t\)/);
if (outlineMatch) {
    const pts = [...outlineMatch[1].matchAll(/xy\s+([\d.-]+)\s+([\d.-]+)/g)];
    const xs = pts.map(p => parseFloat(p[1])), ys = pts.map(p => parseFloat(p[2]));
    console.log(`Size: ${(Math.max(...xs)-Math.min(...xs)).toFixed(1)} x ${(Math.max(...ys)-Math.min(...ys)).toFixed(1)} mm`);
}

// --- Footprints ---
console.log('\n=== COMPONENTS ===');
const fps = [];
for (let i = 0; i < lines.length; i++) {
    if (!lines[i].includes('(footprint')) continue;
    const fpName = lines[i].match(/footprint "([^"]+)"/)?.[1];
    if (!fpName) continue;
    
    let ref = null, val = null, pos = null, rot = null, layer = null, attr = null;
    for (let j = i + 1; j < Math.min(i + 40, lines.length); j++) {
        const l = lines[j];
        
        const rm = l.match(/"Reference"\s+"([^"]+)"/);
        if (rm) ref = rm[1];
        
        const vm = l.match(/"Value"\s+"([^"]+)"/);
        if (vm) val = vm[1];
        
        const pm = l.match(/\(at\s+([\d.-]+)\s+([\d.-]+)(?:\s+(\d+))?\)/);
        if (pm) { pos = {x: parseFloat(pm[1]), y: parseFloat(pm[2])}; rot = pm[3] || 0; }
        
        const lm = l.match(/\(layer\s+"([^"]+)"/);
        if (lm && !layer) layer = lm[1];
        
        const am = l.match(/\(attr\s+([^\)]*)\)/);
        if (am) attr = am[1];
        
        // End of footprint block when we hit next top-level item or depth closes
        if (ref && val && (l.includes('(module') || l.includes('(pad ') || l.includes('(fp_text'))) {
            // keep reading until we find closing paren at depth 0... just break after gathering what we can
        }
        // Stop when we see another (footprint), (module), or (pad) at start
        if (j > i + 3 && /^[\t ]*\(footprint|^[\t ]*\(module|^[\t ]*\)$/.test(l.trim())) break;
        if (j > i + 3 && l.startsWith('(fp_text') || l.startsWith('(fp_line') || l.startsWith('(pad ')) continue;
        if (j > i + 3 && l.trim() === '' && ref && val) break;
    }
    if (ref) {
        fps.push({ ref, val: val||'?', fp: fpName, pos, rot: rot||0, layer: layer||'?'});
    }
}
fps.forEach(f => {
    const fpShort = f.fp.split(':').pop();
    const posStr = f.pos ? `(${f.pos.x.toFixed(1)}, ${f.pos.y.toFixed(1)})` : '(unknown)';
    console.log(`${f.ref.padEnd(6)} ${f.val.padEnd(25)} ${fpShort.padEnd(30)} ${posStr.padEnd(20)} rot=${String(f.rot).padEnd(4)} ${f.layer}`);
});

// --- Nets ---
console.log('\n=== NETS ===');
const netRegex = /\(net\s+(\d+)\s+"([^"]+)"\)/g;
const nets = {};
let nm;
while ((nm = netRegex.exec(pcb)) !== null) {
    nets[nm[2]] = parseInt(nm[1]);
}
Object.entries(nets).sort((a,b)=>a[1]-b[1]).forEach(([name, id]) => console.log(`  ${id}: ${name}`));

// --- Routing Status ---
console.log('\n=== ROUTING STATUS ===');
const zonedNets = new Set();
const segNets = new Set();
const viaNets = new Set();

let depth = 0;
let currentSectionType = '';
let currentNetRef = null;

for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    
    if (line.includes('(net_ref')) {
        const m = line.match(/net_ref\s+"([^"]+)"/);
        if (m) currentNetRef = m[1];
    }
    
    if (line.includes('(zone') && !currentSectionType) {
        currentSectionType = 'zone';
    }
    if (line.includes('(segment') || line.includes('(track')) {
        currentSectionType = 'routing';
    }
    if (line.includes('(via ') && currentSectionType === '') {
        const vtype = line.match(/^\(via\s+(through|micro|blind_buried)/);
        if (vtype) {
            currentSectionType = 'via';
        }
    }
    
    if (currentNetRef && currentSectionType === 'zone') zonedNets.add(currentNetRef);
    if (currentNetRef && currentSectionType === 'routing') segNets.add(currentNetRef);
    if (currentNetRef && currentSectionType === 'via') viaNets.add(currentNetRef);
    
    // Reset section tracking
    if (line.includes(')') && !line.includes('(')) {
        // Simple heuristic: when we hit a line that's just ) it resets
    }
    if (/^[\t ]*\)$/.test(line.trim()) && currentSectionType) {
        currentSectionType = '';
        currentNetRef = null;
    }
    if (line.includes('(footprint')) {
        currentSectionType = '';
        currentNetRef = null;
    }
}

// Simpler approach: scan zones, segments, vias directly with regex
console.log('\n(Simpler routing detection...)');
const allZoneNets = new Set();
for (const zm of pcb.matchAll(/\(zone\s+[\s\S]{0,300}?net_ref\s+"([^"]+)"/g)) {
    allZoneNets.add(zm[1]);
}
const allSegNets = new Set();
for (const sm of pcb.matchAll(/\(segment\s+[\s\S]{0,300}?net_ref\s+"([^"]+)"/g)) {
    allSegNets.add(sm[1]);
}
const allViaNets = new Set();
for (const vm of pcb.matchAll(/\(via\s+(through|micro|blind_buried)\s[\s\S]{0,300}?net_ref\s+"([^"]+)"/g)) {
    allViaNets.add(vm[2]);
}

const routedNets = new Set([...allZoneNets, ...allSegNets, ...allViaNets]);
const unroutedNets = Object.keys(nets).filter(n => !routedNets.has(n));

console.log(`Routed: ${routedNets.size} | Unrouted: ${unroutedNets.length}`);
if (unroutedNets.length <= 30) {
    console.log(`Unrouted: ${unroutedNets.join(', ')}`);
} else {
    console.log(`Unrouted (${unroutedNets.length}): ${unroutedNets.slice(0,15).join(', ')}...`);
}

// Classify by power domain
console.log('\n=== POWER DOMAIN SUMMARY ===');
const gndNets = Object.keys(nets).filter(n => n.toUpperCase().includes('GND'));
const pwrNets = Object.keys(nets).filter(n => !n.includes('GND') && n !== 'NONE');
console.log(`GND nets: ${gndNets.join(', ')}`);
console.log(`Power nets: ${pwrNets.join(', ')}`);
