import { copyFile, mkdir, readFile, writeFile, rm } from 'node:fs/promises';
import { rollup } from 'rollup';
import { nodeResolve } from '@rollup/plugin-node-resolve';
import commonjs from '@rollup/plugin-commonjs';

// No timestamps, absolute paths or remote resources enter the shipped output.
await rm('dist', { recursive: true, force: true });
await mkdir('dist/assets', { recursive: true });
const bundle = await rollup({
  input: '.build/src/main.js',
  plugins: [
    {
      name: 'production-react',
      transform(code) {
        return code.includes('process.env.NODE_ENV')
          ? { code: code.replaceAll('process.env.NODE_ENV', '"production"'), map: null }
          : null;
      },
    },
    nodeResolve({ browser: true }),
    commonjs(),
  ],
  onwarn(warning, warn) {
    if (warning.code !== 'CIRCULAR_DEPENDENCY') warn(warning);
  },
});
try {
  await bundle.write({ file: 'dist/assets/app.js', format: 'es', sourcemap: false });
} finally {
  await bundle.close();
}
// Keep the tracked output clean when an upstream runtime emits trailing spaces.
const script = await readFile('dist/assets/app.js', 'utf8');
await writeFile('dist/assets/app.js', script.replace(/[\t ]+$/gm, ''));
await copyFile('src/styles.css', 'dist/assets/app.css');
await copyFile('index.html', 'dist/index.html');
const licenses = await Promise.all(
  ['react', 'react-dom', 'scheduler'].map(
    async (name) => `${name}\n${await readFile(`node_modules/${name}/LICENSE`, 'utf8')}`,
  ),
);
await writeFile('dist/THIRD_PARTY_LICENSES.txt', licenses.join('\n\n'));
