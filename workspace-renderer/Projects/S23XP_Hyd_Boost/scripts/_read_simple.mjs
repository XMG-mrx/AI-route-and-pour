import { readFileSync } from 'fs';
const pcb = readFileSync('C:\\Users\\runxun.ma\\.openclaw\\workspace\\placement\\S23XP_Hyd_Boost.kicad_pcb', 'utf8');

// Simple line-by-line approach
const lines = pcb.split('\n');

let footprints = [];
let inFootprint = false;
let currentFp = null;

lines.forEach((line, idx) => {
    if (line.match(/\(footprint "([^"]+)"/)) {
        const m = line.match(/\(footprint "([^"]+)" (.*)/);
        if (m) {
            currentFp = { fp: m[1], name: m[2] };
            inFootprint = true;
        }
    } else if (inFootprint && line.includes('(at ') && !currentFp?.pos) {
        const atMatch = line.match(/(\d+\.\d+)\s+(\d+\.\d+)/);
        if (atMatch) {
            // Check if there's rotation
            const parts = line.trim().split(/\s+/);
            currentFp.pos = { x: parseFloat(atMatch[1]), y: parseFloat(atMatch[2]) };
        }
    } else if (inFootprint && line.includes('property "Reference"')) {
        const refMatch = line.match(/"([^"]+)"/);
        if (refMatch && !currentFp.ref) currentFp.ref = refMatch[1];
    } else if (inFootprint && line.includes('property "Value"') && !currentFp.val) {
        const valMatch = line.match(/"([^"]+)"/);
        if (valMatch) currentFp.val = valMatch[1];
    } else if (inFootprint && line.includes('property "Description"') && !currentFp.desc) {
        const descMatch = line.match(/"([^"]+)"/);
        if (descMatch) currentFp.desc = descMatch[1];
    } else if (inFootprint && line.includes('(attr ')) {
        // Check for layer info
        if (line.includes('smd')) currentFp.attr = 'smd';
        if (line.includes('through_hole')) currentFp.attr = 'tht';
    }
});

// Re-do with better tracking using indexOf-based parsing
footprints = [];
let fpStart = 0;
let depth = 0;
let started = false;

for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    if (!started && line.includes('(footprint')) {
        started = true;
        depth = 0;
        currentFp = {};
    }
    if (started) {
        // Count parens
        for (const ch of line) {
            if (ch === '(') depth++;
            if (ch === ')') depth--;
        }
        
        if (line.includes('(footprint')) {
            const m = line.match(/"([^"]+)"/);
            if (m) currentFp.fp = m[1];
        }
        if (line.includes('property "Reference"')) {
            const m = line.match(/"([^"]+)"/);
            if (m) currentFp.ref = m[1];
        }
        if (line.includes('property "Value"')) {
            const m = line.match(/"([^"]+)"/);
            if (m) currentFp.val = m[1];
        }
        if (line.includes('property "Description"')) {
            const m = line.match(/"([^"]+)"/);
            if (m) currentFp.desc = m[1];
        }
        if (depth <= 0 && currentFp?.fp) {
            footprints.push(currentFp);
            started = false;
            currentFp = null;
        }
    }
}

console.log(`FOOTPRINTS: ${footprints.length}`);
footprints.forEach(f => {
    console.log(`${f.ref}: ${f.val} | ${f.fp} | ${f.attr || '?'}`);
    if (f.desc) console.log(`  desc: ${f.desc.substring(0, 100)}`);
});
