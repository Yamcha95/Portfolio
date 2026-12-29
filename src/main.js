import { createScene } from './scene.js';

(function(){
  "use strict";
  var reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var sections = Array.prototype.slice.call(document.querySelectorAll('section[data-section]'));
  var labels = ['Accueil','Expérience','Compétences','Projets','Parcours & contact'];
  var toggleBtn = document.getElementById('toggle3d');
  var toggleLabel = document.getElementById('toggle3dLabel');
  var classicBtn = document.getElementById('classicBtn');

  /* ---------- Side progress dots ---------- */
  var progressNav = document.getElementById('progressNav');
  var dotButtons = labels.map(function(label, i){
    var b = document.createElement('button');
    b.type = 'button';
    b.setAttribute('aria-label', 'Aller à la section ' + label);
    b.innerHTML = '<span>' + label + '</span><i></i>';
    if (i === 0) b.classList.add('active');
    b.addEventListener('click', function(){
      sections[i].scrollIntoView({ behavior: reduced ? 'auto' : 'smooth' });
    });
    progressNav.appendChild(b);
    return b;
  });
  var topLinks = Array.prototype.slice.call(document.querySelectorAll('#topNav a'));
  var activeIndex = 0;
  function setActive(i){
    if (i === activeIndex) return;
    activeIndex = i;
    dotButtons.forEach(function(b, j){ b.classList.toggle('active', j === i); });
    topLinks.forEach(function(a, j){ a.classList.toggle('active', j === i); });
  }

  /* ---------- Reveal on scroll ---------- */
  if ('IntersectionObserver' in window && !reduced){
    var io = new IntersectionObserver(function(entries){
      entries.forEach(function(e){
        if (e.isIntersecting){ e.target.classList.add('in'); io.unobserve(e.target); }
      });
    }, { threshold: 0.12, rootMargin: '0px 0px -6% 0px' });
    document.querySelectorAll('.rv:not(.in)').forEach(function(el){ io.observe(el); });
  } else {
    document.querySelectorAll('.rv').forEach(function(el){ el.classList.add('in'); });
  }

  /* ---------- Project card spotlight ---------- */
  document.querySelectorAll('.project').forEach(function(card){
    card.addEventListener('pointermove', function(e){
      var r = card.getBoundingClientRect();
      card.style.setProperty('--mx', ((e.clientX - r.left) / r.width * 100) + '%');
      card.style.setProperty('--my', ((e.clientY - r.top) / r.height * 100) + '%');
    });
  });

  /* ---------- Scroll progress (0 .. 4 across sections) ---------- */
  var centers = [];
  var tops = centers;
  function measure(){
    centers = tops = sections.map(function(s){ return s.getBoundingClientRect().top + window.scrollY; });
  }
  /* la camera change d'etape quand la section suivante entre a l'ecran (de 80 % a 15 % de sa hauteur) */
  function scrollProgress(){
    if (!centers.length) measure();
    var h = window.innerHeight, y = window.scrollY, p = 0;
    for (var i = 1; i < tops.length; i++) p += Math.min(1, Math.max(0, (0.8 * h - (tops[i] - y)) / (0.65 * h)));
    return p;
  }

  var ticking = false;
  window.addEventListener('scroll', function(){
    if (ticking) return;
    ticking = true;
    requestAnimationFrame(function(){ ticking = false; setActive(Math.round(scrollProgress())); });
  }, { passive: true });

  addEventListener('resize', measure); addEventListener('load', measure);
  if ('ResizeObserver' in window) new ResizeObserver(measure).observe(document.querySelector('main'));
  var scene3d = null;

  /* ---------- 3D on/off + classic mode ---------- */
  var threeOn = false;
  function applyThree(on){
    threeOn = on;
    document.body.classList.toggle('no3d', !on);
    toggleBtn.setAttribute('aria-pressed', String(on));
    toggleLabel.textContent = on ? '3D activée' : '3D désactivée';
    if (scene3d){ if (on) scene3d.start(); else scene3d.stop(); }
  }
  toggleBtn.addEventListener('click', function(){
    if (document.body.classList.contains('classic')) setClassic(false);
    applyThree(!threeOn);
  });

  function setClassic(on){
    document.body.classList.toggle('classic', on);
    classicBtn.setAttribute('aria-pressed', String(on));
    classicBtn.textContent = on ? 'Revenir au mode 3D' : 'Mode CV classique';
    if (on){
      if (scene3d) scene3d.stop();
      toggleBtn.setAttribute('aria-pressed', 'false');
      toggleLabel.textContent = '3D désactivée';
      threeOn = false;
    }
    requestAnimationFrame(measure);
  }
  classicBtn.addEventListener('click', function(){
    var on = !document.body.classList.contains('classic');
    setClassic(on);
    if (!on && scene3d) applyThree(true);
  });

  document.addEventListener('visibilitychange', function(){
    if (!scene3d) return;
    if (document.hidden) scene3d.stop();
    else if (threeOn && !document.body.classList.contains('classic')) scene3d.start();
  });

  /* chargement apres le premier affichage : le contenu apparait tout de suite */
  function unavailable(){
    document.body.classList.add('no3d', 'poster');
    toggleBtn.disabled = true; toggleBtn.setAttribute('aria-pressed', 'false'); toggleLabel.textContent = '3D indisponible';
  }
  toggleBtn.disabled = true; toggleLabel.textContent = 'Chargement 3D…';
  setTimeout(function(){
    createScene(document.getElementById('bg3d'), { base: 'assets/3d/', reduced: reduced, getProgress: scrollProgress, onProjectClick: function(id){
      var card = document.querySelector('[data-project="' + id + '"]'); if (!card) return;
      card.scrollIntoView({ behavior: reduced ? 'auto' : 'smooth', block: 'center' }); card.classList.add('flash'); setTimeout(function(){ card.classList.remove('flash'); }, 1600);
    } }).then(function(s){
      scene3d = s; toggleBtn.disabled = false; measure(); window.__scene3d = s;
      if (document.body.classList.contains('classic')) toggleLabel.textContent = '3D désactivée'; else applyThree(true);
      document.getElementById('bg3d').classList.add('ready');
    }).catch(function(e){ console.error(e); unavailable(); });
  }, 0);
  document.querySelectorAll('[data-project]').forEach(function(card){
    var id = card.getAttribute('data-project');
    ['pointerenter','focusin'].forEach(function(n){ card.addEventListener(n, function(){ if (scene3d) scene3d.highlight(id); }); });
    ['pointerleave','focusout'].forEach(function(n){ card.addEventListener(n, function(){ if (scene3d) scene3d.highlight(null); }); });
  });
})();

/* ---------- État GitHub en direct (API publique, sans token) ---------- */
(function(){
  "use strict";
  var API_URL = 'https://api.github.com/users/Yamcha95/repos?per_page=100';
  var ACTIVE_DAYS = 90; /* push plus récent que ça = « Actif », sinon « En pause » */

  /* Projet affiché -> noms de repo possibles sur github.com/Yamcha95.
     Si un repo privé/non publié devient public sous un de ces noms,
     sa carte se connecte automatiquement au prochain chargement. */
  var PROJECT_REPOS = {
    'carepathia': ['CarePathIA', 'CarePath-IA'],
    'locksafer': ['LockSafer', 'Lock-Safer'],
    'dashboard-alternance': ['Dashboard-Alternance'],
    'kzn-street': ['KZN-Street', 'KZNStreet'],
    'analyse-video-football': ['Analyse-video-football', 'AnalyseVideoFootball', 'Football-Video-Analysis'],
    'miaulis': ['Miaulis']
  };
  var LANG_COLORS = {
    'JavaScript':'#f1e05a','TypeScript':'#5aa2e0','Python':'#6cb3e8','PHP':'#8b9bdb',
    'Java':'#e0a458','HTML':'#f0836a','CSS':'#b18ae0','Dockerfile':'#9db8c4',
    'Dart':'#5fd4c4','Shell':'#a7f3d0','Vue':'#6ee7b7'
  };

  var summaryText = document.getElementById('ghSummaryText');
  var liveBadge = document.getElementById('ghLiveBadge');
  var liveDot = document.getElementById('ghLiveDot');
  var liveLabel = document.getElementById('ghLiveLabel');
  var refreshBtn = document.getElementById('ghRefresh');
  if (!summaryText || !refreshBtn) return;

  function plural(n, one, many){ return n + ' ' + (n > 1 ? many : one); }
  function relativeFr(date){
    var sec = Math.max(0, (Date.now() - date.getTime()) / 1000);
    if (sec < 90) return "à l'instant";
    var min = sec / 60;
    if (min < 60) return 'il y a ' + plural(Math.round(min), 'minute', 'minutes');
    var hours = min / 60;
    if (hours < 24) return 'il y a ' + plural(Math.round(hours), 'heure', 'heures');
    var days = hours / 24;
    if (days < 7) return 'il y a ' + plural(Math.round(days), 'jour', 'jours');
    if (days < 30) return 'il y a ' + plural(Math.round(days / 7), 'semaine', 'semaines');
    if (days < 365) return 'il y a ' + plural(Math.max(1, Math.round(days / 30.44)), 'mois', 'mois');
    var years = days / 365.25;
    if (years < 2) return 'il y a 1 an';
    return 'il y a ' + plural(Math.round(years), 'an', 'ans');
  }
  function dateFr(date){
    try {
      return date.toLocaleDateString('fr-FR', { day:'numeric', month:'short', year:'numeric' });
    } catch (e) { return date.toISOString().slice(0, 10); }
  }
  function timeFr(date){
    try {
      return date.toLocaleTimeString('fr-FR', { hour:'2-digit', minute:'2-digit' });
    } catch (e) { return ''; }
  }

  function setBadge(card, dotClass, label){
    var dot = card.querySelector('.gh-dot');
    var state = card.querySelector('.gh-state');
    if (dot) dot.className = 'gh-dot ' + dotClass;
    if (state) state.textContent = label;
  }

  function applyRepo(card, repo){
    var pushed = new Date(repo.pushed_at);
    var ageDays = (Date.now() - pushed.getTime()) / 86400000;
    var active = ageDays <= ACTIVE_DAYS;
    setBadge(card, active ? 'is-active' : 'is-pause', active ? 'Actif' : 'En pause');

    var lang = card.querySelector('.gh-lang');
    if (lang){
      if (repo.language){
        lang.hidden = false;
        lang.querySelector('i').style.background = LANG_COLORS[repo.language] || '#22d3ee';
        lang.querySelector('span').textContent = repo.language;
      } else {
        lang.hidden = true;
      }
    }
    var stars = card.querySelector('.gh-stars');
    if (stars){
      stars.hidden = false;
      stars.textContent = '★ ' + (repo.stargazers_count || 0);
      stars.title = plural(repo.stargazers_count || 0, 'étoile', 'étoiles') + ' sur GitHub';
    }
    var meta = card.querySelector('.gh-meta');
    if (meta){
      meta.textContent = 'Dernier push ' + relativeFr(pushed) + ' · ' + dateFr(pushed) +
        (repo.forks_count ? ' · ' + plural(repo.forks_count, 'fork', 'forks') : '');
      meta.title = 'Dernier push : ' + pushed.toLocaleString('fr-FR');
    }
    var link = card.querySelector('.gh-link');
    if (link && repo.html_url){
      link.href = repo.html_url;
      var label = link.querySelector('.gh-link-label');
      if (label) label.textContent = repo.full_name;
    }
  }

  function applyPrivate(card){
    setBadge(card, 'is-private', 'Repo privé / non publié');
    var lang = card.querySelector('.gh-lang'); if (lang) lang.hidden = true;
    var stars = card.querySelector('.gh-stars'); if (stars) stars.hidden = true;
    /* le lien et le texte statiques de la carte restent tels quels :
       profil GitHub, ou boutique pour Miaulis — jamais de lien cassé */
  }

  function applyUnavailable(){
    document.querySelectorAll('[data-project]').forEach(function(card){
      var aliases = PROJECT_REPOS[card.getAttribute('data-project')] || [];
      var knownPublic = aliases.some(function(name){
        return name === 'LockSafer' || name === 'Dashboard-Alternance';
      });
      if (knownPublic){
        setBadge(card, 'is-error', 'État GitHub indisponible');
        var meta = card.querySelector('.gh-meta');
        if (meta) meta.textContent = 'Impossible de joindre l\'API GitHub — le lien du repo reste actif.';
      }
      /* les projets non publiés gardent leur état statique honnête */
    });
    liveBadge.classList.add('is-error');
    liveDot.className = 'gh-dot is-error';
    liveLabel.textContent = 'Indisponible';
    summaryText.textContent = 'État GitHub indisponible pour le moment (réseau ou limite API) — les liens des projets restent actifs.';
  }

  function applySummary(repos){
    var latest = null;
    repos.forEach(function(repo){
      if (!latest || new Date(repo.pushed_at) > new Date(latest.pushed_at)) latest = repo;
    });
    var text = plural(repos.length, 'repo public', 'repos publics');
    if (latest){
      text += ' · dernier push ' + relativeFr(new Date(latest.pushed_at)) + ' (' + latest.name + ')';
    }
    text += ' · état récupéré à ' + timeFr(new Date());
    summaryText.textContent = text;
    liveBadge.classList.remove('is-error');
    var latestAge = latest ? (Date.now() - new Date(latest.pushed_at).getTime()) / 86400000 : Infinity;
    liveDot.className = 'gh-dot ' + (latestAge <= ACTIVE_DAYS ? 'is-active' : 'is-pause');
    liveLabel.textContent = 'En direct';
  }

  var loading = false;
  function loadGitHub(){
    if (loading) return;
    loading = true;
    refreshBtn.disabled = true;
    refreshBtn.classList.add('spinning');

    var controller = ('AbortController' in window) ? new AbortController() : null;
    var timer = controller ? setTimeout(function(){ controller.abort(); }, 9000) : null;

    fetch(API_URL, {
      headers: { 'Accept': 'application/vnd.github+json' },
      cache: 'no-store',
      signal: controller ? controller.signal : undefined
    }).then(function(res){
      if (!res.ok) throw new Error('GitHub API ' + res.status);
      return res.json();
    }).then(function(repos){
      if (!Array.isArray(repos)) throw new Error('Réponse GitHub inattendue');
      var byName = {};
      repos.forEach(function(repo){ byName[String(repo.name).toLowerCase()] = repo; });

      document.querySelectorAll('[data-project]').forEach(function(card){
        var aliases = PROJECT_REPOS[card.getAttribute('data-project')] || [];
        var repo = null;
        for (var i = 0; i < aliases.length && !repo; i++){
          repo = byName[aliases[i].toLowerCase()] || null;
        }
        if (repo) applyRepo(card, repo);
        else applyPrivate(card);
      });
      applySummary(repos);
    }).catch(function(){
      applyUnavailable();
    }).then(function(){
      if (timer) clearTimeout(timer);
      loading = false;
      refreshBtn.disabled = false;
      refreshBtn.classList.remove('spinning');
    });
  }

  refreshBtn.addEventListener('click', loadGitHub);
  loadGitHub();
})();
