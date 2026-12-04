// Inicialização do tema claro/escuro antes da pintura (copiada do AdminLTE 4.10.4, MIT).
// Fica em arquivo externo para a página não precisar de script inline (CSP sem 'unsafe-inline').
(() => {
  'use strict';
  const root = document.documentElement;
  if (root.getAttribute('data-lte-color-mode') === 'off') return;
  let stored = null;
  try {
    stored = localStorage.getItem('lte-theme');
  } catch {
    // localStorage pode não existir (modo privado, iframe isolado)
  }
  const authored = root.getAttribute('data-bs-theme');
  let resolved = 'light';
  if (stored === 'dark' || stored === 'light') resolved = stored;
  else if (authored === 'dark' || authored === 'light') resolved = authored;
  else if (globalThis.matchMedia('(prefers-color-scheme: dark)').matches) resolved = 'dark';
  root.setAttribute('data-bs-theme', resolved);
  root.style.colorScheme = resolved;
  if (resolved !== authored) root.setAttribute('data-lte-theme-resolved', '');
})();
