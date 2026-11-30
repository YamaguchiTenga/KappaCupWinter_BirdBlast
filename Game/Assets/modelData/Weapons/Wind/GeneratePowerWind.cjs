// AI生成：POWER風の、上が広い渦・風の帯・中心へ流れる筋を作る。
// 実行すると同じフォルダへPowerWind.tkmを書き出す。
const fs = require('node:fs');
const path = require('node:path');
const vertices = [], indices = [];
const height = 320;
function radius(y) {
    const t = Math.max(0, Math.min(1, (y + 42) / height));
    return 88 + 76 * t + Math.sin(t * Math.PI * 2) * 9;
}
function strip(segments, layers, fn) {
    const start = vertices.length;
    for (let i = 0; i <= segments; ++i) for (let j = 0; j <= layers; ++j) {
        vertices.push(fn(i / segments, j / layers));
    }
    for (let i = 0; i < segments; ++i) for (let j = 0; j < layers; ++j) {
        const a = start + i * (layers + 1) + j, b = a + layers + 1;
        indices.push(a, b, a + 1, a + 1, b, b + 1);
    }
}
// 外側の薄い膜。上下を開けて、中の鳥や敵を見せる。
strip(96, 24, (u, v) => {
    const angle = u * Math.PI * 2, y = -42 + v * height, r = radius(y);
    return [Math.cos(angle) * r, y, Math.sin(angle) * r, 0, 1, 0, u * 0.9999, v];
});
// 高さを変えて重ねた、途切れた螺旋の帯。
for (let band = 0; band < 8; ++band) {
    strip(88, 4, (u, v) => {
        const angle = u * Math.PI * 1.7 + band * 1.9;
        const width = 12 + band * 0.9;
        const y = -34 + band * 36 + u * 23 + (v - 0.5) * width;
        const r = radius(y) + 2;
        return [Math.cos(angle) * r, y, Math.sin(angle) * r, 0, 1, 0, band + 1 + u * 0.9999, v];
    });
}
// 上下の輪郭に細いリングを置く。
for (let ring = 0; ring < 2; ++ring) {
    strip(96, 2, (u, v) => {
        const angle = u * Math.PI * 2;
        const y = (ring === 0 ? 278 : -40) + (v - 0.5) * 5;
        const r = radius(y) + Math.sin(angle * 3) * 2;
        return [Math.cos(angle) * r, y, Math.sin(angle) * r, 0, 1, 0, 9 + ring + u * 0.9999, v];
    });
}
// 周囲から中心に巻き込まれる細い筋。進行方向はu=0からu=1。
for (let streak = 0; streak < 6; ++streak) {
    strip(72, 3, (u, v) => {
        const angle = streak * Math.PI / 3 + u * 2.3;
        const r = 300 - u * 205;
        const y = -33 + Math.sin(u * Math.PI) * 29 + (v - 0.5) * 5;
        return [Math.cos(angle) * r, y, Math.sin(angle) * r, 0, 1, 0, 11 + streak + u * 0.9999, v];
    });
}
const chunks = [];
function write(n, fn) { const b = Buffer.alloc(n); fn?.(b); chunks.push(b); }
if (vertices.length >= 65536) throw Error('16-bit vertex limit');
write(4, b => { b[0] = 100; b.writeUInt16LE(1, 2); });
write(12, b => { b.writeUInt32LE(1); b.writeUInt32LE(vertices.length, 4); b[8] = 2; });
write(20);
for (const vertex of vertices) write(56, b => {
    vertex.forEach((value, i) => b.writeFloatLE(value, i * 4)); b.fill(255, 48);
});
write(4, b => b.writeUInt32LE(indices.length / 3));
write(indices.length * 2, b => indices.forEach((index, i) => b.writeUInt16LE(index + 1, i * 2)));
fs.writeFileSync(path.join(__dirname, 'PowerWind.tkm'), Buffer.concat(chunks));
console.log(JSON.stringify({ vertices: vertices.length, triangles: indices.length / 3 }));
