'use strict';
(() => {
  const home = document.getElementById('page-home');
  const chat = document.getElementById('page-chat');
  if (!home || !chat) return;  // Tela de autenticação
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
  let pending = false;
  let semCreditos = false;
  let interactions = conversation.querySelectorAll('.user-row').length;

  function switchView(which, replace = false) {
    const isChat = which === 'chat';
    home.classList.toggle('is-hidden', isChat);
    chat.classList.toggle('is-hidden', !isChat);
    document.body.dataset.view = isChat ? 'chat' : 'inicio';
    const url = new URL(location.href);
    if (isChat) url.searchParams.set('view', 'chat');
    else url.searchParams.delete('view');
    history[replace ? 'replaceState' : 'pushState']({view:which}, '', url.pathname + url.search);
    // Não utiliza scrollIntoView com efeito suave: evita tremidas.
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
      // O erro leva a resposta junto: sem créditos, ela traz o saldo zerado
      const error = Error(payload.error || 'Falha na comunicação.');
      error.payload = payload;
      throw error;
    }
    return payload;
  }
  function addBubble(role, text, fontes) {
    const empty = document.getElementById('empty-chat');
    if (empty) empty.remove();
    const row = document.createElement('div');
    row.className = 'bubble-row ' + (role==='user'?'user-row':'assistant-row');
    const bubble = document.createElement('div');
    bubble.className = 'bubble';
    const heading = document.createElement('strong');
    heading.textContent = role==='user'?'Você':'Tutor IESB';
    const content = document.createElement('div');
    // conteúdo Bedrock nunca é inserido como HTML: o markdown.js monta só nós de texto
    if (role === 'assistant' && window.renderMarkdown) window.renderMarkdown(content, text, fontes);
    else content.textContent = text;
    bubble.append(heading,content);
    row.append(bubble);
    conversation.append(row);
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
  document.getElementById('start-form').addEventListener('submit', async (e) => {
    e.preventDefault(); if (pending) return;
    const button=e.currentTarget.querySelector('button[type="submit"]');
    const form=new FormData(e.currentTarget);
    button.disabled=true;
    try {
      const result=await post('iniciar',{objetivo:form.get('objetivo'),modo:form.get('modo')});
      document.getElementById('active-objective').textContent=result.objetivo;
      document.getElementById('active-mode').textContent=result.modo;
      emptyChat();
      if (!semCreditos) clearError();
      switchView('chat');
      if (!semCreditos) input.focus({preventScroll:true});
    } catch (err) { alert('Não foi possível iniciar: '+err.message); }
    finally {button.disabled=false;}
  });
  document.getElementById('chat-form').addEventListener('submit', async (e) => {
    e.preventDefault(); if (pending || semCreditos) return;
    const question=input.value.trim(); if (!question) return;
    pending=true; sendButton.disabled=true; indicator.hidden=false; clearError();
    try {
      const result=await post('enviar',{pergunta:question});
      addBubble('user',result.user);
      addBubble('assistant',result.answer,result.fontes);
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