import { readFileSync } from 'fs';
const pcb = readFileSync('S23XP_Hyd_Boost.kicad_pcb', 'utf-8');

// Split by top-level parenthesized blocks using depth tracking
function parseTopLevelBlocks(text) {
    const blocks = [];
    let i = 0;
    while (i < text.length) {
        if (text[i] === '(') {
            // Find matching closing paren at depth 0
            const start = i;
            let depth = 0;
            while (i < text.length) {
                if (text[i] === '(') depth++;
                if (text[i] === ')') {
                    depth--;
                    if (depth === 0) {
                        blocks.push({ header: text.substring(start, i+1), endPos: i+1 });
                        break;
                    }
                }
                i++;
            }
        }
        i++;
    }
    return blocks;
}

const blocks = parseTopLevelBlocks(pcb);
console.log(`Total top-level blocks: ${blocks.length}`);

// Categorize blocks
const footprints = [], zones = [], segments = [], vias = [], tracks = [], pads = [];
const netDefs = {}, layerDef = {};

for (const b of blocks) {
    const h = b.header;
    if (h.includes('(footprint')) footprints.push(b);
    else if (h.includes('(zone')) zones.push(b);
    else if (h.includes('(segment')) segments.push(b);
    else if (h.includes('(via ')) vias.push(b);
    else if (h.includes('(track')) tracks.push(b);
    else if (h.includes('(pad')) pads.push(b);
    
    // Net definitions
    const nm = h.match(/\(net\s+(\d+)\s+"([^"]+)"/);
    if (nm) netDefs[nm[1]] = nm[2];
    
    // Layer defs
    const lm = h.match(/kicad_text\s+"([^"]*)"\s*\n[^)]*Layer\s+\(\s*"([^"]*)"/);
    if (lm) layerDef[lm[1].trim()] = lm[2];
}

console.log(`Footprints: ${footprints.length}, Zones: ${zones.length}, Segments: ${segments.length}, Vias: ${vias.length}, Tracks: ${tracks.length}`);

// Extract footprint info
console.log('\n=== COMPONENTS ===');
for (const fp of footprints) {
    const refM = fp.header.match(/"Reference"\s+"([^"]+)"/);
    const valM = fp.header.match(/"Value"\s+"([^"]+)"/);
    const fpM = fp.header.match(/\(footprint "([^"]+)"/);
    const posM = fp.header.match(/\(at\s+([\d.-]+)\s+([\d.-]+)(?:\s+(\d+))?\)/);
    const layM = fp.header.match(/\(layer\s+"([^"]+)"/);
    
    if (!refM?.[1]) continue;
    
    // Get description
    const descM = fp.header.match(/"Description"\s+"([^"]+)"/);
    
    console.log(`${refM[1].padEnd(6)} ${valM?.[1]?.padEnd(30)||'?'.padEnd(30)} | ${fpM?.[1].split(':').pop().substring(0,25).padEnd(30)} | (${posM?.[1]?.toFixed(1)||'?'}, ${posM?.[2]?.toFixed(1)||'?'}) rot=${posM?.[3]||0} ${layM?.[1]||'F.Cu'}${descM ? ` [${descM[1]}]` : ''}`);
}

// Board dimensions from outline
console.log('\n=== BOARD OUTLINE ===');
const outlineBlock = footprints[0]?.header; // Not reliable
// Search specifically for outline
for (const b of blocks) {
    if (b.header.includes('(outline')) {
        const pts = [...b.header.matchAll(/xy\s+([\d.-]+)\s+([\d.-]+)/g)];
        if (pts.length > 0) {
            const xs = pts.map(p => parseFloat(p[1])), ys = pts.map(p => parseFloat(p[2]));
            const w = Math.max(...xs) - Math.min(...xs);
            const h = Math.max(...ys) - Math.min(...ys);
            console.log(`Size: ${w.toFixed(1)}mm x ${h.toFixed(1)}mm`);
            break;
        }
    }
}

// Thickness & layers
const thickness = pcb.match(/thickness\s+(\S+)/)?.[1];
const layersLine = pcb.match(/copper_layer_layers\s+\(([^)]+)\)/);
console.log(`Thickness: ${thickness}`);
console.log(`Layers: ${layersLine?.[1]}`);

// Routing analysis
console.log('\n=== ROUTING STATUS ===');
const routedNets = new Set();
const segNetRefs = new Set(segments.map(s => {
    const m = s.header.match(/net_ref\s+"([^"]+)"/);
    return m?.[1];
}).filter(Boolean));
const viaNetRefs = new Set(vias.map(v => {
    const m = v.header.match(/net_ref\s+"([^"]+)"/);
    return m?.[1];
}).filter(Boolean));
const zoneNetRefs = new Set(zones.map(z => {
    const m = z.header.match(/net_ref\s+"([^"]+)"/);
    return m?.[1];
}).filter(Boolean));
routedNets.add(...segNetRefs, ...viaNetRefs, ...zoneNetRefs);

const unroutedNets = Object.values(netDefs).filter(n => !routedNets.has(n));
console.log(`Routed nets: ${routedNets.size}`);
console.log(`Unrouted nets: ${unroutedNets.length}`);
if (unroutedNets.length <= 40) {
    console.log(`Unrouted: ${unroutedNets.join(', ')}`);
} else {
    console.log(`Unrouted (${unroutedNets.length}): ${unroutedNets.slice(0,20).join(', ')}`);
}

// Net classes summary
console.log('\n=== NET CLASSIFICATION ===');
Object.entries(netDefs).sort((a,b)=>parseInt(a[0])-parseInt(b[0])).forEach(([id,name])=>{
    const routed = routedNets.has(name);
    const gnd = name.toUpperCase() === 'GND';
    const inductor = ['LX','SW','D+'].some(k => name.includes(k));
    const status = routed ? '✓ RUTED' : '○ UNROUTED';
    const tag = gnd ? '[GND]' : inductor ? '[POWER]' : '';
    console.log(`  ${id.padStart(2)} ${status.padEnd(9)} ${tag.padEnd(10)} ${name}`);
});
