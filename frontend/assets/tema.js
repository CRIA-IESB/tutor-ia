'use strict';
// Modo escuro: liga o tema "dark" que já existe no tutor.css. A escolha fica salva no navegador;
// sem escolha, segue o tema do sistema. Carregado no <head> sem defer, para a página já abrir
// no tema certo; o botão entra no rodapé do menu quando a página termina de carregar.
(() => {
  const raiz = document.documentElement;
  const CHAVE = 'tutor-tema';
  const lerEscolha = () => { try { return localStorage.getItem(CHAVE); } catch { return null; } };
  const salvar = (valor) => {
    try { localStorage.setItem(CHAVE, valor); } catch { /* navegador sem armazenamento: vale só nesta página */ }
  };
  const aplicar = (escuro) => {
    if (escuro) raiz.dataset.theme = 'dark';
    else delete raiz.dataset.theme;
  };
  const escolha = lerEscolha();
  aplicar(escolha ? escolha === 'escuro' : matchMedia('(prefers-color-scheme: dark)').matches);

  document.addEventListener('DOMContentLoaded', () => {
    const rodape = document.querySelector('.sidebar-bottom');
    if (!rodape) return;  // tela de login: sem menu
    const botao = document.createElement('button');
    botao.type = 'button';
    botao.className = 'logout tema-botao';
    const rotular = () => { botao.textContent = raiz.dataset.theme === 'dark' ? 'Modo claro' : 'Modo escuro'; };
    botao.addEventListener('click', () => {
      const escuro = raiz.dataset.theme !== 'dark';
      aplicar(escuro);
      salvar(escuro ? 'escuro' : 'claro');
      rotular();
    });
    rotular();
    const sair = rodape.querySelector('form');
    if (sair) sair.before(botao);
    else rodape.append(botao);
  });
})();
