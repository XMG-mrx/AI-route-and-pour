import { readFileSync } from 'fs';
const pcb = readFileSync('S23XP_Hyd_Boost.kicad_pcb', 'utf8');

// Board outline
const oM = pcb.match(/\(outline\s+\(([\s\S]*?)\n\t\)/);
if (oM) {
    const coords = oM[1].match(/xy\s+([\d.-]+)\s+([\d.-]+)/g);
    if (coords) {
        let xMin=Infinity,yMin=Infinity,xMax=-Infinity,yMax=-Infinity;
        coords.forEach(c=>{const[x,y]=c.match(/([\d.-]+)\s+([\d.-]+)/).slice(1).map(Number);if(x<xMin)xMin=x;if(y<yMin)yMin=y;if(x>xMax)xMax=x;if(y>yMax)yMax=y;});
        console.log(`BOARD: ${(xMax-xMin).toFixed(1)}mm x ${(yMax-yMin).toFixed(1)}mm`);
    }
}

// Layers & thickness
console.log(`LAYERS: ${pcb.match(/copper_layer_layers\s+\(((?:[^)]*)?)\)/)?.[1]||'?'}`);
console.log(`THICKNESS: ${pcb.match(/thickness\s+(\S+)/)?.[1]||'?'}mm`);

// Counts
console.log(`TRACKS: ${(pcb.match(/\(track\s+/g)||[]).length}`);
console.log(`SEGMENTS: ${(pcb.match(/\(segment\s+/g)||[]).length}`);
console.log(`VIAS: ${(() => {let c=0,i=0;while((i=pcb.indexOf('(via',i))!==-1){c++;i+=6;}return c;})()}`);
console.log(`ZONES: ${pcb.split('(zone').length-1}`);

// Footprints - use simple line-based approach
const lines = pcb.split('\n');
const fps = [];
let curFp = null;
for (let i=0; i<lines.length; i++) {
    const l = lines[i];
    if (l.includes('(footprint ') && l.includes('(layer')) {
        const fp = l.match(/footprint "([^"]+)"/)?.[1]||'?';
        const refL = lines[i+1]?.includes('"Reference"') ? lines[i+1] : '';
        const valL = lines[i+1]?.includes('"Value"') ? lines[i+1] : lines[i+2]?.includes('"Value"') ? lines[i+2] : '';
        const ref = refL.match(/"Reference" "([^"]+)"/)?.[1]||'?';
        const val = valL.match(/"Value" "([^"]+)"/)?.[1]||'?';
        const atL = lines.slice(i, Math.min(i+10)).find(x=>x.includes('(at '));
        const pos = atL?.match(/\(at\s+([\d.-]+)\s+([\d.-]+)(?:\s+(\d+))?/)?.groups;
        const layer = l.match(/"([^"]+)"/)?.[1];
        if (ref !== '?') {
            fps.push({ref,val,fp,pos:pos?`${(+pos.x).toFixed(1)},${(+pos.y).toFixed(1)}`:'?',rot:pos?pos.rot||'0':'0',layer});
        }
    }
}
console.log(`\n=== COMPONENTS (${fps.length}) ===`);
fps.forEach(f=>console.log(`${f.ref}: ${f.val} | ${f.fp.substring(0,35)} | at(${f.pos}) rot=${f.rot} ${f.layer}`));
