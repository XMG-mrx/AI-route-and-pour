import { readFileSync } from 'fs';
const pcb = readFileSync('S23XP_Hyd_Boost.kicad_pcb', 'utf-8');
const lines = pcb.split('\n');

// --- Footprints ---
console.log('=== COMPONENTS ===');
const fps = [];
let i = 0;
while (i < lines.length) {
    if (!lines[i].includes('(footprint ')) { i++; continue; }
    
    const fpName = lines[i].match(/\(footprint\s+"([^"]+)"/)?.[1];
    if (!fpName) { i++; continue; }
    
    // Collect all property/at values in the block until next (footprint or end
    let ref='', val='', desc='', layer='F.Cu', x=0, y=0, rot=0;
    let j = i + 1;
    
    while (j < Math.min(i+60, lines.length)) {
        const l = lines[j].trim();
        
        const rm = l.match(/"Reference"\s+"([^"]+)"/);
        if (rm) ref = rm[1];
        
        const vm = l.match(/"Value"\s+"([^"]+)"/);
        if (vm && !val) val = vm[1];
        
        const dm = l.match(/"Description"\s+"([^"]+)"/);
        if (dm && !desc) desc = dm[1];
        
        const am = l.match(/\(at\s+([\d.-]+)\s+([\d.-]+)(?:\s+(\d+))?/);
        if (am) { x = parseFloat(am[1]); y = parseFloat(am[2]); rot = parseInt(am[3]||'0'); }
        
        const lm = l.match(/\(layer\s+"([^"]+)"/);
        if (lm && !layer) layer = lm[1];
        
        if (l.includes('(attr ') || l.trim().includes('(pad ')) break;
        j++;
    }
    
    if (ref) fps.push({ ref, val, fp: fpName, x, y, rot, layer, desc });
    i = j + 1;
}

for (const f of fps) {
    console.log(`${f.ref.padEnd(5)} ${f.val.substring(0,25).padEnd(25)} (${f.x.toFixed(1)},${f.y.toFixed(1)}) rot=${f.rot} | ${f.fp.split(':').pop().substring(0,22).padEnd(24)} | ${f.layer}${f.desc ? ` [${f.desc.substring(0,45)}]` : ''}`);
}

// Group by prefix
console.log('\n--- By Reference Prefix ---');
const groups = {};
fps.forEach(f => {
    const p = f.ref.replace(/[0-9]+$/,'');
    if (!groups[p]) groups[p] = [];
    groups[p].push(f);
});
Object.entries(groups).sort((a,b)=>a[0].localeCompare(b[0])).forEach(([p,is]) => {
    const refs = is.map(x=>x.ref).join(',');
    const vals = [...new Set(is.map(x=>x.val))];
    if (is.length > 1) console.log(`  ${p}: refs=[${refs}] vals=[${vals.join(',')}] count=${is.length}`);
});

// --- Nets ---
console.log('\n=== NETS ===');
const netRegex = /\(net\s+(\d+)\s+"([^"]+)"\)/g;
const nets = {};
let nm;
while ((nm = netRegex.exec(pcb)) !== null) nets[nm[2]] = parseInt(nm[1]);
Object.entries(nets).sort((a,b)=>parseInt(a[1])-parseInt(b[1])).forEach(([n,id]) => console.log(`  ${id}: ${n}`));

// --- Routing status ---
console.log('\n=== ROUTING STATUS ===');
const routedNets = new Set();

// Scan segments
for (let si = 0; si < pcb.length; si++) {
    if (!pcb.startsWith('(segment', si)) continue;
    const sec = pcb.substring(si, si+700);
    const m = sec.match(/net_ref\s+"([^"]+)"/);
    if (m) routedNets.add(m[1]);
}

// Scan vias
for (let vi = 0; vi < pcb.length; vi++) {
    if (!pcb.startsWith('(via ', vi)) continue;
    const rest = pcb.substring(vi+5).trimStart();
    if (!['through','micro','blind_buried'].some(t=>rest.startsWith(t))) continue;
    const sec = pcb.substring(vi, vi+800);
    const m = sec.match(/net_ref\s+"([^"]+)"/);
    if (m) routedNets.add(m[1]);
}

// Scan zones
for (let zi = 0; zi < pcb.length; zi++) {
    if (!pcb.startsWith('(zone', zi)) continue;
    const sec = pcb.substring(zi, zi+800);
    const m = sec.match(/net_ref\s+"([^"]+)"/);
    if (m) routedNets.add(m[1]);
}

const unroutedNets = Object.keys(nets).filter(n => !routedNets.has(n));
console.log(`Routed: ${routedNets.size} | Unrouted: ${unroutedNets.length}`);
if (unroutedNets.length <= 50) {
    unroutedNets.sort();
    console.log(`Unrouted: ${unroutedNets.join(', ')}`);
}

// Board outline
console.log('\n=== OUTLINE ===');
let oi = 0;
const edgePts = new Set();
while ((oi = pcb.indexOf('(segment', oi)) !== -1) {
    const sec = pcb.substring(oi, oi+600);
    if (sec.includes('layer "Edge.Cuts"')) {
        const sM = sec.match(/start\s+([\d.-]+)\s+([\d.-]+)/);
        const eM = sec.match(/end\s+([\d.-]+)\s+([\d.-]+)/);
        if (sM && eM) {
            edgePts.add(`${sM[1]},${sM[2]}`);
            edgePts.add(`${eM[1]},${eM[2]}`);
        }
    }
}
if (edgePts.size > 0) {
    const pts = [...edgePts].map(p => { const [x,y]=p.split(',').map(Number); return {x,y}; });
    const xs = pts.map(p=>p.x), ys = pts.map(p=>p.y);
    console.log(`Size: ${(Math.max(...xs)-Math.min(...xs)).toFixed(1)} x ${(Math.max(...ys)-Math.min(...ys)).toFixed(1)} mm`);
    console.log(`Origin offset: (${Math.min(...xs).toFixed(1)}, ${Math.min(...ys).toFixed(1)})`);
}

// Layer info
const copperMatch = pcb.match(/copper_layer_layers\s+\(([^)]+)\)/);
console.log(`\nCopper layers: ${copperMatch?.[1]}`);
