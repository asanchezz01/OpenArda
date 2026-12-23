// Comprime os GLB exportados pelo Blender (meshopt + quantização) e atualiza o manifesto do aplicativo.
// Uso: node scripts/blender/empacotar.mjs <pasta dos GLB> [chave…]
import { execFile } from 'node:child_process';
import { createHash } from 'node:crypto';
import { copyFileSync, existsSync, mkdirSync, readdirSync, readFileSync, statSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { promisify } from 'node:util';

const raiz = resolve(import.meta.dirname, '../..');
const [entrada, ...so] = process.argv.slice(2);
const destino = join(raiz, 'public/modelos3d'), caminho = join(raiz, 'src/render/modelos3d.json');
mkdirSync(destino, { recursive: true });
const manifesto = existsSync(caminho) ? JSON.parse(readFileSync(caminho, 'utf8')) : {};
const folgas = JSON.parse(readFileSync(join(entrada, 'folgas.json'), 'utf8'));
const executar = promisify(execFile);
const fila = readdirSync(entrada).filter((n) => n.endsWith('.glb') && (!so.length || so.includes(n.slice(0, -4))));
let total = 0;
await Promise.all(Array.from({ length: 6 }, async () => {
  for (let f = fila.shift(); f; f = fila.shift()) {
    const chave = f.slice(0, -4), saida = join(destino, f);
    await executar('npx', ['--yes', 'gltfpack@1.3.0', '-i', join(entrada, f), '-o', saida, '-cc', '-kn', '-km', '-kv', '-vp', '14', '-vn', '8', '-vtf', '-vc', '8']);
    const extras = `${chave}.json`;
    copyFileSync(join(entrada, extras), join(destino, extras)); // plantas e contorno da maquete
    manifesto[chave] = { arquivo: f, extras: true, v: createHash('sha256').update(readFileSync(saida)).update(readFileSync(join(destino, extras))).digest('hex').slice(0, 8), ...(folgas[chave] != null && { folga: folgas[chave] }) };
    total += statSync(saida).size;
    console.log(chave, `${(statSync(saida).size / 1e6).toFixed(2)} MB`);
  }
}));
console.log(`Total: ${(total / 1e6).toFixed(1)} MB`);
// Fases com o mesmo conteúdo usam o mesmo arquivo.
const iguais = { 'erebor--integra': 'erebor--thrain', 'erebor--restaurada': 'erebor--thrain', 'nargothrond--ponte-corte': 'nargothrond--integra-corte', 'doriath--destruido': 'doriath--ativo', 'khazad-dum--durin': 'khazad-dum--integra', ...Object.fromEntries(['abandonado', 'balin', 'ruinas-de-balin', 'lago-ponte-partida'].map((f) => [`khazad-dum--${f}`, 'khazad-dum--lago'])) };
for (const [fase, outra] of Object.entries(iguais)) if (manifesto[outra]) manifesto[fase] = manifesto[outra];
writeFileSync(caminho, JSON.stringify(Object.fromEntries(Object.entries(manifesto).sort()), null, 1) + '\n');
