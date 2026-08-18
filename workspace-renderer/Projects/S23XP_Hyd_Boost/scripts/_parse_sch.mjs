import { readFileSync } from 'fs';

// Parse KiCad v10 sch - extract labels, juncs, wires, and pin connections
const s = readFileSync('S23XP_Hyd_Boost.kicad_sch', 'utf-8');

// --- Extract all hierarchical_label blocks (these tell us signal names and locations) ---
console.log('=== HIERARCHICAL LABELS ===');
let idx = 0;
const labels = [];
while ((idx = s.indexOf('(hierarchical_label', idx)) !== -1) {
    const end = findMatchingClose(s, idx);
    const block = s.substring(idx, end + 1);
    
    const nameM = block.match(/name\s+"([^"]+)"/);
    const posM = block.match(/\(position\s+\(([\d.-]+)\s+([\d.-]+)\)/);
    const dirM = block.match(/dir\s+(\w+)/);
    
    if (nameM) {
        labels.push({
            name: nameM[1],
            x: posM ? parseFloat(posM[1]) : '?',
            y: posM ? parseFloat(posM[2]) : '?',
            dir: dirM?.[1] || '?'
        });
    }
    idx++;
}
labels.sort((a,b) => a.x < b.x ? -1 : a.x > b.x ? 1 : a.y < b.y ? -1 : a.y > b.y ? 1 : 0);
labels.forEach(l => console.log(`  ${l.name.padEnd(15)} (${String(l.x).padStart(6)}, ${String(l.y).padStart(6)}) dir=${l.dir}`));

// --- Junctions (node connection points) ---
console.log('\n=== JUNCTIONS ===');
const juncIdxes = [];
let ji = 0;
while ((ji = s.indexOf('(junction', ji)) !== -1) {
    const end = findMatchingClose(s, ji);
    const block = s.substring(ji, end + 1);
    const atM = block.match(/\(at\s+([\d.-]+)\s+([\d.-]+)/);
    if (atM) juncIdxes.push({ x: parseFloat(atM[1]), y: parseFloat(atM[2]) });
    ji++;
}
console.log(`${juncIdxes.length} junctions found`);
// Group by proximity to identify connected nodes
const nodes = clusterJunctions(juncIdxes, 0.5);
console.log(`${nodes.length} unique wire endpoints (clusters):`);
nodes.forEach((n, i) => console.log(`  node_${String(i).padStart(3)}: (${n.x.toFixed(2)}, ${n.y.toFixed(2)})`));

// --- Wires - map segments between junctions ---
console.log('\n=== WIRES ===');
let wi = 0;
const wires = [];
while ((wi = s.indexOf('(wire', wi)) !== -1) {
    const end = findMatchingClose(s, wi);
    const block = s.substring(wi, end + 1);
    const ptsM = block.match(/pts[\s\S]*?\(xy\s+([\d.-]+)\s+([\d.-]+)[\s\S]*?xy\s+([\d.-]+)\s+([\d.-]+)[\s\S]*?\)/);
    if (ptsM) {
        wires.push({
            x1: parseFloat(ptsM[1]), y1: parseFloat(ptsM[2]),
            x2: parseFloat(ptsM[3]), y2: parseFloat(ptsM[4])
        });
    }
    wi++;
}
console.log(`${wires.length} wire segments found`);

// Find which nodes each wire connects
const wireConnections = [];
for (const w of wires) {
    const n1 = findNearestNode(w.x1, w.y1, nodes);
    const n2 = findNearestNode(w.x2, w.y2, nodes);
    wireConnections.push({ from: n1.index, to: n2.index });
}
console.log(`Wire-to-node connections:`);
wireConnections.forEach((wc, i) => {
    console.log(`  w${String(i+1).padStart(3)}: node_${String(wc.from).padStart(3)} → node_${String(wc.to).padStart(3)}`);
});

// --- Build net graph: trace from junction clusters through wire segments ---
console.log('\n=== NET CLUSTERS (graph traversal) ===');
const adjList = Array.from({length: nodes.length}, () => new Set());
for (const wc of wireConnections) {
    adjList[wc.from].add(wc.to);
    adjList[wc.to].add(wc.from);
}

const visited = new Set();
const nets = [];
for (let i = 0; i < nodes.length; i++) {
    if (visited.has(i)) continue;
    // BFS
    const net = [];
    const queue = [i];
    while (queue.length) {
        const curr = queue.shift();
        if (visited.has(curr)) continue;
        visited.add(curr);
        net.push(curr);
        for (const nb of adjList[curr]) {
            if (!visited.has(nb)) queue.push(nb);
        }
    }
    nets.push(net);
}

// Assign net names from labels nearest to junction positions
console.log(`${nets.length} electrical networks identified:`);
for (const net of nets) {
    const avgX = net.reduce((s,n)=>s+nodes[n].x,0)/net.length;
    const avgY = net.reduce((s,n)=>s+nodes[n].y,0)/net.length;
    
    // Find closest label
    let bestLabel = '?';
    let bestDist = Infinity;
    for (const l of labels) {
        const d = Math.hypot(l.x - avgX, l.y - avgY);
        if (d < bestDist) { bestDist = d; bestLabel = l.name; }
    }
    
    const isGnd = bestLabel.toUpperCase().includes('GND') || bestLabel.includes('REF');
    const isPwr = bestLabel.startsWith('V');
    const powerType = isGnd ? '[GND]' : isPwr ? '[PWR]' : '[SIG]';
    console.log(`  net_${bestLabel.padEnd(15)} ${powerType} [${net.length} nodes, ${bestDist.toFixed(1)}mm from label]`);
}

// Function helpers
function findMatchingClose(str, start) {
    let depth = 0;
    for (let i = start; i < str.length; i++) {
        if (str[i] === '(') depth++;
        if (str[i] === ')') {
            depth--;
            if (depth === 0) return i;
        }
    }
    return str.length - 1;
}

function clusterJunctions(juncs, threshold) {
    const clusters = [];
    for (const j of juncs) {
        let placed = false;
        for (const c of clusters) {
            if (Math.hypot(c.x - j.x, c.y - j.y) < threshold) {
                c.members.push(j);
                c.x = (c.x * (c.members.length - 1) + j.x) / c.members.length;
                c.y = (c.y * (c.members.length - 1) + j.y) / c.members.length;
                placed = true; break;
            }
        }
        if (!placed) clusters.push({ ...j, members: [j], index: clusters.length });
    }
    return clusters.map((c, i) => ({ ...c, index: i }));
}

function findNearestNode(x, y, nodes) {
    let best = -1, bestDist = Infinity;
    for (let i = 0; i < nodes.length; i++) {
        const d = Math.hypot(nodes[i].x - x, nodes[i].y - y);
        if (d < bestDist) { bestDist = d; best = i; }
    }
    return { index: best, dist: bestDist };
}
