/* Mesure d'audience Google (Tag Manager GTM-K9DRJZ2P), chargée seulement après accord du visiteur. */
(function(){
  var ID='GTM-K9DRJZ2P',K='pda-consent';
  function get(){try{return localStorage.getItem(K)}catch(e){return null}}
  function set(v){try{localStorage.setItem(K,v)}catch(e){}}
  var loaded=false;
  function load(){
    if(loaded)return;loaded=true;
    window.dataLayer=window.dataLayer||[];
    window.dataLayer.push({'gtm.start':new Date().getTime(),event:'gtm.js'});
    var s=document.createElement('script');s.async=true;s.src='https://www.googletagmanager.com/gtm.js?id='+ID;
    document.head.appendChild(s);
  }
  function en(){return (document.documentElement.lang||'').slice(0,2)==='en'}
  function banner(){
    if(document.getElementById('ck'))return;
    var E=en(),d=document.createElement('div');d.id='ck';d.setAttribute('role','dialog');d.setAttribute('aria-label',E?'Cookies':'Cookies');
    d.innerHTML='<p>'+(E?'We use Google Analytics to measure the audience of this site. Its cookies are only set if you agree.':'Nous utilisons Google Analytics pour mesurer l\u2019audience du site. Ses cookies ne sont déposés qu\u2019avec votre accord.')+'</p>'+
      '<div><button type="button" data-c="n">'+(E?'Decline':'Refuser')+'</button><button type="button" data-c="y">'+(E?'Accept':'Accepter')+'</button></div>';
    var st=document.createElement('style');
    st.textContent='#ck{position:fixed;z-index:9999;left:16px;right:16px;bottom:16px;max-width:620px;margin:0 auto;background:#111;color:#f3f1e8;border:2px solid #ffd400;border-radius:16px;padding:14px 16px;display:flex;gap:14px;align-items:center;flex-wrap:wrap;font:500 14px/1.45 Inter,system-ui,sans-serif;box-shadow:0 10px 30px rgba(0,0,0,.35)}#ck p{margin:0;flex:1 1 260px}#ck div{display:flex;gap:8px}#ck button{font:inherit;font-weight:800;padding:8px 16px;border-radius:999px;border:2px solid #f3f1e8;background:none;color:#f3f1e8;cursor:pointer}#ck button[data-c=y]{background:#ffd400;border-color:#ffd400;color:#111}';
    d.appendChild(st);
    d.addEventListener('click',function(e){var b=e.target.closest('button');if(!b)return;var v=b.getAttribute('data-c');set(v);d.remove();if(v==='y')load();});
    document.body.appendChild(d);
  }
  window.pdaCookies=function(){try{localStorage.removeItem(K)}catch(e){}var o=document.getElementById('ck');if(o)o.remove();banner();};
  var c=get();
  if(c==='y')load();
  else if(c!=='n'){if(document.body)banner();else document.addEventListener('DOMContentLoaded',banner);}
})();
