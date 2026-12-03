// Bygger DAGAG-MB.hex: MicroPython v2.1.2 för micro:bit V2 med dagag_microbit.py som main.py.
// npm install @microbit/microbit-fs ; node build_hex.js <micropython.hex> <dagag_microbit.py> <ut.hex>
// Firmware: github.com/microbit-foundation/micropython-microbit-v2/releases (v2.1.2).
const fs=require('fs');
const mfs=require('@microbit/microbit-fs');
const hex=fs.readFileSync(process.argv[2] || 'micropython-microbit-v2.1.2.hex','utf8');
const f=new mfs.MicropythonFsHex([{hex, boardId: mfs.microbitBoardId.V2}]);
f.write('main.py', fs.readFileSync(process.argv[3] || 'dagag_microbit.py','utf8'));
console.log('size',f.size('main.py'),'free',f.getStorageRemaining());
const out=f.getIntelHex(mfs.microbitBoardId.V2);
fs.writeFileSync(process.argv[4] || 'DAGAG-MB.hex', out);
// kontroll: läs tillbaka
const g=new mfs.MicropythonFsHex([{hex, boardId: mfs.microbitBoardId.V2}]);
g.importFilesFromIntelHex(out,{overwrite:true});
console.log('files', g.ls(), 'same', g.read('main.py')===fs.readFileSync(process.argv[3] || 'dagag_microbit.py','utf8'));
