'use strict';
// "Esta resposta ajudou?" com Útil / Não útil em cada resposta do tutor.
// Grava pela ação "avaliar" do tutor.php; o aluno pode trocar a avaliação.
(() => {
  const conversa = document.getElementById('conversation');
  const token = document.querySelector('meta[name="csrf-token"]')?.content || '';
  if (!conversa) return;

  const ROTULOS = { util: 'Útil', nao_util: 'Não útil' };

  function marcar(barra, avaliacao) {
    barra.querySelectorAll('button').forEach((b) => {
      b.setAttribute('aria-pressed', b.dataset.avaliacao === avaliacao ? 'true' : 'false');
    });
    barra.querySelector('.avaliacao-status').textContent = avaliacao ? 'Obrigado pela avaliação!' : '';
  }

  function adicionar(linha) {
    const id = linha.dataset.respostaId;
    const bolha = linha.querySelector('.bubble');
    if (!id || !bolha || bolha.querySelector('.avaliacao')) return;
    const barra = document.createElement('div');
    barra.className = 'avaliacao';
    barra.setAttribute('role', 'group');
    barra.setAttribute('aria-label', 'Avaliar esta resposta');
    const pergunta = document.createElement('span');
    pergunta.textContent = 'Esta resposta ajudou?';
    barra.append(pergunta);
    Object.entries(ROTULOS).forEach(([valor, rotulo]) => {
      const botao = document.createElement('button');
      botao.type = 'button';
      botao.dataset.avaliacao = valor;
      botao.textContent = rotulo;
      botao.addEventListener('click', async () => {
        if (botao.getAttribute('aria-pressed') === 'true') return;
        const anterior = linha.dataset.avaliacao || '';
        marcar(barra, valor);
        try {
          let dados;
          if (window.tutorApi) {
            // Na página servida pelo Django, a ponte do api.js fala com a API
            dados = await window.tutorApi('avaliar', { resposta_id: id, avaliacao: valor });
          } else {
            const corpo = new URLSearchParams({ csrf: token, acao: 'avaliar', resposta_id: id, avaliacao: valor });
            const r = await fetch('tutor.php', { method: 'POST', headers: { 'X-Requested-With': 'XMLHttpRequest' }, body: corpo });
            dados = await r.json();
          }
          if (!dados.ok) throw Error(dados.error || 'Falha');
          linha.dataset.avaliacao = valor;
        } catch (e) {
          marcar(barra, anterior);
          barra.querySelector('.avaliacao-status').textContent = 'Não foi possível avaliar. Tente de novo.';
        }
      });
      barra.append(botao);
    });
    const status = document.createElement('span');
    status.className = 'avaliacao-status';
    status.setAttribute('role', 'status');
    barra.append(status);
    // Fica antes do botão "Enviar dúvida ao professor", se ele já estiver na bolha
    const professor = bolha.querySelector('.btn-professor');
    if (professor) bolha.insertBefore(barra, professor); else bolha.append(barra);
    if (linha.dataset.avaliacao) {
      marcar(barra, linha.dataset.avaliacao);
      status.textContent = '';
    }
  }

  conversa.querySelectorAll('.assistant-row').forEach(adicionar);
  // Respostas novas chegam pelo tutor.js já com o data-resposta-id
  new MutationObserver((mudancas) => mudancas.forEach((m) => m.addedNodes.forEach((n) => {
    if (n.classList && n.classList.contains('assistant-row')) adicionar(n);
  }))).observe(conversa, { childList: true });
})();
