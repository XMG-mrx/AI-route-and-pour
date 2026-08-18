import { readFileSync } from 'fs';
const pcb = readFileSync('C:\\Users\\runxun.ma\\.openclaw\\workspace\\placement\\S23XP_Hyd_Boost.kicad_pcb', 'utf8');

// Let's look at raw structure around track/segment/zones
const lines = pcb.split('\n');

let foundSegment = false;
let foundZone = false;
let foundTrack = false;
let foundVia = false;

lines.forEach((line, i) => {
    if (line.includes('(segment') && !foundSegment) { foundSegment = true; console.log(`LINE ${i}: ${line.trim()}`); }
    if (line.includes('(track') && !foundTrack) { foundTrack = true; console.log(`LINE ${i}: ${line.trim()}`); }
    if (line.includes('(zone') && !foundZone) { foundZone = true; console.log(`LINE ${i}: ${line.trim()}`); }
    if (line.includes('(via ') && !foundVia) { foundVia = true; console.log(`LINE ${i}: ${line.trim()}`); }
    // Also check for pad connections / filled copper areas
    if (line.includes('(filled_solid_area') || line.includes('(gr_line')) {
        console.log(`LINE ${i}: ${line.trim().substring(0, 80)}`);
    }
});

if (!foundSegment) console.log('\nNo (segment found anywhere');
if (!foundTrack) console.log('No (track found anywhere');
if (!foundZone) console.log('No (zone found anywhere');
if (!foundVia) console.log('No (via found anywhere');

// Check what model U2 is on PCB
const u2Idx = pcb.indexOf('Reference", "U2"');
if (u2Idx >= 0) {
    const start = Math.max(0, u2Idx - 500);
    console.log('\n=== U2 CONTEXT ===');
    console.log(pcb.substring(start, u2Idx + 500).substring(0, 1000));
}

// Check if U1 exists  
const u1Idx = pcb.indexOf('Reference", "U1"');
if (u1Idx >= 0) {
    console.log('\n=== U1 FOUND ===');
} else {
    console.log('\n=== U1 NOT FOUND in PCB ===');
}

// Count total lines
console.log(`\nTotal PCB lines: ${lines.length}`);

// Look for any non-footprint entities 
for (let i = 0; i < lines.length; i++) {
    const l = lines[i].trim();
    if ((l.startsWith('(segment') || l.startsWith('(track ') || l.startsWith('(zone') || l.startsWith('(via ') || l.startsWith('(dimension') || l.startsWith('(edge_mod')) && !l.startsWith('//') {
        console.log(`Non-footprint entity at line ${i}: ${l.substring(0, 120)}`);
    }
}

// Check for zone by looking for net_ref pattern more broadly
if (pcb.includes('net_ref')) {
    console.log('\nFound net_ref somewhere');
    const nrMatches = [...pcb.matchAll(/net_ref/g)].map(m => m.index);
    console.log(`net_ref count: ${nrMatches.length} positions`);
    nrMatches.slice(0, 5).forEach(pos => {
        const ctxStart = Math.max(0, pos - 20);
        const ctxEnd = Math.min(pcb.length, pos + 80);
        console.log(`  @${pos}: "${pcb.substring(ctxStart, ctxEnd)}"`);
    });
}

// Check for layer names used outside zones/fp
const layerRefs = {};
[...pcb.matchAll(/\(layer\s+"([^"]+)"/g)].forEach(m => {
    layerRefs[m[1]] = (layerRefs[m[1]] || 0) + 1;
});
console.log('\nLayer references:', JSON.stringify(layerRefs));
