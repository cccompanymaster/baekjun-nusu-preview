/* 누수탐지 사이트 — site.js (의존성 없음)
 * 1) 모바일 메뉴  2) 단면도 증상 선택  3) '신청서에 담기'  4) 상담 신청서 검증·전송
 * 5) 유입 경로 기록(광고 키워드를 신청서에 함께 보냄)  6) 전화·문자 클릭 측정 훅
 * 2026-12-04부터 상담 신청은 전화로 받아 페이지에 신청서가 없습니다. 3)·4)는 신청서가 있을 때만 동작합니다.
 */
(function () {
  'use strict';

  /* ---------- 설정: 신청서를 받을 주소 ----------
   * 비워 두면 전송 없이 완료 페이지로 이동합니다(시험용).
   * 예) Formspree: 'https://formspree.io/f/xxxxxxx'  /  Google Apps Script 웹앱 URL  /  자체 서버 API
   */
  var FORM_ENDPOINT = '';

  /* ---------- 측정 훅: GA4·Google Ads·네이버 등을 붙이면 여기서 함께 보냅니다 ---------- */
  function track(name, params) {
    params = params || {};
    try {
      window.dataLayer = window.dataLayer || [];
      window.dataLayer.push(Object.assign({ event: name }, params));
      if (typeof window.gtag === 'function') window.gtag('event', name, params);
    } catch (_) {}
  }
  document.addEventListener('click', function (e) {
    var a = e.target.closest('[data-track]');
    if (a) track(a.getAttribute('data-track').indexOf('call') === 0 ? 'phone_click' : 'cta_click', { position: a.getAttribute('data-track') });
  });

  /* ---------- 1) 모바일 메뉴 ---------- */
  var menuBtn = document.querySelector('.hdr__menu');
  var menu = document.getElementById('menu');
  if (menuBtn && menu) {
    var setMenu = function (open) {
      menu.classList.toggle('is-open', open);
      menuBtn.setAttribute('aria-expanded', open ? 'true' : 'false');
      menuBtn.setAttribute('aria-label', open ? '메뉴 닫기' : '메뉴 열기');
    };
    menuBtn.addEventListener('click', function () { setMenu(!menu.classList.contains('is-open')); });
    menu.addEventListener('click', function (e) { if (e.target.closest('a')) setMenu(false); });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && menu.classList.contains('is-open')) { setMenu(false); menuBtn.focus(); } });
  }

  /* ---------- 카카오톡 주소가 아직 없을 때의 안내 (CONFIG kakao_url을 채우면 링크로 바뀌어 쓰이지 않음) ---------- */
  var kakao = document.querySelector('[data-kakao-pending]');
  var kakaoMsg = document.querySelector('.side__msg');
  if (kakao && kakaoMsg) {
    var kakaoTimer;
    kakao.addEventListener('click', function () {
      kakaoMsg.textContent = '카카오톡 상담은 준비 중입니다. 전화로 문의해 주세요.';
      clearTimeout(kakaoTimer);
      kakaoTimer = setTimeout(function () { kakaoMsg.textContent = ''; }, 5000);
    });
  }

  /* ---------- 2) 단면도 증상 선택 ---------- */
  var dataEl = document.getElementById('symptom-data');
  var DATA = dataEl ? JSON.parse(dataEl.textContent) : {};
  var keys = Object.keys(DATA);
  var panelT = document.getElementById('panel-t');
  var panelC = document.getElementById('panel-c');
  var panelF = document.getElementById('panel-f');
  var panelForm = document.getElementById('panel-form');
  var panelMore = document.getElementById('panel-more');
  var panelImg = document.getElementById('panel-img');
  function select(key, focusPanel) {
    var d = DATA[key]; if (!d || !panelT) return;
    panelT.textContent = d.title;
    if (panelImg && d.img) {
      panelImg.srcset = d.img + '-480.webp 480w, ' + d.img + '-800.webp 800w';
      panelImg.src = d.img + '-480.webp';
      panelImg.alt = d.alt || '';
    }
    panelC.innerHTML = '';
    d.causes.forEach(function (c) { var li = document.createElement('li'); li.textContent = c; panelC.appendChild(li); });
    panelF.textContent = d.first;
    if (panelForm) panelForm.setAttribute('data-issue', key); // 신청서를 쓸 때만 있음
    panelMore.setAttribute('href', '#s-' + key);
    document.querySelectorAll('.picks button').forEach(function (b) { b.setAttribute('aria-pressed', b.dataset.key === key ? 'true' : 'false'); });
    document.querySelectorAll('.spot').forEach(function (s) { if (s.dataset.key === key) s.setAttribute('aria-current', 'true'); else s.removeAttribute('aria-current'); });
    if (focusPanel) panelT.scrollIntoView({ block: 'nearest', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
  }
  // 방문자가 직접 고를 때만 측정한다
  function choose(key, focusPanel) { select(key, focusPanel); track('symptom_select', { symptom: key }); }
  document.querySelectorAll('.picks button').forEach(function (b) { b.addEventListener('click', function () { choose(b.dataset.key); }); });
  document.querySelectorAll('.spot').forEach(function (s) {
    s.addEventListener('click', function (e) { e.preventDefault(); choose(s.dataset.key, true); });
  });
  if (keys.length) select(keys[0]); // 첫 화면 표시용이라 측정하지 않음

  /* ---------- 3) '신청서에 담기' / '이 증상으로 상담 신청' ---------- */
  var form = document.getElementById('consult-form');
  document.addEventListener('click', function (e) {
    var a = e.target.closest('[data-issue]');
    if (!a || !form) return;
    var sel = form.querySelector('#f-issue');
    sel.value = a.getAttribute('data-issue');
    clearError(sel);
    setTimeout(function () { form.querySelector('#f-phone').focus({ preventScroll: true }); }, 450);
  });

  /* ---------- 5) 유입 경로 기록 ---------- */
  try {
    var q = new URLSearchParams(location.search);
    var src = {};
    ['utm_source', 'utm_medium', 'utm_campaign', 'utm_term', 'gclid', 'n_keyword', 'n_media', 'n_query'].forEach(function (k) { if (q.get(k)) src[k] = q.get(k); });
    if (document.referrer && document.referrer.indexOf(location.host) === -1) src.referrer = document.referrer.slice(0, 200);
    if (Object.keys(src).length) sessionStorage.setItem('lead_source', JSON.stringify(src));
    if (!sessionStorage.getItem('lead_landing')) sessionStorage.setItem('lead_landing', location.pathname + location.search);
  } catch (_) {}

  /* ---------- 4) 상담 신청서 ---------- */
  if (!form) return;
  var phone = form.querySelector('#f-phone');
  var status = document.getElementById('form-status');
  var submit = form.querySelector('button[type="submit"]');

  phone.addEventListener('input', function () {
    var d = phone.value.replace(/\D/g, '');
    var a = d.slice(0, 2) === '02' ? 2 : 3; // 서울(02)만 앞자리가 두 자리
    d = d.slice(0, a + 8);
    phone.value = d.length <= a ? d : d.length < a + 5 ? d.slice(0, a) + '-' + d.slice(a) : d.slice(0, a) + '-' + d.slice(a, d.length - 4) + '-' + d.slice(-4);
  });

  var rules = {
    'f-phone': function (el) { return /^0\d{1,2}-?\d{3,4}-?\d{4}$/.test(el.value.trim()); },
    'f-area': function (el) { return el.value.trim().length >= 2; },
    'f-issue': function (el) { return !!el.value; },
    'f-agree': function (el) { return el.checked; }
  };
  function errEl(el) { return document.getElementById('e-' + el.id.replace('f-', '')); }
  function showError(el) {
    el.setAttribute('aria-invalid', 'true');
    var box = el.closest('.field'); if (box) box.classList.add('has-error');
    var e = errEl(el); if (e) e.style.display = 'block';
  }
  function clearError(el) {
    el.removeAttribute('aria-invalid');
    var box = el.closest('.field'); if (box) box.classList.remove('has-error');
    var e = errEl(el); if (e) e.style.display = '';
  }
  Object.keys(rules).forEach(function (id) {
    var el = document.getElementById(id);
    el.addEventListener('blur', function () { if (el.value || el.type === 'checkbox') { rules[id](el) ? clearError(el) : showError(el); } });
    el.addEventListener('change', function () { if (rules[id](el)) clearError(el); });
    el.addEventListener('input', function () { if (el.getAttribute('aria-invalid') && rules[id](el)) clearError(el); });
  });

  form.addEventListener('submit', function (e) {
    e.preventDefault();
    var firstBad = null;
    Object.keys(rules).forEach(function (id) {
      var el = document.getElementById(id);
      if (rules[id](el)) clearError(el); else { showError(el); firstBad = firstBad || el; }
    });
    if (firstBad) { firstBad.focus(); status.className = 'form__status is-error'; status.textContent = '빠진 항목을 확인해 주세요.'; return; }
    if (form.website.value) return; // 스팸 방지용 숨김 칸

    var data = {};
    new FormData(form).forEach(function (v, k) { data[k] = v; });
    try { data.source = sessionStorage.getItem('lead_source') || ''; data.landing = sessionStorage.getItem('lead_landing') || ''; } catch (_) {}
    delete data.website;

    submit.disabled = true; submit.textContent = '보내는 중…';
    status.className = 'form__status'; status.textContent = '';
    var done = function () { track('generate_lead', { symptom: data.issue }); location.assign('/thanks.html'); };
    if (!FORM_ENDPOINT) { setTimeout(done, 300); return; }
    fetch(FORM_ENDPOINT, { method: 'POST', headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' }, body: JSON.stringify(data) })
      .then(function (r) { if (!r.ok) throw new Error(); done(); })
      .catch(function () {
        submit.disabled = false; submit.textContent = '상담 신청하기';
        status.className = 'form__status is-error';
        status.textContent = '신청서를 보내지 못했습니다. 잠시 뒤 다시 보내거나 전화로 문의해 주세요.';
      });
  });
})();

