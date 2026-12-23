import { defineConfig } from 'vitest/config';

export default defineConfig({
  base: './',
  worker: { format: 'es' },
  build: { target: 'es2020', chunkSizeWarningLimit: 1500 },
  server: { host: true },
  // Os testes também rodam no build do servidor, mais lento: com o limite padrão de 5 s, uma demora derruba a publicação.
  test: { testTimeout: 60_000 },
});
