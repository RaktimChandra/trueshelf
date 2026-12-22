const fs = require("fs");
// PNG width/height from the IHDR chunk
exports.imageSize = (p) => { const b = fs.readFileSync(p); return [b.readUInt32BE(16), b.readUInt32BE(20)]; };
