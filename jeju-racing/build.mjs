// src + assets -> index.html 한 파일 (더블클릭으로 바로 실행)
import { build } from 'esbuild';
import { readFileSync as rd, writeFileSync } from 'node:fs';
import { gzipSync } from 'node:zlib';
const v = await build({
  stdin: { contents: `export * from 'three'; export {GLTFLoader} from 'three/examples/jsm/loaders/GLTFLoader.js'; export {mergeGeometries} from 'three/examples/jsm/utils/BufferGeometryUtils.js';`, resolveDir: '.' },
  bundle: true, minify: true, format: 'iife', globalName: 'THREE', write: false, legalComments: 'inline',
});
const gz = f => gzipSync(rd(f), { level: 9 }).toString('base64');
const safe = s => s.replaceAll('</script', '<\\/script');
let h = rd('src/index.html', 'utf8');
const put = (k, s) => { h = h.replace(k, () => s); };
put('/*CSS*/', rd('src/style.css', 'utf8'));
put('<!--ASSETS-->', ['car.glb', 'world.glb', 'track.json'].map(f => `<script type="text/plain" id="asset-${f.split('.')[0]}">${gz('assets/' + f)}</script>`).join('\n'));
put('/*THREE*/', safe(v.outputFiles[0].text));
put('/*GAME*/', safe(rd('src/game.js', 'utf8')));
writeFileSync('index.html', h);
console.log('index.html', (h.length / 1e6).toFixed(2), 'MB');
