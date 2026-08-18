import { readFileSync } from 'fs';
const pcb = readFileSync('S23XP_Hyd_Boost.kicad_pcb', 'utf-8');

// Find all footprint blocks using regex approach - match entire block from (footprint to next (footprint or end
const fpBlocks = pcb.split(/\(footprint\s+"/);
const fps = [];

for (let i = 1; i < fpBlocks.length; i++) {
    const block = fpBlocks[i];
    // Get just enough: up to attr or pad keyword
    const content = block.substring(0, block.indexOf('(attr ') > 0 ? block.indexOf('(attr ') : block.indexOf('(pad ') || block.length);
    
    const ref = content.match(/"Reference"\s+"([^"]+)"/)?.[1];
    const val = content.match(/"Value"\s+"([^"]+)"/)?.[1];
    const desc = content.match(/"Description"\s+"([^"]+)"/)?.[1]?.substring(0,50);
    const pos = content.match(/\(at\s+([\d.-]+)\s+([\d.-]+)(?:\s+(\d+))?/);
    
    if (!ref) continue;
    fps.push({
        ref, 
        val: val || '?', 
        desc,
        x: parseFloat(pos?.[1])||0, 
        y: parseFloat(pos?.[2])||0, 
        rot: parseInt(pos?.[3]||'0'),
        fpName: fpBlocks[i].match(/^\w[^"]*"?/)?.[0]?.replace(/\s.*$/, '') || '?'
    });
}

console.log('=== COMPONENTS ===');
console.log(`Total: ${fps.length}`);
fps.forEach(f => {
    console.log(`${f.ref.padEnd(5)} ${f.val.substring(0,20).padEnd(20)} (${String(f.x).padStart(5)},${String(f.y).padStart(5)}) rot=${String(f.rot).padStart(3)} | ${f.desc?.substring(0,50) || '?'}`);
});

// Nets
console.log('\n=== NETS ===');
const netRegex = /\(net\s+(\d+)\s+"([^"]+)"\)/g;
const nets = {};
let nm;
while ((nm = netRegex.exec(pcb)) !== null) nets[nm[2]] = parseInt(nm[1]);
Object.entries(nets).sort((a,b)=>parseInt(a[1])-parseInt(b[1])).forEach(([n,id]) => console.log(`  ${id}: ${n}`));

// Routing status
console.log('\n=== ROUTING STATUS ===');
const routedNets = new Set();

// Segments
for (let si = 0; si < pcb.length; si++) {
    if (pcb.startsWith('(segment', si)) {
        const sec = pcb.substring(si, Math.min(si+800, pcb.length));
        const m = sec.match(/net_ref\s+"([^"]+)"/);
        if (m) routedNets.add(m[1]);
    } else continue;
}

// Vias  
for (let vi = 0; vi < pcb.length; vi++) {
    if (pcb.startsWith('(via ', vi)) {
        const rest = pcb.substring(vi+5).trimStart();
        if (['through','micro','blind_buried'].some(t=>rest.startsWith(t))) {
            const sec = pcb.substring(vi, Math.min(vi+800, pcb.length));
            const m = sec.match(/net_ref\s+"([^"]+)"/);
            if (m) routedNets.add(m[1]);
        }
    }
}

// Zones
for (let zi = 0; zi < pcb.length; zi++) {
    if (pcb.startsWith('(zone', zi)) {
        const sec = pcb.substring(zi, Math.min(zi+800, pcb.length));
        const m = sec.match(/net_ref\s+"([^"]+)"/);
        if (m) routedNets.add(m[1]);
    }
}

const unroutedNets = Object.keys(nets).filter(n => !routedNets.has(n));
console.log(`Routed: ${routedNets.size} | Unrouted: ${unroutedNets.length}`);
if (unroutedNets.length <= 50) {
    unroutedNets.sort();
    console.log(`Unrouted: ${unroutedNets.join(', ')}`);
}

// Board outline from Edge.Cuts segments
console.log('\n=== OUTLINE ===');
const edgePts = new Set();
for (let ei = 0; ei < pcb.length; ei++) {
    if (!pcb.startsWith('(segment', ei)) continue;
    const sec = pcb.substring(ei, Math.min(ei+600, pcb.length));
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
}
