"""生成自包含的官网详情页 site/index.html

图片和图标全部 base64 内嵌，单个 HTML 拷到哪都能看。
截图更新后重新跑一次这个脚本即可。

用法：python tools/build_site.py
"""
import base64
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "site", "index.html")
SHOTS = os.path.join(ROOT, "tools", "shots")
ASSETS = os.path.join(ROOT, "assets")


def b64(path):
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode("ascii")


def img(path):
    return "data:image/png;base64," + b64(path)


HTML = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>PCBoost — 看得见的性能，管得住的电脑</title>
<meta name="description" content="本机自用的 Windows 性能监控与优化工具。实时硬件监控、垃圾清理、进程调优、开机启动与服务管理，自身仅占用整机 0.25%。">
<link rel="canonical" href="https://su995.github.io/PCBoost/">
<link rel="icon" href="__FAVICON__">
<style>
:root{
  --bg:#0b0b10; --bg2:#101017; --card:#16161e; --card2:#1b1b25;
  --line:rgba(255,255,255,.075); --line2:rgba(255,255,255,.12);
  --tx:#e9eef5; --tx2:#9aa3b2; --tx3:#697283;
  --blue:#3b8cff; --blue2:#6ea8ff; --green:#3ecf8e; --orange:#f0a742; --red:#f2636e;
  --r:16px;
}
*{box-sizing:border-box;margin:0;padding:0}
html{scroll-behavior:smooth}
body{
  background:var(--bg); color:var(--tx); min-height:100vh;
  font-family:Inter,-apple-system,BlinkMacSystemFont,"Segoe UI","Microsoft YaHei UI",sans-serif;
  font-size:15px; line-height:1.7; -webkit-font-smoothing:antialiased;
  overflow-x:hidden;
}
a{color:inherit;text-decoration:none}
img{display:block;max-width:100%}
button{font:inherit;cursor:pointer;border:0;background:none;color:inherit}

/* ---------- 背景 ---------- */
.bg{position:fixed;inset:0;z-index:-2;pointer-events:none;
  background:
    radial-gradient(900px 560px at 78% -8%,rgba(59,140,255,.16),transparent 62%),
    radial-gradient(700px 480px at 8% 12%,rgba(62,207,142,.075),transparent 60%),
    radial-gradient(800px 600px at 50% 108%,rgba(120,90,255,.07),transparent 65%),
    var(--bg);
}
.grid{position:fixed;inset:0;z-index:-1;pointer-events:none;opacity:.35;
  background-image:linear-gradient(rgba(255,255,255,.027) 1px,transparent 1px),
                   linear-gradient(90deg,rgba(255,255,255,.027) 1px,transparent 1px);
  background-size:64px 64px;
  mask-image:linear-gradient(to bottom,#000 0,transparent 78%);
  -webkit-mask-image:linear-gradient(to bottom,#000 0,transparent 78%);
}
.wrap{max-width:1140px;margin:0 auto;padding:0 28px}

/* ---------- 导航 ---------- */
header{position:sticky;top:0;z-index:50;
  background:rgba(11,11,16,.78);backdrop-filter:blur(18px);-webkit-backdrop-filter:blur(18px);
  border-bottom:1px solid var(--line)}
.nav{height:66px;display:flex;align-items:center;gap:14px}
.brand{display:flex;align-items:center;gap:11px;font-weight:700;font-size:17px;letter-spacing:.2px}
.brand img{width:31px;height:31px;border-radius:8px}
.brand span{background:linear-gradient(92deg,#fff,#9dc2ff);-webkit-background-clip:text;background-clip:text;color:transparent}
.nav-links{margin-left:auto;display:flex;align-items:center;gap:30px;font-size:13.5px;color:var(--tx2)}
.nav-links a{transition:color .2s}
.nav-links a:hover{color:var(--tx)}
.nav-cta{padding:8px 17px;border:1px solid var(--line2);border-radius:9px;color:var(--tx);
  font-size:13px;font-weight:600;transition:.2s}
.nav-cta:hover{border-color:var(--blue);background:rgba(59,140,255,.1)}

/* ---------- Hero ---------- */
.hero{padding:88px 0 70px;display:grid;grid-template-columns:1.08fr .92fr;gap:58px;align-items:center}
.badge{display:inline-flex;align-items:center;gap:9px;padding:6px 13px;border-radius:99px;
  background:rgba(62,207,142,.09);border:1px solid rgba(62,207,142,.22);
  color:#8fe3bd;font-size:12px;font-weight:600;letter-spacing:.3px}
.badge i{width:6px;height:6px;border-radius:50%;background:var(--green);box-shadow:0 0 10px var(--green)}
h1{font-size:clamp(38px,4.4vw,60px);line-height:1.14;letter-spacing:-1.6px;margin:24px 0 20px;font-weight:750}
h1 em{font-style:normal;background:linear-gradient(100deg,#6ea8ff 5%,#a78bfa 52%,#3ecf8e 98%);
  -webkit-background-clip:text;background-clip:text;color:transparent}
.lede{font-size:16.5px;color:var(--tx2);max-width:520px;line-height:1.85}
.lede b{color:var(--tx);font-weight:600}
.actions{display:flex;gap:13px;margin-top:34px;flex-wrap:wrap}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:9px;
  padding:13px 24px;border-radius:11px;font-size:14px;font-weight:650;transition:.22s}
.btn-primary{background:linear-gradient(135deg,#3b8cff,#2f6fe0);color:#fff;
  box-shadow:0 8px 28px rgba(59,140,255,.28)}
.btn-primary:hover{transform:translateY(-2px);box-shadow:0 12px 36px rgba(59,140,255,.42)}
.btn-ghost{border:1px solid var(--line2);background:rgba(255,255,255,.025);color:var(--tx)}
.btn-ghost:hover{border-color:var(--blue);background:rgba(59,140,255,.08)}
.btn svg{width:16px;height:16px;flex:none}
.hint{margin-top:15px;font-size:12px;color:var(--tx3)}
.hint code{font-family:ui-monospace,Consolas,monospace;color:var(--tx2);background:rgba(255,255,255,.05);
  padding:2px 7px;border-radius:5px;font-size:11.5px}

/* Hero 右侧仪表 */
.hero-visual{position:relative;display:flex;justify-content:center}
.glow{position:absolute;width:380px;height:380px;border-radius:50%;
  background:radial-gradient(circle,rgba(59,140,255,.19),transparent 68%);filter:blur(18px)}
.dash{position:relative;width:100%;max-width:420px;background:linear-gradient(160deg,#1a1a24,#121219);
  border:1px solid var(--line2);border-radius:22px;padding:26px 28px 24px;
  box-shadow:0 30px 80px rgba(0,0,0,.5),inset 0 1px 0 rgba(255,255,255,.05)}
.dash-top{display:flex;align-items:center;justify-content:space-between;
  font-size:12px;color:var(--tx3);margin-bottom:22px}
.live{display:flex;align-items:center;gap:7px;color:var(--green)}
.live i{width:6px;height:6px;border-radius:50%;background:var(--green);animation:pulse 1.8s infinite}
@keyframes pulse{0%,100%{opacity:1;box-shadow:0 0 0 0 rgba(62,207,142,.5)}50%{opacity:.6;box-shadow:0 0 0 6px rgba(62,207,142,0)}}
.gauges{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;text-align:center}
.gauge{position:relative;height:112px;display:flex;align-items:center;justify-content:center}
.gauge svg{position:absolute;inset:0;width:100%;height:100%;transform:rotate(-90deg)}
.gauge circle{fill:none;stroke-width:6;stroke-linecap:round}
.gauge .track{stroke:#2b2b36}
.gauge .val{fill:none;stroke-dasharray:251;stroke-dashoffset:251;
  animation:fill 1.6s cubic-bezier(.2,.8,.2,1) .35s forwards}
@keyframes fill{to{stroke-dashoffset:var(--off)}}
.gauge .num{position:relative;font-size:19px;font-weight:700;letter-spacing:-.5px}
.gauge .num small{font-size:11px;font-weight:500;color:var(--tx3);display:block;margin-top:1px}
.gauge.c1 .val{stroke:var(--blue)} .gauge.c2 .val{stroke:var(--green)} .gauge.c3 .val{stroke:var(--orange)}
.dash-rows{margin-top:22px;border-top:1px solid var(--line);padding-top:14px;display:grid;gap:10px}
.dash-row{display:flex;align-items:center;gap:10px;font-size:12px;color:var(--tx2)}
.dash-row span:first-child{width:64px;color:var(--tx3)}
.bar{flex:1;height:5px;border-radius:9px;background:#292933;overflow:hidden}
.bar i{display:block;height:100%;border-radius:9px;background:linear-gradient(90deg,var(--blue),var(--blue2));
  width:0;animation:grow 1.4s ease-out .6s forwards}
@keyframes grow{to{width:var(--w)}}
.dash-row b{width:42px;text-align:right;color:var(--tx);font-weight:600;font-size:11.5px}

/* ---------- 数据条 ---------- */
.stats{border-top:1px solid var(--line);border-bottom:1px solid var(--line);
  background:rgba(255,255,255,.014)}
.stats-grid{display:grid;grid-template-columns:repeat(4,1fr)}
.stat{padding:30px 10px;text-align:center;border-right:1px solid var(--line)}
.stat:last-child{border:0}
.stat strong{display:block;font-size:30px;font-weight:750;letter-spacing:-1px;
  background:linear-gradient(100deg,#fff,#9dc2ff);-webkit-background-clip:text;background-clip:text;color:transparent}
.stat span{display:block;font-size:12.5px;color:var(--tx2);margin-top:4px}

/* ---------- 通用 section ---------- */
section{padding:92px 0}
.sec-head{text-align:center;margin-bottom:48px}
.kicker{font-size:11.5px;font-weight:700;letter-spacing:2.4px;color:var(--blue);text-transform:uppercase}
h2{font-size:clamp(28px,3vw,40px);letter-spacing:-1px;line-height:1.25;margin:13px 0 13px;font-weight:720}
.sec-head p{color:var(--tx2);max-width:610px;margin:0 auto;font-size:15px}
.reveal{opacity:0;transform:translateY(22px);transition:opacity .65s ease,transform .65s ease}
.reveal.on{opacity:1;transform:none}

/* ---------- 截图 tab ---------- */
.tabs{display:flex;justify-content:center;gap:8px;flex-wrap:wrap;margin-bottom:26px}
.tab{padding:9px 18px;border-radius:9px;border:1px solid var(--line);background:rgba(255,255,255,.02);
  color:var(--tx2);font-size:13px;font-weight:600;transition:.2s}
.tab:hover{color:var(--tx);border-color:var(--line2)}
.tab.on{color:#fff;background:rgba(59,140,255,.16);border-color:rgba(59,140,255,.5)}
.shot-box{position:relative;border:1px solid var(--line2);border-radius:18px;overflow:hidden;
  background:#15151d;box-shadow:0 30px 90px rgba(0,0,0,.5)}
.shot-bar{height:38px;display:flex;align-items:center;gap:7px;padding:0 16px;
  border-bottom:1px solid var(--line);background:#191922}
.shot-bar i{width:9px;height:9px;border-radius:50%}
.shot-bar i:nth-child(1){background:#ff5f57}.shot-bar i:nth-child(2){background:#febc2e}.shot-bar i:nth-child(3){background:#28c840}
.shot-bar span{margin-left:auto;font-size:11px;color:var(--tx3)}
.shot-img{display:none;line-height:0}
.shot-img.on{display:block;animation:fade .35s ease}
@keyframes fade{from{opacity:0;transform:scale(.995)}to{opacity:1;transform:none}}
.shot-cap{text-align:center;color:var(--tx3);font-size:12.5px;margin-top:16px}
.mini-show{display:flex;align-items:center;justify-content:center;gap:34px;margin-top:34px;padding:22px 26px;border:1px solid var(--line2);border-radius:16px;background:rgba(255,255,255,.02)}
.mini-shot{flex:0 0 auto;line-height:0}
.mini-shot img{width:210px;border-radius:12px;box-shadow:0 14px 36px rgba(0,0,0,.5)}
.mini-copy{max-width:520px;text-align:left}
.mini-copy h3{margin:8px 0 10px;font-size:20px}
.mini-copy p{margin:0;color:var(--tx2);font-size:14px;line-height:1.8}
@media(max-width:760px){.mini-show{flex-direction:column;text-align:center}.mini-copy{text-align:center}}

/* ---------- 性能 ---------- */
.perf{display:grid;grid-template-columns:.92fr 1.08fr;gap:54px;align-items:center}
.compare{display:grid;gap:24px}
.cmp-item .top{display:flex;justify-content:space-between;align-items:baseline;font-size:13px;margin-bottom:9px}
.cmp-item .top b{font-size:19px;font-weight:750;letter-spacing:-.4px}
.cmp-track{height:12px;border-radius:9px;background:#23232d;overflow:hidden}
.cmp-fill{height:100%;width:0;border-radius:9px;transition:width 1.2s cubic-bezier(.2,.8,.2,1)}
.cmp-fill.red{background:linear-gradient(90deg,#f2636e,#ff9a72)}
.cmp-fill.blue{background:linear-gradient(90deg,#2f6fe0,#6ea8ff)}
.cmp-fill.green{background:linear-gradient(90deg,#2fa877,#3ecf8e)}
.cmp-note{font-size:12px;color:var(--tx3);margin-top:6px}
.perf-card{background:linear-gradient(155deg,#191922,#121219);border:1px solid var(--line2);
  border-radius:var(--r);padding:26px 28px}
.perf-card h3{font-size:16px;margin-bottom:4px}
.perf-card .sub{font-size:12px;color:var(--tx3);margin-bottom:20px}
.ptable{width:100%;border-collapse:collapse;font-size:13px}
.ptable th{text-align:left;color:var(--tx3);font-weight:500;font-size:11.5px;
  padding-bottom:10px;border-bottom:1px solid var(--line)}
.ptable td{padding:10px 0;border-bottom:1px solid rgba(255,255,255,.045);color:var(--tx2)}
.ptable tr:last-child td{border:0}
.ptable td:last-child{text-align:right;color:var(--tx);font-family:ui-monospace,Consolas,monospace;font-size:12px}
.ptable .dot{display:inline-block;width:6px;height:6px;border-radius:50%;margin-right:9px;vertical-align:1px}

/* ---------- 适配表 ---------- */
.compat{display:grid;grid-template-columns:1fr 1fr;gap:16px}
.compat-col{background:linear-gradient(160deg,#191921,#121218);border:1px solid var(--line);
  border-radius:var(--r);padding:24px 26px}
.compat-col.ok{border-color:rgba(62,207,142,.24)}
.compat-col.no{border-color:rgba(242,99,110,.22)}
.compat-col h3{font-size:15px;display:flex;align-items:center;gap:9px;margin-bottom:15px}
.compat-col.ok h3 i{color:var(--green)} .compat-col.no h3 i{color:var(--red)}
.compat-col h3 i{font-style:normal;font-size:18px;line-height:1}
.compat-list{display:grid;gap:11px}
.compat-row{display:flex;gap:11px;align-items:flex-start;font-size:13px;color:var(--tx2)}
.compat-row b{color:var(--tx);font-weight:600;flex:none;width:64px}
.compat-row span{line-height:1.65}
.tag{display:inline-block;font-size:11px;font-weight:600;padding:1px 7px;border-radius:5px;
  margin-left:5px;vertical-align:1px}
.tag.fast{background:rgba(62,207,142,.13);color:#8fe3bd}
.tag.fallback{background:rgba(240,167,66,.13);color:#edc08a}
.compat-foot{margin-top:18px;padding:15px 18px;border-radius:10px;
  background:rgba(59,140,255,.05);border:1px solid rgba(59,140,255,.2);
  font-size:12.5px;color:#a9c7f5;line-height:1.8}
.compat-foot b{color:var(--blue)}

/* ---------- 特性卡 ---------- */
.cards{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}
.fcard{background:linear-gradient(160deg,#191921,#121218);border:1px solid var(--line);
  border-radius:var(--r);padding:26px 24px;transition:.25s}
.fcard:hover{border-color:rgba(59,140,255,.38);transform:translateY(-3px)}
.ficon{width:40px;height:40px;border-radius:11px;display:flex;align-items:center;justify-content:center;
  background:rgba(59,140,255,.11);color:var(--blue2);margin-bottom:18px}
.ficon svg{width:20px;height:20px}
.fcard.g .ficon{background:rgba(62,207,142,.11);color:var(--green)}
.fcard.o .ficon{background:rgba(240,167,66,.11);color:var(--orange)}
.fcard h3{font-size:16px;margin-bottom:9px}
.fcard p{font-size:13.5px;color:var(--tx2);line-height:1.8}

/* ---------- 安装 ---------- */
.install{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;margin-top:10px}
.step{position:relative;background:rgba(255,255,255,.022);border:1px solid var(--line);
  border-radius:var(--r);padding:24px}
.step .n{font-size:11px;font-weight:750;letter-spacing:1.5px;color:var(--blue);margin-bottom:13px}
.step h3{font-size:15px;margin-bottom:8px}
.step p{font-size:13px;color:var(--tx2)}
.step code{font-family:ui-monospace,Consolas,monospace;font-size:11.5px;
  background:rgba(255,255,255,.055);padding:2px 6px;border-radius:5px;color:#bcd4ff}
.note{margin-top:22px;padding:18px 22px;border-radius:12px;border:1px solid rgba(240,167,66,.24);
  background:rgba(240,167,66,.055);font-size:13px;color:#e3c79a}
.note b{color:var(--orange)}

/* ---------- FAQ ---------- */
.faq{max-width:790px;margin:0 auto;display:grid;gap:10px}
details{background:rgba(255,255,255,.022);border:1px solid var(--line);border-radius:12px;
  padding:0 20px;transition:.2s}
details[open]{border-color:rgba(59,140,255,.3);background:rgba(59,140,255,.035)}
summary{padding:17px 0;cursor:pointer;font-size:14.5px;font-weight:600;list-style:none;
  display:flex;align-items:center;gap:12px}
summary::-webkit-details-marker{display:none}
summary::after{content:"+";margin-left:auto;color:var(--blue);font-size:19px;font-weight:400;line-height:1}
details[open] summary::after{content:"\2212"}
details p{padding:0 0 18px;color:var(--tx2);font-size:13.5px;line-height:1.85}

/* ---------- CTA 底部 ---------- */
.bottom{padding:76px 0;text-align:center;border-top:1px solid var(--line);
  background:radial-gradient(700px 300px at 50% 120%,rgba(59,140,255,.12),transparent 70%)}
.bottom h2{font-size:34px}
.bottom p{color:var(--tx2);margin-bottom:28px}
footer{border-top:1px solid var(--line);padding:28px 0;font-size:12px;color:var(--tx3)}
.foot{display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap}
.foot a:hover{color:var(--tx)}

@media(max-width:900px){
  .hero{grid-template-columns:1fr;gap:44px;padding-top:58px}
  .hero-visual{order:-1}
  .stats-grid{grid-template-columns:repeat(2,1fr)}
  .stat:nth-child(2){border-right:0}
  .stat:nth-child(-n+2){border-bottom:1px solid var(--line)}
  .perf,.compat{grid-template-columns:1fr;gap:34px}
  .cards,.install{grid-template-columns:1fr}
  .nav-links a{display:none}
  section{padding:70px 0}
}
</style>
</head>
<body>
<div class="bg"></div><div class="grid"></div>

<header>
  <div class="wrap nav">
    <a class="brand" href="#top"><img src="__LOGO__" alt="PCBoost"><span>PCBoost</span></a>
    <nav class="nav-links">
      <a href="#features">功能</a><a href="#perf">性能</a><a href="#tech">技术</a>
      <a href="#compat">适配</a><a href="#install">安装</a><a href="#faq">常见问题</a>
    </nav>
    <a class="nav-cta" href="https://github.com/Su995/PCBoost/releases/download/v1.0.0/PCBoost-Setup-1.0.0.exe">获取安装包</a>
  </div>
</header>

<main id="top">
<div class="wrap hero">
  <div>
    <div class="badge"><i></i>为本机而造 · 无广告 · 无会员 · 无套路</div>
    <h1>让电脑性能，<br><em>看得见、管得住</em></h1>
    <p class="lede">一个自己用的 Windows 性能监控与优化工具。<b>实时硬件状态、一键清理、进程调优、开机启动、服务管理</b>——该有的都有，不该有的一个没有。</p>
    <div class="actions">
      <a class="btn btn-primary" href="https://github.com/Su995/PCBoost/releases/download/v1.0.0/PCBoost-Setup-1.0.0.exe">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="M7 10l5 5 5-5"/><path d="M12 15V3"/></svg>
        下载安装包 · 56 MB
      </a>
      <a class="btn btn-ghost" href="https://github.com/Su995/PCBoost" target="_blank" rel="noopener">
        <svg viewBox="0 0 24 24" fill="currentColor"><path d="M12 .5a11.5 11.5 0 0 0-3.64 22.41c.58.1.79-.25.79-.56v-2.2c-3.2.7-3.88-1.37-3.88-1.37-.52-1.33-1.28-1.68-1.28-1.68-1.05-.72.08-.7.08-.7 1.16.08 1.77 1.19 1.77 1.19 1.03 1.77 2.7 1.26 3.36.96.1-.75.4-1.26.73-1.55-2.55-.29-5.23-1.28-5.23-5.69 0-1.26.45-2.29 1.19-3.1-.12-.29-.52-1.46.11-3.05 0 0 .97-.31 3.18 1.18a11 11 0 0 1 5.79 0c2.2-1.49 3.17-1.18 3.17-1.18.63 1.59.23 2.76.12 3.05.74.81 1.18 1.84 1.18 3.1 0 4.42-2.68 5.39-5.24 5.68.41.36.78 1.05.78 2.12v3.14c0 .31.21.67.8.56A11.5 11.5 0 0 0 12 .5Z"/></svg>
        查看源码
      </a>
    </div>
    <p class="hint">Windows 10/11 x64　·　Intel / AMD + NVIDIA / Radeon / 核显　·　需要管理员权限　·　完全离线</p>
  </div>

  <div class="hero-visual">
    <div class="glow"></div>
    <div class="dash">
      <div class="dash-top"><span>系统状态 · 实时</span><span class="live"><i></i>监测中</span></div>
      <div class="gauges">
        <div class="gauge c1"><svg viewBox="0 0 100 100"><circle class="track" cx="50" cy="50" r="40"/><circle class="val" cx="50" cy="50" r="40" style="--off:96"/></svg><div class="num">62<small>CPU °C</small></div></div>
        <div class="gauge c2"><svg viewBox="0 0 100 100"><circle class="track" cx="50" cy="50" r="40"/><circle class="val" cx="50" cy="50" r="40" style="--off:184"/></svg><div class="num">27<small>GPU %</small></div></div>
        <div class="gauge c3"><svg viewBox="0 0 100 100"><circle class="track" cx="50" cy="50" r="40"/><circle class="val" cx="50" cy="50" r="40" style="--off:142"/></svg><div class="num">43<small>内存 %</small></div></div>
      </div>
      <div class="dash-rows">
        <div class="dash-row"><span>CPU 占用</span><div class="bar"><i style="--w:18%"></i></div><b>18%</b></div>
        <div class="dash-row"><span>磁盘活动</span><div class="bar"><i style="--w:6%"></i></div><b>6%</b></div>
        <div class="dash-row"><span>流畅度</span><div class="bar"><i style="--w:98%"></i></div><b>98</b></div>
      </div>
    </div>
  </div>
</div>

<div class="stats">
  <div class="wrap stats-grid">
    <div class="stat"><strong>0.25%</strong><span>整机 CPU 占用</span></div>
    <div class="stat"><strong>220 MB</strong><span>常驻内存</span></div>
    <div class="stat"><strong>1 个</strong><span>本程序创建的线程</span></div>
    <div class="stat"><strong>5 页</strong><span>完整功能模块</span></div>
  </div>
</div>

<section id="features">
  <div class="wrap">
    <div class="sec-head reveal">
      <div class="kicker">五个页面</div>
      <h2>该有的都有，界面自己看着舒服</h2>
      <p>深色界面、自绘仪表和曲线、留白和节奏都调过。点标签切换看真实界面。</p>
    </div>
    <div class="tabs reveal">
      <button class="tab on" data-i="0">硬件监控</button>
      <button class="tab" data-i="1">首页</button>
      <button class="tab" data-i="2">进程调优</button>
      <button class="tab" data-i="3">开机启动</button>
      <button class="tab" data-i="4">服务管理</button>
    </div>
    <div class="shot-box reveal">
      <div class="shot-bar"><i></i><i></i><i></i><span>PCBoost</span></div>
      <div class="shot-img on" data-i="0"><img src="__SHOT0__" alt="硬件监控"></div>
      <div class="shot-img" data-i="1"><img src="__SHOT1__" alt="首页"></div>
      <div class="shot-img" data-i="2"><img src="__SHOT2__" alt="进程调优"></div>
      <div class="shot-img" data-i="3"><img src="__SHOT3__" alt="开机启动"></div>
      <div class="shot-img" data-i="4"><img src="__SHOT4__" alt="服务管理"></div>
    </div>
    <p class="shot-cap reveal">↑ 实际运行截图 · 1180 × 730</p>
    <div class="mini-show reveal">
      <div class="mini-shot"><img src="__SHOTFLOAT__" alt="温度浮窗"></div>
      <div class="mini-copy">
        <div class="kicker">温度浮窗</div>
        <h3>把温度缩成一枚小窗，盯着也碍不了事</h3>
        <p>点标题栏 <b>◱</b> 或托盘菜单「温度浮窗」，主界面收起，只留一个置顶小窗显示 CPU / 显卡温度和负载。拖动换位置会记住，双击或点 × 还原，右键还能取消置顶或退出。浮窗模式每秒刷新，但不扫描进程。</p>
      </div>
    </div>
  </div>
</section>

<section id="perf">
  <div class="wrap perf">
    <div class="reveal">
      <div class="kicker">自身开销</div>
      <h2>优化工具，<br>不能自己先拖慢电脑</h2>
      <p class="lede" style="font-size:15px">不分层的时候每次采样要 <b>185 ms</b>，等于占满一个核心的 18.5%。重做后按数据特性分层刷新，把 241 ms 的 CPU 传感器读取压到每 5 秒一次，不在需要温度的页面上干脆不读。</p>
      <div class="compare" style="margin-top:30px">
        <div class="cmp-item">
          <div class="top"><span>改造前 · 每次采样</span><b style="color:var(--red)">18.5%</b></div>
          <div class="cmp-track"><div class="cmp-fill red" data-w="100%"></div></div>
        </div>
        <div class="cmp-item">
          <div class="top"><span>硬件监控页 · 整机</span><b style="color:var(--blue)">0.25%</b></div>
          <div class="cmp-track"><div class="cmp-fill blue" data-w="3%"></div></div>
          <div class="cmp-note">停留在需要温度的页面，最重的一档</div>
        </div>
        <div class="cmp-item">
          <div class="top"><span>其他页面 · 整机</span><b style="color:var(--green)">0.04%</b></div>
          <div class="cmp-track"><div class="cmp-fill green" data-w="1%"></div></div>
          <div class="cmp-note">进程 / 启动 / 服务页，完全不读硬件传感器</div>
        </div>
      </div>
    </div>

    <div class="perf-card reveal">
      <h3>分层采样策略</h3>
      <div class="sub">不同数据用不同频率，热点只留必要的</div>
      <table class="ptable">
        <thead><tr><th>数据</th><th>频率</th><th style="text-align:right">单次耗时</th></tr></thead>
        <tbody>
          <tr><td><i class="dot" style="background:var(--blue)"></i>CPU / 内存负载</td><td>1 秒</td><td>1.3 ms</td></tr>
          <tr><td><i class="dot" style="background:var(--green)"></i>显卡（NVML 直连）</td><td>1 秒</td><td>0.2 ms</td></tr>
          <tr><td><i class="dot" style="background:var(--blue)"></i>进程扫描</td><td>2 秒</td><td>14 ms</td></tr>
          <tr><td><i class="dot" style="background:var(--orange)"></i>CPU 温度 / 功耗</td><td>5 秒</td><td>241 ms</td></tr>
          <tr><td><i class="dot" style="background:var(--orange)"></i>主板 / 机箱风扇</td><td>5 秒</td><td>5 ms</td></tr>
          <tr><td><i class="dot" style="background:var(--blue)"></i>硬盘 SMART</td><td>30 秒</td><td>144 ms</td></tr>
        </tbody>
      </table>
      <div class="note" style="margin-top:20px;border-color:rgba(59,140,255,.22);background:rgba(59,140,255,.05);color:#a9c7f5">
        <b style="color:var(--blue)">线程</b>　稳态 23 个，其中只有 1 个是本程序创建的采样线程，其余来自 Qt 渲染和 .NET 运行时。
      </div>
    </div>
  </div>
</section>

<section id="tech">
  <div class="wrap">
    <div class="sec-head reveal">
      <div class="kicker">怎么做的</div>
      <h2>几个不走捷径的选择</h2>
      <p>宁可多写一点代码，也不拿"数字好看"骗自己。</p>
    </div>
    <div class="cards">
      <div class="fcard reveal">
        <div class="ficon"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><rect x="5" y="5" width="14" height="14" rx="2"/><path d="M9 9h6v6H9zM9 2v3M15 2v3M9 19v3M15 19v3M2 9h3M2 15h3M19 9h3M19 15h3"/></svg></div>
        <h3>显卡不用通用库</h3>
        <p>LibreHardwareMonitor 走 NVAPI 读一次要 77 ms，改成直调驱动的 <code style="color:#bcd4ff">nvml.dll</code> 只要 0.17 ms，快 450 倍。代价是 NVML 不给转速，风扇就老实显示百分比。</p>
      </div>
      <div class="fcard g reveal">
        <div class="ficon"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2 4 6v6c0 5 3.4 8.7 8 10 4.6-1.3 8-5 8-10V6l-8-4Z"/><path d="m9 12 2 2 4-4"/></svg></div>
        <h3>清理只清白名单</h3>
        <p>临时目录、更新缓存、回收站、浏览器缓存、缩略图、崩溃转储——六类，全是纯文件删除，不碰个人文档。缩略图缓存按文件名过滤，不会误删整个 Explorer 目录。</p>
      </div>
      <div class="fcard o reveal">
        <div class="ficon"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3 17l6-6 4 4 7-8"/><path d="M14 7h6v6"/></svg></div>
        <h3>不做假优化</h3>
        <p>"内存一键优化"是把工作集换出到页面文件——任务管理器好看，下次访问更卡。这里只对长期空闲的进程做，并如实告诉你换出了多少。注册表清理收益接近零，直接没做。</p>
      </div>
    </div>
  </div>
</section>

<section id="compat">
  <div class="wrap">
    <div class="sec-head reveal">
      <div class="kicker">适配范围</div>
      <h2>先确认你的机器能用</h2>
      <p>系统要求很死：Windows 10/11 x64。显卡品牌不限，NVIDIA 走快路径，AMD / Intel 自动兜底。</p>
    </div>
    <div class="compat">
      <div class="compat-col ok reveal">
        <h3><i>&#10003;</i>支持的硬件</h3>
        <div class="compat-list">
          <div class="compat-row"><b>系统</b><span>Windows 10 / 11 <b style="display:inline">64 位</b>（需要管理员权限）</span></div>
          <div class="compat-row"><b>CPU</b><span>Intel / AMD 全系列，温度与功耗走 LHM + PawnIO 驱动</span></div>
          <div class="compat-row"><b>NVIDIA 卡</b><span>GeForce / RTX / Quadro <span class="tag fast">原生快路径</span> NVML 直连，0.17 ms</span></div>
          <div class="compat-row"><b>AMD / 核显</b><span>Radeon、Intel 核显 <span class="tag fallback">自动兜底</span> 走 LHM，每 2 秒读一次</span></div>
          <div class="compat-row"><b>硬盘</b><span>NVMe / SATA SSD / 机械盘，温度与健康度</span></div>
          <div class="compat-row"><b>主板</b><span>主流 SuperIO 芯片：主板温度、机箱风扇转速</span></div>
        </div>
      </div>
      <div class="compat-col no reveal">
        <h3><i>&#10007;</i>不支持的环境</h3>
        <div class="compat-list">
          <div class="compat-row"><b>Linux</b><span>不支持。启动项、服务、清理逻辑全依赖 Windows API</span></div>
          <div class="compat-row"><b>macOS</b><span>不支持。同上，没有移植计划</span></div>
          <div class="compat-row"><b>Win7 / 8</b><span>不支持。安装包要求 Windows 10 及以上</span></div>
          <div class="compat-row"><b>32 位系统</b><span>不支持。只出 x64 包</span></div>
          <div class="compat-row"><b>虚拟机</b><span>可运行，但直通不足时读不到硬件传感器，温度会显示 `--`</span></div>
        </div>
      </div>
    </div>
    <div class="compat-foot reveal">
      <b>关于实测：</b>Intel CPU + NVIDIA 显卡的平台做过完整实测。AMD CPU / 显卡是代码层面支持的（LibreHardwareMonitor 本身兼容），但没有实机验证过个别型号的传感器名称映射。遇到某个字段显示 `--`，跑一下 <code style="color:#d6e6ff">python tools/check_sensors.py</code> 把输出给我，补映射就行。双显卡场景目前只读 NVML 枚举到的第 0 块卡。
    </div>
  </div>
</section>

<section id="install">
  <div class="wrap">
    <div class="sec-head reveal">
      <div class="kicker">开始使用</div>
      <h2>装一下，三十秒</h2>
      <p>安装包自带卸载程序，所有代码和组件都在本地，不往 C 盘乱写。</p>
    </div>
    <div class="install">
      <div class="step reveal"><div class="n">01 / 推荐</div><h3>运行安装包</h3><p>双击 <code>PCBoost-Setup-1.0.0.exe</code>，装到 <code>C:\Program Files\PCBoost</code>，自动建桌面和开始菜单快捷方式。</p></div>
      <div class="step reveal"><div class="n">02 / 绿色版</div><h3>直接跑 exe</h3><p><code>PCBoost.exe</code> 是 54.8 MB 单文件，拷到哪都能用。改代码后重新打包即可。</p></div>
      <div class="step reveal"><div class="n">03 / 驱动</div><h3>读出 CPU 温度</h3><p>点硬件监控页右上角「安装传感器驱动」，自动装 PawnIO（约 1 MB），装完无需重启，程序自动重载传感器。</p></div>
    </div>
    <div class="note reveal">
      <b>关于首次运行：</b>如果提示"应用程序控制策略已阻止此文件"，说明 Smart App Control 还在生效。注册表已经改好，<b>重启一次电脑</b>即可；重启后若仍拦截，去 设置 → 隐私和安全性 → Windows 安全中心 → 应用和浏览器控制 → 智能应用控制 → 关闭。急着用可以先双击 <code>启动 PCBoost.vbs</code>，界面完全一样。
    </div>
  </div>
</section>

<section id="faq">
  <div class="wrap">
    <div class="sec-head reveal">
      <div class="kicker">常见问题</div>
      <h2>你可能想问的</h2>
    </div>
    <div class="faq reveal">
      <details><summary>为什么 NVIDIA 显卡风扇显示百分比，不是转速？</summary><p>NVML 官方接口只提供风扇百分比，不提供 RPM。为了把 77 ms 的读取压到 0.17 ms，这个取舍是值得的。低于启停阈值时显示"停转"。AMD / Intel 显卡走 LHM，能读到真实转速就直接显示 RPM；机箱风扇走主板 SuperIO，一直显示真实转速。</p></details>
      <details><summary>CPU 温度为什么要 5 秒才刷新一次？</summary><p>装了 PawnIO 驱动后 LibreHardwareMonitor 的 CPU 有 87 个传感器（每核温度、每线程负载、每核频率），单次 Update 要 241 ms，这是逐核读 MSR 的固有开销。温度受热惯性影响，5 秒一次完全够用；CPU 负载走 psutil，仍然是每秒刷新。</p></details>
      <details><summary>只想看温度，能缩成小窗吗？</summary><p>可以。点标题栏的 ◱ 或托盘菜单勾选「温度浮窗」，主界面会收起，只留一个置顶小窗显示 CPU / 显卡温度和当前负载。小窗可以拖动，位置会记住；双击或点 × 还原主界面，右键菜单可取消置顶或退出。浮窗模式下仍每秒刷新温度，但不扫描进程，占用和停留在硬件监控页差不多。</p></details>
      <details><summary>点优化按钮时怎么知道它真的在干活？</summary><p>按钮会给出即时反馈：左侧出现旋转的进度圆弧，文字变成「优化中… / 清理中… / 整理中…」，期间按钮禁用防止重复点击，任务完成或失败后自动复原。首页「立即优化 / 一键优化」、进程页「整理空闲进程」、启动页「禁用建议项」都接了这个动画。</p></details>
      <details><summary>会不会把个人文件删掉？</summary><p>不会。清理范围写死在代码里：用户和系统临时目录、Windows 更新缓存、回收站、浏览器缓存、缩略图缓存、崩溃转储。缩略图缓存还按 <code>thumbcache_</code> / <code>iconcache_</code> 前缀过滤，不会删掉整个 Explorer 目录。清理前可以先扫描看清单。</p></details>
      <details><summary>为什么要管理员权限？</summary><p>读取硬件传感器需要访问 MSR / SuperIO，修改服务启动类型也需要系统权限。安装包已带 UAC 清单，绿色版请右键"以管理员身份运行"。</p></details>
      <details><summary>程序本身占多少资源？</summary><p>实测平均 3.8% 单核（整机约 0.19%），常驻内存约 200 MB，稳态 23 个线程。其中只有 1 个采样线程是程序自己创建的，其余来自 Qt 和 .NET 运行时。进程页连续跑 7~10 分钟的观察：内存在第 1 分钟随运行时预热升到约 208 MB，之后基本持平，GC 后回落到约 198 MB；曲线、日志、历史缓冲都封顶，没有持续增长。</p></details>
      <details><summary>支持 AMD 显卡和 AMD CPU 吗？</summary><p>支持。显卡分两条路径：检测到 NVIDIA 时走 NVML 直连（0.17 ms），否则自动退回 LibreHardwareMonitor 读 AMD / Intel 显卡，每 2 秒一次，开销仍然很低。CPU 靠 LHM + PawnIO 驱动，Intel / AMD 都支持。NVIDIA + Intel 平台做过完整实测，AMD 平台是代码层面支持，未做实机验证。</p></details>
      <details><summary>能在 Linux 或 macOS 上用吗？</summary><p>不能。开机启动项依赖 Windows 注册表和启动文件夹，服务管理调 <code>sc.exe</code>，清理逻辑用 Windows 路径和 <code>SHEmptyRecycleBinW</code>，打包也是 Windows exe。没有跨平台计划。Win7 / 8 和 32 位系统同样不支持。</p></details>
      <details><summary>源码在哪里？</summary><p><a href="https://github.com/Su995/PCBoost" target="_blank" rel="noopener" style="color:var(--blue)">github.com/Su995/PCBoost</a>，公开仓库。打包脚本、自检工具、图标生成脚本都在里面。</p></details>
    </div>
  </div>
</section>

<div class="bottom">
  <div class="wrap">
    <h2>拿回去，自己用</h2>
    <p>没有账号，没有会员，没有后台上报。</p>
    <div class="actions" style="justify-content:center">
      <a class="btn btn-primary" href="https://github.com/Su995/PCBoost/releases/download/v1.0.0/PCBoost-Setup-1.0.0.exe">下载安装包</a>
      <a class="btn btn-ghost" href="https://github.com/Su995/PCBoost" target="_blank" rel="noopener">查看源码</a>
    </div>
  </div>
</div>
</main>

<footer>
  <div class="wrap foot">
    <span>PCBoost · 本机自用性能监控与优化工具</span>
    <span><a href="https://github.com/Su995/PCBoost" target="_blank" rel="noopener">GitHub</a> · PySide6 + LibreHardwareMonitor + NVML</span>
  </div>
</footer>

<script>
const tabs=[...document.querySelectorAll('.tab')];
const shots=[...document.querySelectorAll('.shot-img')];
tabs.forEach(t=>t.addEventListener('click',()=>{
  const i=t.dataset.i;
  tabs.forEach(x=>x.classList.toggle('on',x===t));
  shots.forEach(x=>x.classList.toggle('on',x.dataset.i===i));
}));

const io=new IntersectionObserver((es)=>{
  es.forEach(e=>{
    if(!e.isIntersecting) return;
    e.target.classList.add('on');
    if(e.target.classList.contains('perf-card')||e.target.classList.contains('compare')){
      e.target.querySelectorAll('.cmp-fill').forEach(b=>b.style.width=b.dataset.w);
    }
    io.unobserve(e.target);
  });
},{threshold:.12});
document.querySelectorAll('.reveal,.compare').forEach(x=>io.observe(x));

document.querySelectorAll('.cmp-track').forEach(t=>{
  new IntersectionObserver((es,o)=>{
    if(es[0].isIntersecting){
      const b=t.querySelector('.cmp-fill'); if(b) b.style.width=b.dataset.w; o.disconnect();
    }
  },{threshold:.4}).observe(t);
});
</script>
</body>
</html>
"""


def main():
    repl = {
        "__LOGO__": "data:image/png;base64," + b64(os.path.join(ASSETS, "logo.png")),
        "__FAVICON__": "data:image/vnd.microsoft.icon;base64," + b64(os.path.join(ASSETS, "icon.ico")),
    }
    names = ["0_硬件监控.png", "1_首页.png", "2_进程调优.png",
             "3_开机启动.png", "4_服务管理.png"]
    for i, name in enumerate(names):
        repl[f"__SHOT{i}__"] = img(os.path.join(SHOTS, name))
    repl["__SHOTFLOAT__"] = img(os.path.join(SHOTS, "float.png"))

    html = HTML
    for k, v in repl.items():
        html = html.replace(k, v)

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"生成：{OUT}")
    print(f"体积：{os.path.getsize(OUT) / 1024:.0f} KB（图片已内嵌，单文件自包含）")


if __name__ == "__main__":
    main()
