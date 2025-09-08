(function(){
  const gridEl = document.getElementById('grid');
  const rows = parseInt(gridEl.dataset.rows, 10);
  const cols = parseInt(gridEl.dataset.cols, 10);

  // Cache 2D de celdas: O(1) acceso sin querySelector
  const cellMatrix = Array.from({length: rows}, () => Array(cols).fill(null));
  gridEl.querySelectorAll('.cell').forEach(el => {
    const r = parseInt(el.dataset.r, 10);
    const c = parseInt(el.dataset.c, 10);
    cellMatrix[r][c] = el;
  });

  const wordList = document.getElementById('word-list');
  const scoreEl = document.getElementById('score');
  const foundCountEl = document.getElementById('found-count');
  const timerEl = document.getElementById('timer');
  const finishBtn = document.getElementById('finish-btn');

  // Timer con limpieza rigurosa
  let seconds = 0;
  let tick = setInterval(() => { seconds += 1; timerEl.textContent = seconds; }, 1000);
  function stopTimer(){
    if (tick){ clearInterval(tick); tick = null; }
  }
  document.addEventListener('visibilitychange', ()=>{ if (document.hidden) stopTimer(); });
  window.addEventListener('beforeunload', stopTimer);

  // Selección en línea
  let selecting = false;
  let start = null;       // [r,c]
  let lastHover = null;   // [r,c] para no recalcular igual
  let path = [];

  function same(a,b){ return a && b && a[0]===b[0] && a[1]===b[1]; }

  function paintPath(p, clsAdd, clsRemove){
    // Limpia
    if (clsRemove){
      for (let i=0;i<rows;i++) for (let j=0;j<cols;j++){
        cellMatrix[i][j].classList.remove(clsRemove);
      }
    }
    // Pinta
    p.forEach(([r,c]) => cellMatrix[r][c].classList.add(clsAdd));
  }

  function linePath(a,b){
    const dr = Math.sign(b[0]-a[0]);
    const dc = Math.sign(b[1]-a[1]);
    if (dr===0 && dc===0) return [a];
    if (!(dr===0 || dc===0 || Math.abs(dr)===Math.abs(dc))) return null;
    const p = [];
    let r=a[0], c=a[1];
    p.push([r,c]);
    while (!(r===b[0] && c===b[1])){ r+=dr; c+=dc; p.push([r,c]); }
    return p;
  }

  function lettersFrom(p){
    let s = '';
    for (const [r,c] of p){ s += cellMatrix[r][c].textContent.trim().toUpperCase(); }
    return s;
  }

  // Pointer events (mejor que mouse+touch separados)
  gridEl.addEventListener('pointerdown', e=>{
    const t = e.target.closest('.cell');
    if (!t) return;
    selecting = true;
    start = [parseInt(t.dataset.r,10), parseInt(t.dataset.c,10)];
    lastHover = start;
    path = [start];
    paintPath(path, 'active', 'active');
    e.preventDefault();
  });

  gridEl.addEventListener('pointermove', e=>{
    if (!selecting || !start) return;
    const t = e.target.closest('.cell');
    if (!t) return;
    const cur = [parseInt(t.dataset.r,10), parseInt(t.dataset.c,10)];
    if (same(cur,lastHover)) return; // no recalcular si misma celda
    lastHover = cur;
    const p = linePath(start, cur);
    if (!p) return;
    path = p;
    paintPath(path, 'active', 'active');
  });

  function clearActive(){
    for (let i=0;i<rows;i++) for (let j=0;j<cols;j++){
      cellMatrix[i][j].classList.remove('active');
    }
  }

  async function trySubmitPath(){
    if (!path || path.length===0) return;
    const letters = lettersFrom(path);
    try{
      const form = new URLSearchParams();
      form.set('play_token', SOPA.playToken);
      form.set('word', letters);
      form.set('path', JSON.stringify(path));
      const res = await fetch(SOPA.foundUrl, {
        method: 'POST',
        headers: {'X-CSRFToken': SOPA.csrfToken, 'Content-Type': 'application/x-www-form-urlencoded'},
        body: form.toString()
      });
      const data = await res.json();
      if (data.ok){
        // pintar confirmado
        path.forEach(([r,c]) => {
          const el = cellMatrix[r][c];
          el.classList.remove('active');
          el.classList.add('confirmed');
        });
        scoreEl.textContent = data.new_score;
        foundCountEl.textContent = data.found_count;

        const w = letters, wr = letters.split('').reverse().join('');
        const li = wordList.querySelector(`li[data-word="${w}"], li[data-word="${wr}"]`);
        if (li) li.classList.add('found');

        if (parseInt(foundCountEl.textContent,10) >= SOPA.totalWords) finalize();
      } else {
        clearActive();
      }
    }catch(_){ clearActive(); }
  }

  function resetSelection(){
    selecting = false;
    start = null;
    lastHover = null;
    path = [];
  }

  gridEl.addEventListener('pointerup', async ()=>{
    if (!selecting) return;
    await trySubmitPath();
    resetSelection();
  });
  gridEl.addEventListener('pointercancel', ()=>{ resetSelection(); clearActive(); });

  async function finalize(){
    stopTimer();
    finishBtn.disabled = true;
    try{
      const form = new URLSearchParams();
      form.set('play_token', SOPA.playToken);
      form.set('seconds', String(seconds));
      const res = await fetch(SOPA.finishUrl, {
        method: 'POST',
        headers: {'X-CSRFToken': SOPA.csrfToken, 'Content-Type': 'application/x-www-form-urlencoded'},
        body: form.toString()
      });
      const data = await res.json();
      if (data.ok){
        alert(`¡Listo! Puntaje: ${data.score} — Tiempo: ${data.seconds}s`);
        window.location.href = SOPA.leaderboardUrl;
      }
    }catch(_){}
  }
  finishBtn.addEventListener('click', finalize);
})();
