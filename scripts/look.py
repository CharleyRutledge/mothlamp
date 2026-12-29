STYLE = """<meta name=viewport content="width=device-width, initial-scale=1"><style>
:root{color-scheme:light dark;--page:light-dark(#f8f8f6,#131211);--card:light-dark(#f0efed,#1c1b19);
--line:light-dark(#e0dfdb,#2e2b29);--strong:light-dark(#0a0a0a,#fcfcfc);--text:light-dark(#464643,#c2c2c2);
--soft:light-dark(#6b6b69,#929190);--bad:light-dark(#b42318,#ff8a80);--good:light-dark(#17723f,#7bd3a0);
--unsure:light-dark(#8a5300,#f0b75e)}
*{box-sizing:border-box}
body{max-width:1040px;margin:0 auto;padding:48px 24px 80px;background:var(--page);color:var(--text);
font:15px/24px Inter,ui-sans-serif,system-ui,sans-serif;overflow-wrap:anywhere}
h1,h2,h3{color:var(--strong);font-weight:550;letter-spacing:-.02em}
h1{font-size:28px;line-height:34px;margin:0 0 16px}
h2{font-size:20px;line-height:26px;margin:44px 0 12px}
h3{font-size:15px;line-height:24px;margin:28px 0 10px}
a{color:var(--strong);text-underline-offset:3px}
b{color:var(--strong);font-weight:550}
img{max-width:100%;height:auto;border:1px solid var(--line);border-radius:10px}
td img{margin-top:12px}
pre{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px;overflow-x:auto;
overflow-wrap:normal;font:13px/22px ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
table{border-collapse:collapse;width:100%;font-size:14px;line-height:22px}
th{color:var(--soft);font-size:13px;font-weight:400;text-align:left}
td,th{border-bottom:1px solid var(--line);padding:12px 16px 12px 0;vertical-align:top}
.short{white-space:nowrap}
li{margin:6px 0}
.failed{color:var(--bad)}.passed{color:var(--good)}.unsure{color:var(--unsure)}
</style>"""


def tone(verdict: str) -> str:
    return verdict if verdict in ("passed", "failed") else "unsure"
