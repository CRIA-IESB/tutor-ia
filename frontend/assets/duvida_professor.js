'use strict';
// Botão "Enviar dúvida ao professor" em cada resposta do tutor, no chat do aluno: manda a
// pergunta do aluno e a resposta do tutor ao professor (ação "professor" do tutor.php). O
// professor responde pelo painel e o aluno acompanha em Minhas dúvidas (duvidas.php).
// Era o assets/professor.js até 04/12/2026, quando esse nome passou a ser o script da área
// do professor (telas da Sofia) e o botão sumiu do chat; por isso agora tem nome próprio.
(() => {
  const conversa = document.getElementById('conversation');
  const token = document.querySelector('meta[name="csrf-token"]')?.content || '';
  if (!conversa) return;

  function perguntaAnterior(linha) {
    let el = linha.previousElementSibling;
    while (el && !el.classList.contains('user-row')) el = el.previousElementSibling;
    return el ? (el.querySelector('.bubble > div')?.textContent || '').trim() : '';
  }

  // Comentário opcional do aluno, que abre no clique do botão. Só na página
  // do Django: o tutor.php não recebe esse campo
  function formComentario(linha, enviar) {
    const id = `comentario-professor-${linha.dataset.respostaId}`;
    const form = document.createElement('form');
    form.className = 'form-professor';
    form.id = `form-${id}`;
    form.hidden = true;
    const rotulo = document.createElement('label');
    rotulo.htmlFor = id;
    rotulo.textContent = 'Quer explicar a sua dúvida? (opcional)';
    const texto = document.createElement('textarea');
    texto.id = id;
    texto.rows = 3;
    texto.maxLength = 1000;
    texto.placeholder = 'Ex.: não entendi o segundo passo';
    const ajuda = document.createElement('small');
    ajuda.textContent = 'O professor recebe a sua pergunta, a resposta do tutor e este comentário.';
    const confirmar = document.createElement('button');
    confirmar.type = 'submit';
    confirmar.className = 'btn-professor';
    confirmar.textContent = 'Enviar ao professor';
    form.append(rotulo, texto, ajuda, confirmar);
    form.addEventListener('submit', (evento) => {
      evento.preventDefault();
      enviar(texto.value.trim());
    });
    return form;
  }

  function adicionar(linha) {
    const bolha = linha.querySelector('.bubble');
    if (!bolha || bolha.querySelector('.btn-professor')) return;
    // Na página do Django o pedido vai pelo id da resposta do tutor: a
    // resposta do professor, que não tem esse id, fica sem o botão
    if (window.tutorApi && !linha.dataset.respostaId) return;
    const botao = document.createElement('button');
    botao.type = 'button';
    botao.className = 'btn-professor';
    botao.textContent = 'Enviar dúvida ao professor';
    let form = null;
    const enviar = async (comentario) => {
      if (form) form.hidden = true;
      botao.disabled = true;
      botao.textContent = 'Enviando...';
      const corpo = new URLSearchParams({
        csrf: token, acao: 'professor', pergunta: perguntaAnterior(linha),
        resposta: (bolha.querySelector('.md, [data-md]')?.textContent || '').trim(),
      });
      try {
        if (window.tutorApi) {
          // Na página servida pelo Django, a ponte do api.js fala com a API
          await window.tutorApi('professor', { resposta_id: linha.dataset.respostaId, comentario });
          botao.textContent = 'Dúvida enviada · a resposta do professor aparece nesta conversa';
          return;
        }
        const r = await fetch('tutor.php', { method: 'POST', headers: { 'X-Requested-With': 'XMLHttpRequest' }, body: corpo });
        const dados = await r.json();
        botao.textContent = dados.ok ? 'Dúvida enviada · acompanhe em Minhas dúvidas' : 'Não foi possível enviar. Tente de novo';
        if (!dados.ok) botao.disabled = false;
      } catch (e) {
        // O comentário continua no formulário, que reabre no clique
        botao.textContent = 'Não foi possível enviar. Tente de novo';
        botao.disabled = false;
        botao.setAttribute('aria-expanded', 'false');
      }
    };
    bolha.append(botao);
    if (!window.tutorApi) {
      botao.addEventListener('click', () => enviar(''));
      return;
    }
    form = formComentario(linha, enviar);
    botao.setAttribute('aria-expanded', 'false');
    botao.setAttribute('aria-controls', form.id);
    botao.addEventListener('click', () => {
      form.hidden = !form.hidden;
      botao.setAttribute('aria-expanded', String(!form.hidden));
      if (!form.hidden) form.querySelector('textarea').focus();
    });
    bolha.append(form);
  }

  conversa.querySelectorAll('.assistant-row').forEach(adicionar);
  // Respostas novas chegam pelo tutor.js; o botão entra assim que a bolha aparece
  new MutationObserver((mudancas) => mudancas.forEach((m) => m.addedNodes.forEach((n) => {
    if (n.classList && n.classList.contains('assistant-row')) adicionar(n);
  }))).observe(conversa, { childList: true });
})();
