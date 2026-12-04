#pragma once
// Provisioning page locale catalog: English default, explicit Chinese selection.
inline constexpr const char* kLocalConfigPage =
    R"HTML(<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Passport setup</title>
<select id="language" aria-label="Language"><option value="en">English</option><option value="zh">简体中文</option></select>
<h1 data-key="title"></h1><p data-key="intro"></p><form id="form">
<label><span data-key="url"></span><input id="url" required placeholder="ws://192.168.1.9:18791/xiaozhi/v1/"></label><br>
<label><span data-key="token"></span><input id="token" type="password" required minlength="24" maxlength="128" autocomplete="off"></label><br>
<button data-key="save"></button></form><p id="result"></p>
<script>
const catalogs={en:{title:'Connect your computer',intro:'Save the computer connection here, then configure Wi-Fi.',url:'Backend URL',token:'Device token',save:'Save',saved:'Saved. Configure Wi-Fi at http://192.168.4.1',invalid:'Invalid settings. Check the URL and device token.'},zh:{title:'连接电脑',intro:'先在这里保存电脑连接设置，再配置 Wi-Fi。',url:'后端地址',token:'设备令牌',save:'保存',saved:'已保存，请到 http://192.168.4.1 配置 Wi-Fi。',invalid:'配置无效，请检查地址和设备令牌。'}};
const language=document.getElementById('language');
function render(){const strings=catalogs[language.value]||catalogs.en;document.documentElement.lang=language.value;document.querySelectorAll('[data-key]').forEach(e=>e.textContent=strings[e.dataset.key]||catalogs.en[e.dataset.key]);document.title=strings.title;}
language.onchange=render;render();
document.getElementById('form').onsubmit=async e=>{e.preventDefault();let ok=false;try{const r=await fetch('/save',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({url:document.getElementById('url').value,token:document.getElementById('token').value,nonce:'NONCE_PLACEHOLDER'})});ok=r.ok;}catch{}document.getElementById('result').textContent=catalogs[language.value][ok?'saved':'invalid'];};
</script></html>)HTML";
