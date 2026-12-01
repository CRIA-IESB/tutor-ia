'use strict';
(() => {
  const home = document.getElementById('page-home');
  const chat = document.getElementById('page-chat');
  if (!home || !chat) return;
  const token = document.querySelector('meta[name="csrf-token"]')?.content || '';
  const conversation = document.getElementById('conversation');
  const alertBox = document.getElementById('chat-alert');
  const input = document.getElementById('pergunta');
  const sendButton = document.getElementById('send-button');
  const indicator = document.getElementById('sending-indicator');
  const usage = document.getElementById('usage');
  const credits = document.getElementById('creditos');
  const summary = document.getElementById('recent-summary');
  const resume = document.getElementById('resume-chat');
  const startForm = document.getElementById('start-form');
  let pending = false;
  let semCreditos = false;
  let provaSelecionada = 'P1';
  let interactions = conversation.querySelectorAll('.user-row').length;

  // Garante o CSS dos cartões, ícones e seletor de prova com visual harmônico IESB
  const existingStyle = document.getElementById('treino-prova-styles');
  if (existingStyle) existingStyle.remove();
  const st = document.createElement('style');
  st.id = 'treino-prova-styles';
  st.textContent = `
    .prova-selector{display:flex;flex-wrap:wrap;align-items:center;gap:10px;margin-top:14px;padding:14px 16px;background:var(--surface,#fff);border:1px solid var(--line,#e6d7d9);border-radius:14px;box-shadow:0 2px 10px rgba(29,29,27,.04)}
    .prova-selector>span{display:inline-flex;align-items:center;gap:6px;font-size:13px;font-weight:700;color:var(--wine,#66121f);margin-right:4px}
    .prova-pill{display:inline-flex;align-items:center;gap:7px;border:1.5px solid var(--line,#e6d7d9);background:var(--bg,#f9f6f6);color:var(--text,#1d1d1b);border-radius:10px;padding:8px 14px;font-size:12.5px;font-weight:700;cursor:pointer;transition:all .15s ease}
    .prova-pill:hover{background:var(--rose,#f9e6e8);border-color:var(--red,#d92936)}
    .prova-pill.is-selected{background:var(--wine,#66121f);border-color:var(--wine,#66121f);color:#fff;box-shadow:0 3px 10px rgba(102,18,31,.2)}
    #page-chat .bubble:has(.topicos-card-box){max-width:100%!important;width:100%!important}
    .topicos-card-box{margin-top:10px;width:100%}
    .topicos-intro{margin:0 0 12px!important;font-size:13.5px;line-height:1.5;color:var(--text,#1d1d1b)}
    .topicos-grid{display:grid!important;grid-template-columns:repeat(2,minmax(0,1fr))!important;gap:10px!important;margin:12px 0!important;width:100%!important}
    .topico-card{display:flex!important;align-items:center!important;gap:11px!important;width:100%!important;text-align:left!important;padding:12px 14px!important;background:var(--surface,#fff)!important;border:1.5px solid var(--line,#e6d7d9)!important;border-radius:12px!important;color:var(--text,#1d1d1b)!important;font-family:inherit!important;font-size:13px!important;line-height:1.4!important;cursor:pointer!important;box-shadow:0 2px 6px rgba(29,29,27,.04)!important;transition:all .15s ease!important}
    .topico-card:hover{border-color:var(--red,#d92936)!important;background:var(--rose,#f9e6e8)!important;transform:translateY(-1px)}
    .topico-card.is-selected{border-color:var(--red,#d92936)!important;background:var(--rose,#f9e6e8)!important;box-shadow:0 0 0 1px rgba(217,41,54,.2)!important}
    .topico-num{flex-shrink:0!important;width:26px!important;height:26px!important;border-radius:8px!important;background:var(--rose,#f9e6e8)!important;color:var(--wine,#66121f)!important;font-weight:800!important;font-size:12px!important;display:grid!important;place-items:center!important;transition:all .15s ease!important}
    .topico-card.is-selected .topico-num{background:var(--red,#d92936)!important;color:#fff!important}
    .topico-texto{flex:1!important;font-weight:600!important;white-space:normal!important}
    .topico-check{flex-shrink:0!important;width:20px!important;height:20px!important;border-radius:999px!important;border:1.5px solid var(--line,#d5c3c6)!important;display:grid!important;place-items:center!important;color:transparent!important;background:var(--surface,#fff)!important;transition:all .15s ease!important}
    .topico-card.is-selected .topico-check{border-color:var(--red,#d92936)!important;background:var(--red,#d92936)!important;color:#fff!important}
    .topicos-actions{display:flex!important;align-items:center!important;justify-content:space-between!important;flex-wrap:wrap!important;gap:10px!important;margin-top:14px!important;padding-top:12px!important;border-top:1px solid var(--line,#e6d7d9)!important}
    .topicos-actions small{font-size:12.5px!important;font-weight:600!important;color:var(--muted,#6f686a)!important}
    .topicos-actions .button-primary:disabled{cursor:not-allowed!important;opacity:.45!important;transform:none!important;box-shadow:none!important}
    @media(max-width:760px){.topicos-grid{grid-template-columns:1fr!important}.topicos-actions .button-primary{width:100%!important}.prova-pill{width:100%!important}}
  `;
  document.head.append(st);

  function switchView(which, replace = false) {
    const isChat = which === 'chat';
    home.classList.toggle('is-hidden', isChat);
    chat.classList.toggle('is-hidden', !isChat);
    document.body.dataset.view = isChat ? 'chat' : 'inicio';
    const url = new URL(location.href);
    if (isChat) url.searchParams.set('view', 'chat');
    else url.searchParams.delete('view');
    history[replace ? 'replaceState' : 'pushState']({view:which}, '', url.pathname + url.search);
    window.scrollTo({top:0,left:0,behavior:'instant'});
    if (isChat) requestAnimationFrame(() => {conversation.scrollTop = conversation.scrollHeight;});
  }
  function showError(message) {
    alertBox.textContent = message;
    alertBox.hidden = false;
  }
  function clearError() {
    alertBox.textContent = '';
    alertBox.hidden = true;
  }
  function renderCreditos(textoBruto) {
    if (!credits) return;
    const fonte = String(textoBruto ?? credits.textContent ?? '');
    const match = fonte.match(/(\d+)/);
    if (!match) return;

    const restantes = parseInt(match[1], 10);
    credits.textContent = restantes === 1
      ? 'Resta 1 interação hoje'
      : `Restam ${restantes} interações hoje`;

    credits.classList.toggle('is-low', restantes > 0 && restantes <= 5);
    credits.classList.toggle('is-empty', restantes === 0);

    if (restantes === 0) {
      semCreditos = true;
      input.disabled = true;
      sendButton.disabled = true;
      input.placeholder = 'Limite diário de interações atingido.';
      showError('Você atingiu o limite de interações de hoje. Volte amanhã para continuar estudando com o tutor.');
    }
  }
  renderCreditos();

  function initTreinoProvaHome() {
    const grid = startForm?.querySelector('.objectives-grid');
    if (!grid || grid.querySelector('input[value="Treino pela prova"]')) return;

    const label = document.createElement('label');
    label.className = 'choice';
    label.innerHTML = '<input type="radio" name="objetivo" value="Treino pela prova">'
      + '<span class="choice-surface">'
      + '<span class="choice-icon"><img src="assets/icons/file.svg" alt=""></span>'
      + '<strong>Treinar pela prova</strong>'
      + '<small>Escolha uma prova anterior e selecione os tópicos que deseja estudar.</small>'
      + '</span>';
    grid.append(label);

    const selector = document.createElement('div');
    selector.className = 'prova-selector is-hidden';
    selector.id = 'prova-selector';
    selector.innerHTML = '<span>Qual prova você quer treinar?</span>'
      + '<button type="button" class="prova-pill is-selected" data-prova="P1">Prova P1 · turno diurno (8 tópicos)</button>'
      + '<button type="button" class="prova-pill" data-prova="P2">Prova P2 (6 tópicos)</button>';
    grid.insertAdjacentElement('afterend', selector);

    selector.querySelectorAll('.prova-pill').forEach((btn) => {
      btn.addEventListener('click', () => {
        provaSelecionada = btn.dataset.prova;
        selector.querySelectorAll('.prova-pill').forEach((b) => b.classList.toggle('is-selected', b === btn));
      });
    });

    startForm.addEventListener('change', (e) => {
      if (e.target.name === 'objetivo') {
        selector.classList.toggle('is-hidden', e.target.value !== 'Treino pela prova');
      }
    });
  }
  initTreinoProvaHome();

  function enhanceTopicosProva(mdContainer) {
    const bubble = mdContainer.closest('.bubble');
    if (!bubble || bubble.querySelector('.topicos-card-box')) return;

    const raw = (mdContainer.textContent || '').trim();
    if (!/Ela cobra estes tópicos:/i.test(raw)) return;

    const topicos = [];
    const listItems = mdContainer.querySelectorAll('ol li');
    if (listItems.length) {
      listItems.forEach((li, idx) => {
        const txt = li.textContent.trim();
        if (txt) topicos.push({ num: String(idx + 1), titulo: txt });
      });
    } else {
      raw.split('\n').map((l) => l.trim()).filter(Boolean).forEach((line) => {
        const m = line.match(/^(\d+)\.\s+(.+)$/);
        if (m) topicos.push({ num: m[1], titulo: m[2] });
      });
    }
    if (!topicos.length) return;

    const introMatch = raw.match(/^(.*?Ela cobra estes tópicos:)/i);
    const introTexto = introMatch ? introMatch[1] : 'Tópicos cobrados na prova:';

    const selecionados = new Set();
    const wrapper = document.createElement('div');
    wrapper.className = 'topicos-card-box';

    const header = document.createElement('p');
    header.className = 'topicos-intro';
    header.textContent = introTexto + ' Clique nos cartões abaixo para escolher quais estudar:';

    const grid = document.createElement('div');
    grid.className = 'topicos-grid';

    const actions = document.createElement('div');
    actions.className = 'topicos-actions';
    const status = document.createElement('small');
    status.textContent = 'Selecione 1 ou mais cartões acima';

    const btnEstudar = document.createElement('button');
    btnEstudar.type = 'button';
    btnEstudar.className = 'button-primary';
    btnEstudar.disabled = true;
    btnEstudar.innerHTML = 'Estudar tópicos selecionados <span aria-hidden="true">→</span>';

    function atualizarEstado() {
      const qtd = selecionados.size;
      btnEstudar.disabled = qtd === 0 || pending || semCreditos;
      status.textContent = qtd === 0
        ? 'Selecione 1 ou mais cartões acima'
        : `${qtd} tópico(s) selecionado(s)`;
    }

    topicos.forEach((t) => {
      const card = document.createElement('button');
      card.type = 'button';
      card.className = 'topico-card';
      card.setAttribute('aria-pressed', 'false');
      card.innerHTML = `<span class="topico-num">${t.num}</span>`
        + `<span class="topico-texto"></span>`
        + `<span class="topico-check" aria-hidden="true"><svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg></span>`;
      card.querySelector('.topico-texto').textContent = t.titulo;

      card.addEventListener('click', () => {
        if (selecionados.has(t.num)) {
          selecionados.delete(t.num);
          card.classList.remove('is-selected');
          card.setAttribute('aria-pressed', 'false');
        } else {
          selecionados.add(t.num);
          card.classList.add('is-selected');
          card.setAttribute('aria-pressed', 'true');
        }
        atualizarEstado();
      });
      grid.append(card);
    });

    btnEstudar.addEventListener('click', () => {
      if (!selecionados.size || pending || semCreditos) return;
      const ordenados = [...selecionados].sort((a, b) => Number(a) - Number(b));
      const nomes = ordenados.map((n) => {
        const item = topicos.find((x) => x.num === n);
        return `${n} (${item ? item.titulo : ''})`;
      });
      input.value = ordenados.length === 1
        ? `Quero estudar o tópico ${nomes[0]}.`
        : `Quero estudar os tópicos: ${nomes.join(', ')}.`;
      document.getElementById('chat-form').requestSubmit();
    });

    actions.append(status, btnEstudar);
    wrapper.append(header, grid, actions);

    // Esconde o texto cru do markdown e insere os cartões como irmão dentro de .bubble (imune ao markdown.js)
    mdContainer.style.display = 'none';
    mdContainer.insertAdjacentElement('afterend', wrapper);
  }

  function scanTopicos() {
    conversation.querySelectorAll('.assistant-row .bubble > div[data-md], .assistant-row .bubble > div:not(.topicos-card-box)').forEach(enhanceTopicosProva);
  }
  scanTopicos();
  // Reaplica após o markdown.js finalizar a renderização inicial
  setTimeout(scanTopicos, 50);
  setTimeout(scanTopicos, 250);
  new MutationObserver(scanTopicos).observe(conversation, { childList: true, subtree: true });

  async function post(action, fields={}) {
    const form = new FormData();
    form.set('csrf', token);
    form.set('acao', action);
    Object.entries(fields).forEach(([key,value]) => form.set(key,value));
    const response = await fetch('tutor.php', {
      method:'POST', body:form, credentials:'same-origin',
      headers:{'X-Requested-With':'XMLHttpRequest','Accept':'application/json'},
      cache:'no-store'
    });
    const payload = await response.json().catch(() => {throw Error('Resposta inesperada do PHP. Consulte o log do servidor.');});
    if (!response.ok || !payload.ok) {
      const error = Error(payload.error || 'Falha na comunicação.');
      error.payload = payload;
      throw error;
    }
    return payload;
  }
  function addBubble(role, text, fontes, respostaId) {
    const empty = document.getElementById('empty-chat');
    if (empty) empty.remove();
    const row = document.createElement('div');
    row.className = 'bubble-row ' + (role==='user'?'user-row':'assistant-row');
    // id da resposta: o avaliacao.js põe o "Esta resposta ajudou?" com ele
    if (respostaId) row.dataset.respostaId = respostaId;
    const bubble = document.createElement('div');
    bubble.className = 'bubble';
    const heading = document.createElement('strong');
    heading.textContent = role==='user'?'Você':'Tutor IESB';
    const content = document.createElement('div');
    if (role === 'assistant' && window.renderMarkdown) window.renderMarkdown(content, text, fontes);
    else content.textContent = text;
    bubble.append(heading,content);
    row.append(bubble);
    conversation.append(row);
    if (role === 'assistant') enhanceTopicosProva(content);
    conversation.scrollTop = conversation.scrollHeight;
  }
  function emptyChat() {
    conversation.replaceChildren();
    const block = document.createElement('div');
    block.className = 'chat-empty';
    block.id = 'empty-chat';
    block.innerHTML = '<div class="empty-icon"><img src="assets/icons/network.svg" alt=""></div><h2>Vamos começar?</h2><p>Envie sua pergunta sobre Redes de Computadores.</p>';
    conversation.append(block);
    interactions=0;
    summary.textContent='Ainda não há mensagens nesta sessão.';
    resume.hidden=true;
    usage.textContent='';
  }
  startForm.addEventListener('submit', async (e) => {
    e.preventDefault(); if (pending) return;
    const button=e.currentTarget.querySelector('button[type="submit"]');
    const form=new FormData(e.currentTarget);
    const objetivo = form.get('objetivo');
    const modo = form.get('modo');

    if (objetivo === 'Treino pela prova') {
      button.disabled = true;
      const hiddenAcao = startForm.querySelector('input[name="acao"]');
      if (hiddenAcao) hiddenAcao.value = 'treino_prova';
      let hiddenProva = startForm.querySelector('input[name="prova"]');
      if (!hiddenProva) {
        hiddenProva = document.createElement('input');
        hiddenProva.type = 'hidden';
        hiddenProva.name = 'prova';
        startForm.append(hiddenProva);
      }
      hiddenProva.value = provaSelecionada;
      startForm.submit();
      return;
    }

    button.disabled=true;
    try {
      const result=await post('iniciar',{objetivo,modo});
      document.getElementById('active-objective').textContent=result.objetivo;
      document.getElementById('active-mode').textContent=result.modo;
      emptyChat();
      if (!semCreditos) clearError();
      switchView('chat');
      if (!semCreditos) input.focus({preventScroll:true});
    } catch (err) { alert('Não foi possível iniciar: '+err.message); }
    finally {button.disabled=false;}
  });
  // Ctrl + Enter (ou Command + Enter no Mac) envia a pergunta sem precisar do mouse
  input.addEventListener('keydown', (e) => {
    if (e.key !== 'Enter' || !(e.ctrlKey || e.metaKey)) return;
    e.preventDefault();
    document.getElementById('chat-form').requestSubmit();
  });
  document.getElementById('chat-form').addEventListener('submit', async (e) => {
    e.preventDefault(); if (pending || semCreditos) return;
    const question=input.value.trim(); if (!question) return;
    pending=true; sendButton.disabled=true; indicator.hidden=false; clearError();
    try {
      const result=await post('enviar',{pergunta:question});
      addBubble('user',result.user);
      addBubble('assistant',result.answer,result.fontes,result.resposta_id);
      interactions=result.turns;
      summary.textContent='Você possui '+interactions+' interação(ões) nesta sessão.';
      resume.hidden=false;
      usage.textContent='Última resposta: '+(result.usage?.tokens_total??0)+' tokens';
      if (result.creditos_texto) renderCreditos(result.creditos_texto);
      input.value='';
      if (!semCreditos) input.focus({preventScroll:true});
    } catch(err) {
      showError(err.message);
      if (err.payload?.creditos_texto) renderCreditos(err.payload.creditos_texto);
    }
    finally {pending=false;sendButton.disabled=semCreditos;indicator.hidden=true;}
  });
  document.getElementById('new-chat').addEventListener('click', async () => {
    if (pending) return;
    const button=document.getElementById('new-chat');button.disabled=true;
    try {
      await post('limpar');
      emptyChat();
      if (!semCreditos) { clearError(); input.focus({preventScroll:true}); }
      input.value='';
    }
    catch(err){showError(err.message);}finally{button.disabled=false;}
  });
  const openHome = () => {if(!pending)switchView('inicio');};
  document.querySelector('[data-home]').addEventListener('click',(e)=>{e.preventDefault();openHome();});
  document.getElementById('back-home').addEventListener('click',openHome);
  resume.addEventListener('click',()=>switchView('chat'));
  window.addEventListener('popstate',()=>{
    const view=(new URL(location.href)).searchParams.get('view')==='chat'?'chat':'inicio';
    home.classList.toggle('is-hidden',view==='chat');
    chat.classList.toggle('is-hidden',view==='inicio');
    document.body.dataset.view=view;
  });
  if (document.body.dataset.view==='chat') requestAnimationFrame(()=>{conversation.scrollTop=conversation.scrollHeight;});
})();

// Define o favicon oficial (livro aberto vinho IESB) na aba do navegador
  const faviconSvg = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='8' fill='%23651420'/%3E%3Cpath d='M7 9h5a4 4 0 0 1 4 4v11a3 3 0 0 0-3-3H7zM25 9h-5a4 4 0 0 0-4 4v11a3 3 0 0 1 3-3h6z' fill='none' stroke='%23ffffff' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E";
  let linkIcon = document.querySelector("link[rel*='icon']");
  if (!linkIcon) {
    linkIcon = document.createElement('link');
    linkIcon.rel = 'icon';
    document.head.appendChild(linkIcon);
  }
  linkIcon.type = 'image/svg+xml';
  linkIcon.href = faviconSvg;