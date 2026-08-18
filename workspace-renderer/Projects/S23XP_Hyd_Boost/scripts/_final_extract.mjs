import { readFileSync } from 'fs';
const pcb = readFileSync('S23XP_Hyd_Boost.kicad_pcb', 'utf-8');

console.log('=== ALL NETS (from pads) ===');
// Extract all (net "...") references from pads
const allNets = new Set();
for (const m of pcb.matchAll(/\(net\s+"([^"]+)"\)/g)) {
    allNets.add(m[1]);
}
console.log(`Unique nets: ${allNets.size}`);
[...allNets].sort().forEach(n => console.log(`  - ${n}`));

// --- Routing status ---
console.log('\n=== ROUTING STATUS ===');

// Segments with net_ref
const segNets = new Set();
let si = 0;
while ((si = pcb.indexOf('(segment', si)) !== -1) {
    const sec = pcb.substring(si, Math.min(si+800, pcb.length));
    // KiCad v10: might use (net_ref) inside segments
    const m1 = sec.match(/net_ref\s+"([^"]+)"/);
    if (m1) { segNets.add(m1[1]); }
    
    // Or it might not have explicit net_ref for short segments - check via layer context
    // Just collect all segment nets
    si++;
}

// Vias with net_ref
const viaNets = new Set();
let vi = 0;
while ((vi = pcb.indexOf('(via ', vi)) !== -1) {
    const rest = pcb.substring(vi+5).trimStart();
    if (!['through','micro','blind_buried'].some(t=>rest.startsWith(t))) { vi++; continue; }
    const sec = pcb.substring(vi, Math.min(vi+800, pcb.length));
    const m = sec.match(/net_ref\s+"([^"]+)"/);
    if (m) viaNets.add(m[1]);
    vi++;
}

// Zones
const zoneNets = new Set();
let zi = 0;
while ((zi = pcb.indexOf('(zone', zi)) !== -1) {
    const sec = pcb.substring(zi, Math.min(zi+1500, pcb.length));
    const m = sec.match(/net_ref\s+"([^"]+)"/);
    if (m) zoneNets.add(m[1]);
    zi++;
}

const routedNets = new Set([...segNets, ...viaNets, ...zoneNets]);
const unroutedNets = [...allNets].filter(n => !routedNets.has(n)).sort();

console.log(`Segments routeing: ${segNets.size} nets (${[...segNets].join(', ')})`);
console.log(`Vias routing: ${viaNets.size} nets`);
console.log(`Zones: ${zoneNets.size} nets`);
console.log(`Total routed: ${routedNets.size}`);
console.log(`Unrouted: ${unroutedNets.length} / ${allNets.size}`);
if (unroutedNets.length <= 60) {
    console.log(`Unrouted list:`);
    unroutedNets.forEach(n => console.log(`  ○ ${n}`));
} else {
    console.log(`First 30 unrouted: ${unroutedNets.slice(0,30).join(', ')}`);
}

// Also track which pads belong to routed vs unrouted nets
const padWithNet = {};
{
    // Parse each pad block more carefully
    let pi = 0;
    while ((pi = pcb.indexOf('(pad ', pi)) !== -1) {
        const endParens = 1;
        // Find closing )
        let depth = 1;
        let j = pi + 6;
        while (j < pcb.length && depth > 0) {
            if (pcb[j] === '(') depth++;
            if (pcb[j] === ')') depth--;
            j++;
        }
        const block = pcb.substring(pi, j);
        const nm = block.match(/\(net\s+"([^"]+)"\)/);
        if (nm) {
            const refMatch = pcb.substring(Math.max(0, pcb.lastIndexOf('\t(property "Reference"', pi - 1)), pi).match(/"Reference"\s+"([^"]+)"/);
        }
        pi++;
    }
}

// Simpler: just look at (track and (segment blocks 
console.log('\n=== TRACKS/SEGMENTS (first 20) ===');
let ti = 0;
let count = 0;
while ((ti = pcb.indexOf('(segment', ti)) !== -1 && count < 20) {
    const endJ = pcb.indexOf(')', ti) + 1;
    const block = pcb.substring(ti, Math.min(endJ + 200, pcb.length));
    const netM = block.match(/net_ref\s+"([^"]+)"/);
    const posM = block.match(/start\s+([\d.-]+)\s+([\d.-]+)/);
    const endM = block.match(/end\s+([\d.-]+)\s+([\d.-]+)/);
    const wM = block.match(/width\s+([\d.]+)/);
    const lM = block.match(/layer\s+"([^"]+)"/);
    if (posM && endM) {
        console.log(`seg: (${posM[1]},${posM[2]})→(${endM[1]},${endM[2]}) w=${wM?.[1]||'?'} ${lM?.[1]||'?'} net=${netM?.[1]||'?'}`);
        count++;
    }
    ti++;
}

let tci = 0, tc = 0;
while ((tci = pcb.indexOf('(track', tci)) !== -1 && tc < 10) {
    const block = pcb.substring(tci, tci+400);
    const netM = block.match(/net_ref\s+"([^"]+)"/);
    const m = block.match(/start\s+([\d.-]+)\s+([\d.-]+)/);
    const e = block.match(/end\s+([\d.-]+)\s+([\d.-]+)/);
    if (m && e) {
        console.log(`track: (${m[1]},${m[2]})→(${e[1]},${e[2]}) ${netM?.[1]||''}`);
        tc++;
    }
    tci++;
}

// Board outline
console.log('\n=== OUTLINE (from Edge.Cuts segments) ===');
const edgePts = new Set();
let ei = 0;
let ec = 0;
while ((ei = pcb.indexOf('(segment', ei)) !== -1 && ec < 50) {
    const sec = pcb.substring(ei, ei+600);
    if (sec.includes('layer "Edge.Cuts"')) {
        const sM = sec.match(/start\s+([\d.-]+)\s+([\d.-]+)/);
        const eM = sec.match(/end\s+([\d.-]+)\s+([\d.-]+)/);
        if (sM && eM) {
            edgePts.add(`${sM[1]},${sM[2]}`);
            edgePts.add(`${eM[1]},${eM[2]}`);
            console.log(`  Edge.Cuts: (${sM[1]},${sM[2]})→(${eM[1]},${eM[2]})`);
            ec++;
        }
    }
    ei++;
}
if (edgePts.size > 0) {
    const pts = [...edgePts].map(p => { const [x,y]=p.split(',').map(Number); return {x,y}; });
    const xs = pts.map(p=>p.x), ys = pts.map(p=>p.y);
    console.log(`Board size: ${(Math.max(...xs)-Math.min(...xs)).toFixed(1)} x ${(Math.max(...ys)-Math.min(...ys)).toFixed(1)} mm`);
}

// Layer info
const copperM = pcb.match(/copper_layer_layers\s+\(([^)]+)\)/);
console.log(`\nCopper layers: ${copperM?.[1]}`);
console.log(`Stackup: 4-layer (F.Cu, In1.GND, In2.PWR, B.Cu)`);
