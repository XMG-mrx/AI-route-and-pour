import { readFileSync } from 'fs';
const pcb = readFileSync('S23XP_Hyd_Boost.kicad_pcb', 'utf-8');

console.log('=== BOARD INFO ===');
const thicknessM = pcb.match(/thickness\s+(1\.6)/);
console.log(`Thickness: ${thicknessM?.[1]}`);

// Footprints using line-by-line tracking (KiCad v10 nested format)
console.log('\n=== COMPONENTS ===');
const lines = pcb.split('\n');
let inFp = false, cur = null;
const fps = [];

for (let i = 0; i < lines.length; i++) {
    const l = lines[i].trim();
    
    // Detect footprint start
    if (!inFp && /footprint\s+"[^"]+/.test(l)) {
        const m = l.match(/\(footprint\s+"([^"]+)"/);
        if (m) {
            cur = { fp: m[1], ref: '', val: '', x: 0, y: 0, rot: 0, layer: '' };
            inFp = true;
        }
        continue;
    }
    
    if (inFp && cur) {
        const rm = l.match(/"Reference"\s+"([^"]+)"/);
        if (rm) cur.ref = rm[1];
        
        const vm = l.match(/"Value"\s+"([^"]+)"/);
        if (vm) cur.val = vm[1];
        
        const am = l.match(/\(at\s+([\d.-]+)\s+([\d.-]+)(?:\s+(\d+))?/);
        if (am) { cur.x = parseFloat(am[1]); cur.y = parseFloat(am[2]); cur.rot = parseInt(am[3]||'0'); }
        
        const lm = l.match(/\(layer\s+"([^"]+)"/);
        if (lm) cur.layer = lm[1];
        
        const dm = l.match(/"Description"\s+"([^"]+)"/);
        if (dm) cur.desc = dm[1];
        
        // Check for end of footprint block - look for attr keyword
        if (l.includes('(attr') && cur.ref) {
            fps.push(cur);
            inFp = false;
            cur = null;
            continue;
        }
    }
}
// Handle last one
if (inFp && cur?.ref) fps.push(cur);

console.log(`Found: ${fps.length} footprints`);
for (const f of fps) {
    const fpShort = f.fp.split(':').pop().substring(0, 25).padEnd(28);
    console.log(`${f.ref.padEnd(6)} ${f.val.padEnd(25)} | ${fpShort} | (${String(f.x).padStart(6)}, ${String(f.y).padStart(6)}) rot=${String(f.rot).padStart(3)} ${f.layer}${f.desc ? ` [${f.desc.substring(0,40)}]` : ''}`);
}

// Group by reference prefix
console.log('\n--- By Reference Prefix ---');
const groups = {};
for (const f of fps) {
    const prefix = f.ref.replace(/[0-9]+$/, '');
    if (!groups[prefix]) groups[prefix] = [];
    groups[prefix].push(f);
}
Object.entries(groups).sort((a,b) => a[0].localeCompare(b[0])).forEach(([prefix, items]) => {
    if (items.length > 1) {
        console.log(`${prefix}: refs=[${items.map(i=>i.ref).join(',')}] vals=[${items.map(i=>i.val).join(',').substring(0,60)}]`);
    }
});

// Nets
console.log('\n=== NETS ===');
const netRegex = /\(net\s+(\d+)\s+"([^"]+)"\)/g;
const nets = {};
let nm;
while ((nm = netRegex.exec(pcb)) !== null) nets[nm[2]] = parseInt(nm[1]);
Object.entries(nets).sort((a,b)=>parseInt(a[1])-parseInt(b[1])).forEach(([name,id]) => console.log(`  ${id}: ${name}`));

// Routing status  
console.log('\n=== ROUTING STATUS ===');

// Segments
const segNetRefs = new Set();
let sIdx = 0;
while ((sIdx = pcb.indexOf('(segment', sIdx)) !== -1) {
    const section = pcb.substring(sIdx, Math.min(sIdx + 800, pcb.length));
    const m = section.match(/net_ref\s+"([^"]+)"/);
    if (m) segNetRefs.add(m[1]);
    sIdx++;
}

// Vias  
const viaNetRefs = new Set();
let vIdx = 0;
while ((vIdx = pcb.indexOf('(via ', vIdx)) !== -1) {
    if (pcb.startsWith('(via through', vIdx) || pcb.startsWith('(via micro', vIdx) || pcb.startsWith('(via blind_buried', vIdx)) {
        const section = pcb.substring(vIdx, Math.min(vIdx + 800, pcb.length));
        const m = section.match(/net_ref\s+"([^"]+)"/);
        if (m) viaNetRefs.add(m[1]);
    }
    vIdx += 6;
}

// Zones
const zoneNetRefs = new Set();
let zIdx = 0;
while ((zIdx = pcb.indexOf('(zone', zIdx)) !== -1) {
    const section = pcb.substring(zIdx, Math.min(zIdx + 800, pcb.length));
    const m = section.match(/net_ref\s+"([^"]+)"/);
    if (m) zoneNetRefs.add(m[1]);
    zIdx += 6;
}

const routedNets = new Set([...segNetRefs, ...viaNetRefs, ...zoneNetRefs]);
const unroutedNets = Object.keys(nets).filter(n => !routedNets.has(n));

console.log(`Segments routing: ${segNetRefs.size} nets`);
console.log(`Vias routing: ${viaNetRefs.size} nets`);
console.log(`Zones: ${zoneNetRefs.size} nets`);
console.log(`Total routed: ${routedNets.size}`);
console.log(`Unrouted: ${unroutedNets.length}`);
if (unroutedNets.length <= 50) {
    console.log(`Unrouted list: ${unroutedNets.join(', ')}`);
}

// Board outline from Edge.Cuts segments
console.log('\n=== OUTLINE ===');
let oIdx = 0;
const edgeSegs = [];
while ((oIdx = pcb.indexOf('(segment', oIdx)) !== -1) {
    const section = pcb.substring(oIdx, Math.min(oIdx + 600, pcb.length));
    if (section.includes('layer "Edge.Cuts"')) {
        const posM = section.match(/start\s+([\d.-]+)\s+([\d.-]+)/);
        const endM = section.match(/end\s+([\d.-]+)\s+([\d.-]+)/);
        if (posM && endM) {
            edgeSegs.push({x1:+posM[1],y1:+posM[2],x2:+endM[1],y2:+endM[2]});
        }
    }
    oIdx++;
}
if (edgeSegs.length > 0) {
    const allX = edgeSegs.flatMap(s=>[s.x1,s.x2]), allY = edgeSegs.flatMap(s=>[s.y1,s.y2]);
    console.log(`Size: ${(Math.max(...allX)-Math.min(...allX)).toFixed(1)} x ${(Math.max(...allY)-Math.min(...allY)).toFixed(1)} mm`);
}
