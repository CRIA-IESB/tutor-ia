'use strict';
// Botão "Enviar dúvida ao professor" em cada resposta do tutor (desenho da tela de chat):
// manda a pergunta do aluno e a resposta do tutor para a tabela duvida_professor.
(() => {
  const conversa = document.getElementById('conversation');
  const token = document.querySelector('meta[name="csrf-token"]')?.content || '';
  if (!conversa) return;

  function perguntaAnterior(linha) {
    let el = linha.previousElementSibling;
    while (el && !el.classList.contains('user-row')) el = el.previousElementSibling;
    return el ? (el.querySelector('.bubble > div')?.textContent || '').trim() : '';
  }

  function adicionar(linha) {
    const bolha = linha.querySelector('.bubble');
    if (!bolha || bolha.querySelector('.btn-professor')) return;
    const botao = document.createElement('button');
    botao.type = 'button';
    botao.className = 'btn-professor';
    botao.textContent = 'Enviar dúvida ao professor';
    botao.addEventListener('click', async () => {
      botao.disabled = true;
      botao.textContent = 'Enviando...';
      const corpo = new URLSearchParams({
        csrf: token, acao: 'professor', pergunta: perguntaAnterior(linha),
        resposta: (bolha.querySelector('.md, [data-md]')?.textContent || '').trim(),
      });
      try {
        const r = await fetch('tutor.php', { method: 'POST', headers: { 'X-Requested-With': 'XMLHttpRequest' }, body: corpo });
        const dados = await r.json();
        botao.textContent = dados.ok ? 'Dúvida enviada ao professor' : 'Não foi possível enviar. Tente de novo';
        if (!dados.ok) botao.disabled = false;
      } catch (e) {
        botao.textContent = 'Não foi possível enviar. Tente de novo';
        botao.disabled = false;
      }
    });
    bolha.append(botao);
  }

  conversa.querySelectorAll('.assistant-row').forEach(adicionar);
  // Respostas novas chegam pelo tutor.js; o botão entra assim que a bolha aparece
  new MutationObserver((mudancas) => mudancas.forEach((m) => m.addedNodes.forEach((n) => {
    if (n.classList && n.classList.contains('assistant-row')) adicionar(n);
  }))).observe(conversa, { childList: true });
})();
