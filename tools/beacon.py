#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
beacon.py — 多端 DCS 外设 · P0 可达性信标

作用：用手机浏览器打开 PC 上的一个页面，直接回答「这两台设备之间到底通不通」。

这是 P0 最关键的验证工具。netprobe 只能排除死路，beacon 才能给出实测结论：
页面能加载 = 链路通；页面上的 RTT 和丢包率 = 这条链路的质量。

用法：
    python tools/beacon.py                  # 默认 8080 端口，同时监听 IPv4 与 IPv6
    python tools/beacon.py --port 9000
    python tools/beacon.py --ipv4-only

然后手机会看到类似这些地址，逐个试：
    http://10.180.211.30:8080/
    http://[2403:d400:1000:12:...]:8080/

注意：首次启动时 Windows 会弹防火墙授权框，**必须勾选「专用网络」并允许**，
否则手机永远连不上，而你会以为是校园网的问题。
"""

from __future__ import annotations

import argparse
import collections
import ipaddress
import json
import math
import socket
import socketserver
import ssl
import sys
import threading
import time
from datetime import datetime
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse, parse_qs

try:
    from netprobe import enumerate_ipv4, global_ipv6_addresses
except ImportError:  # 允许从别处直接跑
    def enumerate_ipv4():
        return []

    def global_ipv6_addresses():
        return []

# 反向通道端口：bridge 把座舱操作转发到这个 UDP 端口，由 Export.lua 接收执行。
# 必须和 dcs/Export.lua 里的 CMD_PORT 一致。
CMD_UDP_PORT = 5020

# 兜底通道：同一条命令也写进这个文件，Export.lua 每帧读一次。
# UDP 那条路在 DCS 的 Lua 沙盒里实测收不到，文件这条路是唯一确定能用的。
# 路径必须和 dcs/Export.lua 里的 CMD_FILE 一致。
CMD_FILE = Path.home() / "Saved Games" / "DCS" / "Logs" / "dcs_cmd.txt"

# 命令文件是**单槽**通道：Export.lua 每帧读一条、读完就删。
# 两次 POST 落在同一帧窗口里，后一次会把前一次直接覆盖掉 —— 实测连点
# 两个按钮 / 瞬动键的「按下 1 + 松开 0」都会丢命令。
# 解决办法：写之前等上一个文件被消费掉，正常 60Hz 下约 16ms；
# DCS 没在跑时最多等 0.3s 就覆盖（此时本来也没人收），不让请求挂死。
# 用锁串行化，多台设备同时点也不会互相踩。
CMD_LOCK = threading.Lock()
CMD_SLOT_TIMEOUT = 0.30


def write_cmd_file(line: str) -> tuple[bool, str]:
    """把一条命令放进单槽文件，返回 (是否写出成功, 错误串)。"""
    with CMD_LOCK:
        deadline = time.monotonic() + CMD_SLOT_TIMEOUT
        while CMD_FILE.exists() and time.monotonic() < deadline:
            time.sleep(0.002)
        try:
            CMD_FILE.parent.mkdir(parents=True, exist_ok=True)
            CMD_FILE.write_text(line, encoding="utf-8")
        except OSError as e:
            return False, str(e)
        return True, ""

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def _reject_constant(s: str):
    """Python 的 json 默认接受 NaN/Infinity，但 JSON 标准里它们是非法的。

    DCS 侧 Export.lua 已经把 NaN 清成 0；这里再挡一道，是为了不让任何
    异常上游（mock 注入、版本漂移、串包）把非法 JSON 送到浏览器 ——
    fetch().json() 一旦抛异常，面板会误报「连不上桥接」。
    """
    raise ValueError("non-finite JSON constant: " + s)


def json_bytes(obj, **kw) -> bytes:
    """对外一律输出严格合法 JSON：allow_nan=False。"""
    return json.dumps(obj, ensure_ascii=False, allow_nan=False, **kw).encode()


GREEN, YELLOW, RED, DIM, BOLD, RESET = (
    "\033[32m", "\033[33m", "\033[31m", "\033[2m", "\033[1m", "\033[0m"
)

START_TIME = time.time()

# 实际开着的 HTTPS 端口（0 = 没开）。/info 要把它报给页面：
# yoke 的「体感需要 https」引导页得知道该让用户点哪个端口，
# 写死 8443 在 --tls-port 改过之后就成了死链。
TLS_PORT = 0


# ---------------------------------------------------------------- 页面
#
# 两块页面，定位完全不同：
#   /        自检页 —— 回答「通不通」，里面全是探针和波形，跑在手机浏览器里。
#   /panel   辅助仪表 —— 回答「现在飞机什么状态」，给 iPad 横屏当慢变量屏。
#   /yoke    输入端 —— iPad 横屏当杆/油门/脚舵/按钮，替代手机。
# 页面单独放成 .html 而不是塞进 f-string：HTML 太长，塞进去要把每个
# 花括号都转义成 {{ }}，改一次错一次。按 mtime 缓存，改完刷新即生效。

PANEL_PATH = Path(__file__).resolve().parent / "panel.html"
YOKE_PATH = Path(__file__).resolve().parent / "yoke.html"

# https 侧的握手日志。iOS 在证书不被接受时**不会给浏览器任何提示**，直接在握手层
# 断开（Safari 只会说「已丢失网络连接」）。这时候唯一能问的就是服务端：
# 日志里要么压根没有这条连接（网络/防火墙），要么留着一行 SSLError（证书问题）。
# 这一行就是分水岭，比任何猜测都可靠。
TLS_LOG_PATH = Path(__file__).resolve().parent / ".tls.log"


def tls_log(line: str) -> None:
    try:
        if TLS_LOG_PATH.is_file() and TLS_LOG_PATH.stat().st_size > 512_000:
            TLS_LOG_PATH.unlink()
        with TLS_LOG_PATH.open("a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%m-%d %H:%M:%S')} {line}\n")
    except OSError:
        pass


# ------------------------------------------------ 外网扫描流量 · 日志降噪
#
# 桥接监听 0.0.0.0，暴露在校园网/公网上就是一台普通 Web 服务器 ——
# 互联网扫描器会不停来敲。它们的请求路径千奇百怪（/、/robots.txt、
# /admin、随机字符串），全都不在 /ping /input /vjoy 的静音名单里，
# 于是 log_message 一条一条往控制台写，实测能到每秒十几行，
# 把真正有用的 [input] / 防火墙 提示整个淹掉。
#
# 处理：外网 IP 的请求**照常应答**（404 拒掉，不影响任何本机/局域网功能），
# 但不再逐条打印 —— 每个 IP 只在第一次出现时提示一行，之后只累计计数。
_noisy: dict[str, int] = {}


def _peer_is_local(ip: str) -> bool:
    """本机 / 局域网 / 回环 / 链路本地 都算「自己的网」；解析失败按本地处理。"""
    try:
        a = ipaddress.ip_address(ip)
    except ValueError:
        return True
    return a.is_private or a.is_loopback or a.is_link_local or a.is_unspecified


def note_public_request(ip: str) -> None:
    """外网请求进来的统一入口：第一次提示一行，之后只计数。"""
    _noisy[ip] = _noisy.get(ip, 0) + 1
    if _noisy[ip] == 1:
        print(f"  [i] 有外网 IP {ip} 在扫这个端口 —— 请求会照常拒绝，"
              f"这类日志不再逐条打印", flush=True)


def _safe_close(sock) -> None:
    """体面地关连接：TLS 上先发 close_notify，再关 socket。

    `socketserver.shutdown_request()` 走的是 `shutdown(SHUT_WR)`，也就是
    一个**不带 close_notify 的 FIN**。多数客户端无所谓，但 iOS 的
    NSURLSession 会把这种收尾当成「网络连接已丢失」—— 于是页面其实
    已经收到了，用户却看到一个网络错误。所以这里手工收尾。
    """
    try:
        if isinstance(sock, ssl.SSLSocket):
            try:
                sock.settimeout(2)      # 别为了等对方的 close_notify 把线程吊住
                sock.unwrap()
            except (ssl.SSLError, OSError):
                pass
    finally:
        try:
            sock.close()
        except OSError:
            pass

_page_cache: dict[str, tuple[float, bytes]] = {}


def _missing_page(name: str) -> bytes:
    return (
        f"<!doctype html><meta charset='utf-8'>"
        "<body style='background:#0d1117;color:#e6edf3;font:16px system-ui;padding:24px'>"
        f"<h1 style='font-size:20px'>找不到 {name}</h1>"
        "<p style='color:#8b949e'>它应该和 beacon.py 放在同一个目录（tools/）。</p>"
    ).encode("utf-8")


def static_page(path: Path) -> bytes:
    """按 mtime 缓存地读一份页面。改完文件刷新浏览器即生效，不用重启服务。"""
    key = str(path)
    mtime, body = _page_cache.get(key, (-1.0, b""))
    try:
        m = path.stat().st_mtime
    except OSError:
        return _missing_page(path.name)
    if m != mtime:
        body = path.read_bytes()
        _page_cache[key] = (m, body)
    return body


def panel_body() -> bytes:
    return static_page(PANEL_PATH)


def yoke_body() -> bytes:
    return static_page(YOKE_PATH)


def not_found_html(path: str) -> bytes:
    """404 时给一份人话，别只丢一句 not found。

    踩过的坑：iPad 地址栏会把 `/panel` 自动补成 `/panel/`，而路由只认
    精确匹配，于是手机上看到的就是一句「not found」，看着像服务没起。
    现在路径做尾部斜杠归一化，404 也把可用入口列出来 —— 拼错了能自己看出来。
    """
    import html as _html
    return f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>没有这个页面</title>
<style>
 body{{background:#0d1117;color:#e6edf3;font:16px/1.5 system-ui,-apple-system,sans-serif;
       padding:28px}}
 code{{background:#161b22;padding:2px 6px;border-radius:4px;color:#d29922}}
 a{{color:#58a6ff;text-decoration:none}}
 li{{margin:8px 0}}
</style></head><body>
<h1 style="font-size:22px;margin:0 0 4px">没有这个页面</h1>
<p style="color:#8b949e;margin:0 0 18px">你请求的是 <code>{_html.escape(path)}</code></p>
<p>可用的入口：</p>
<ul>
  <li><a href="/yoke">/yoke</a> —— 输入端（iPad 当杆/油门，替代手机）</li>
  <li><a href="/panel">/panel</a> —— 辅助仪表盘</li>
  <li><a href="/">/</a> —— 链路自检页</li>
  <li><a href="/state">/state</a> —— 遥测原始 JSON</li>
</ul>
</body></html>""".encode("utf-8")


def page_html(port: int) -> str:
    """极简但够用的自检页。深色主题，手机上一眼能读懂。返回 str（编码在发送时做）。"""
    return f"""<!doctype html>
<html lang="zh-CN"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#0d1117">
<title>链路自检 · DCS 外设</title>
<style>
  :root {{
    --bg:#0d1117; --panel:#161b22; --line:#2a3038;
    --fg:#e6edf3; --dim:#8b949e; --teal:#3fb950; --amber:#d29922; --red:#f85149;
  }}
  * {{ box-sizing:border-box; -webkit-tap-highlight-color:transparent; }}
  html,body {{ margin:0; background:var(--bg); color:var(--fg);
    font:15px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",system-ui,sans-serif; }}
  .wrap {{ max-width:560px; margin:0 auto; padding:20px 16px 32px; }}
  .head {{ display:flex; align-items:center; gap:10px; margin:8px 0 18px; }}
  .dot {{ width:11px; height:11px; border-radius:50%; background:var(--amber);
    transition:background .3s; flex:none; }}
  .dot.ok {{ background:var(--teal); }} .dot.bad {{ background:var(--red); }}
  h1 {{ font-size:17px; font-weight:500; margin:0; }}
  .sub {{ color:var(--dim); font-size:12.5px; margin-left:auto; font-variant-numeric:tabular-nums; }}
  .hero {{ background:var(--panel); border:1px solid var(--line); border-radius:14px;
    padding:18px; margin-bottom:12px; }}
  .hero .label {{ color:var(--dim); font-size:12.5px; margin-bottom:6px; }}
  .rtt {{ font-size:44px; font-weight:500; font-variant-numeric:tabular-nums;
    line-height:1.05; letter-spacing:-1px; }}
  .rtt .unit {{ font-size:15px; color:var(--dim); margin-left:5px; letter-spacing:0; }}
  .stats {{ display:grid; grid-template-columns:repeat(3,1fr); gap:1px;
    background:var(--line); border:1px solid var(--line); border-radius:14px;
    overflow:hidden; margin-bottom:12px; }}
  .stat {{ background:var(--panel); padding:12px 14px; }}
  .stat .k {{ color:var(--dim); font-size:11.5px; }}
  .stat .v {{ font-size:17px; font-variant-numeric:tabular-nums; margin-top:3px; }}
  canvas {{ width:100%; height:96px; display:block; margin-top:10px; }}
  .card {{ background:var(--panel); border:1px solid var(--line); border-radius:14px;
    padding:14px 16px; margin-bottom:12px; font-size:13px; color:var(--dim); }}
  .card b {{ color:var(--fg); font-weight:500; }}
  .kv {{ display:flex; justify-content:space-between; padding:5px 0;
    font-variant-numeric:tabular-nums; }}
  .kv span:last-child {{ color:var(--fg); }}
  .verdict {{ font-size:13.5px; padding:12px 14px; border-radius:12px;
    border:1px solid var(--line); background:var(--panel); color:var(--dim); }}
  .verdict b {{ color:var(--fg); }}
  code {{ font-family:ui-monospace,SFMono-Regular,Menlo,monospace; font-size:12.5px;
    background:#0b0f14; padding:1px 5px; border-radius:5px; color:#9ecbff; }}
</style></head><body>
<div class="wrap">
  <div class="head">
    <div class="dot" id="dot"></div>
    <h1>链路自检</h1>
    <div class="sub" id="clock">--:--:--</div>
  </div>

  <div class="hero">
    <div class="label">往返时延 RTT</div>
    <div class="rtt" id="rtt">--<span class="unit">ms</span></div>
    <canvas id="spark" width="600" height="96"></canvas>
  </div>

  <div class="stats">
    <div class="stat"><div class="k">最小</div><div class="v" id="pmin">--</div></div>
    <div class="stat"><div class="k">平均</div><div class="v" id="pavg">--</div></div>
    <div class="stat"><div class="k">最大</div><div class="v" id="pmax">--</div></div>
  </div>

  <div class="card">
    <div class="kv"><span>已发包</span><span id="sent">0</span></div>
    <div class="kv"><span>丢包</span><span id="lost">0</span></div>
    <div class="kv"><span>丢包率</span><span id="loss">0.0%</span></div>
    <div class="kv"><span>服务端地址</span><span>{'{server_ip}'}</span></div>
    <div class="kv"><span>服务端端口</span><span>{port}</span></div>
  </div>

  <div class="verdict" id="verdict">
    <b>正在测试…</b> 保持此页面在前台，至少观察 15 秒。
  </div>
</div>

<script>
(function () {{
  var hist = [], sent = 0, lost = 0, timer = null;
  var dot = document.getElementById('dot');
  var cv = document.getElementById('spark'), ctx = cv.getContext('2d');
  var dpr = Math.min(window.devicePixelRatio || 1, 2);
  cv.width = cv.clientWidth * dpr; cv.height = 96 * dpr;

  function draw() {{
    var w = cv.width, h = cv.height;
    ctx.clearRect(0, 0, w, h);
    if (hist.length < 2) return;
    var max = Math.max.apply(null, hist), min = Math.min.apply(null, hist);
    var span = Math.max(max - min, 4);
    ctx.beginPath();
    for (var i = 0; i < hist.length; i++) {{
      var x = (i / (hist.length - 1)) * (w - 2) + 1;
      var y = h - ((hist[i] - min) / span) * (h - 12) - 6;
      i ? ctx.lineTo(x, y) : ctx.moveTo(x, y);
    }}
    ctx.strokeStyle = '#3fb950'; ctx.lineWidth = 2 * dpr;
    ctx.lineJoin = 'round'; ctx.lineCap = 'round'; ctx.stroke();
  }}

  function stats() {{
    if (!hist.length) return;
    var s = 0, mx = 0, mn = 1e9;
    for (var i = 0; i < hist.length; i++) {{
      s += hist[i]; if (hist[i] > mx) mx = hist[i]; if (hist[i] < mn) mn = hist[i];
    }}
    document.getElementById('pmin').textContent = Math.round(mn) + ' ms';
    document.getElementById('pavg').textContent = Math.round(s / hist.length) + ' ms';
    document.getElementById('pmax').textContent = Math.round(mx) + ' ms';
  }}

  var last = 0;
  function tick() {{
    var t0 = performance.now();
    sent++;
    fetch('/ping?t=' + Date.now(), {{ cache: 'no-store' }})
      .then(function (r) {{ return r.json(); }})
      .then(function (d) {{
        var rtt = performance.now() - t0;
        hist.push(rtt);
        if (hist.length > 120) hist.shift();
        document.getElementById('rtt').innerHTML =
          Math.round(rtt) + '<span class="unit">ms</span>';
        document.getElementById('sent').textContent = sent;
        document.getElementById('lost').textContent = lost;
        document.getElementById('loss').textContent =
          (lost / sent * 100).toFixed(1) + '%';
        document.getElementById('clock').textContent =
          new Date(d.server_ms).toLocaleTimeString('zh-CN', {{ hour12: false }});
        dot.className = 'dot ok';
        stats(); draw();

        if (sent >= 30) {{
          var lr = lost / sent;
          var v = document.getElementById('verdict');
          if (lr === 0 && rtt < 30) {{
            v.innerHTML = '<b>链路优秀。</b>可以按路线图继续 —— 这个延迟做座舱操作完全够用。';
          }} else if (lr < 0.02 && rtt < 120) {{
            v.innerHTML = '<b>链路可用。</b>延迟偏高，仪表显示没问题，' +
              '密集操作会略有迟滞。建议记下这组数字，和 Tailscale 方案对比。';
          }} else {{
            v.innerHTML = '<b>链路勉强。</b>丢包或延迟已经会影响操作手感，' +
              '建议换 ③ Tailscale 或 ④ 中继再测一次对比。';
          }}
        }}
      }})
      .catch(function () {{
        lost++;
        document.getElementById('lost').textContent = lost;
        document.getElementById('loss').textContent =
          (lost / sent * 100).toFixed(1) + '%';
        dot.className = 'dot bad';
      }});
  }}

  tick();
  timer = setInterval(tick, 250);
}})();
</script>
</body></html>"""


# ---------------------------------------------------------------- 遥测汇聚

class TelemetryHub:
    """接收 mock / Export.lua 发来的 UDP 帧，保存最新一帧与统计。

    P0 阶段的桥接服务简化版：不做归一化、不做鉴权、不做多客户端状态，
    只做「收 → 存 → 吐」。P1 换 Rust 之后这个类会被替换掉，
    但它定义的 /state JSON 结构会被沿用。
    """

    def __init__(self, window: int = 120):
        self._lock = threading.Lock()
        self._latest: dict | None = None
        self._sys: dict | None = None
        self._sys_at = 0.0
        # 燃油历史，用来算消耗率。不直接信 Export.lua 的 FuelConsumption ——
        # 那个字段的单位在各机型/版本上并不统一（kg/s 还是 kg/h 说不准），
        # 用相邻采样的差值算出来才和真实读数自洽。
        self._fuel_hist: collections.deque = collections.deque(maxlen=30)
        self._seq = 0
        self._rx = 0
        self._bad = 0
        self._last_rx = 0.0
        self._times: collections.deque = collections.deque(maxlen=window)

    @staticmethod
    def _nonfinite(v) -> bool:
        """递归找非有限数。1e400 这种会被 json 解析成 inf，也要挡住。"""
        if isinstance(v, float) and not math.isfinite(v):
            return True
        if isinstance(v, dict):
            return any(TelemetryHub._nonfinite(x) for x in v.values())
        if isinstance(v, (list, tuple)):
            return any(TelemetryHub._nonfinite(x) for x in v)
        return False

    def note_bad(self) -> None:
        with self._lock:
            self._bad += 1

    def feed(self, data: bytes) -> dict | None:
        """喂一帧。返回解析后的对象，解析失败返回 None。

        两类报文走同一条 UDP：
          主帧     {"t":..,"alt":.., ...}        60Hz，实时仪表
          慢变量   {"sys":{...}}                 1Hz，燃油/温度/液压/舵面
        靠顶层有没有 "sys" 区分。慢变量不参与 hz / age 的统计 —— 它一秒
        才来一次，混进去会把「上游到底活没活」这个判断带偏。

        脏帧（非法 JSON / 非对象 / NaN / Inf）一律拒收并计入 bad，
        保留上一帧好数据 —— 输出非法 JSON 比丢一帧严重得多。
        """
        try:
            obj = json.loads(data.decode("utf-8"), parse_constant=_reject_constant)
            if not isinstance(obj, dict):
                raise ValueError("not an object")
            if self._nonfinite(obj):
                raise ValueError("non-finite number in frame")
        except Exception:
            with self._lock:
                self._bad += 1
            return None

        sys_obj = obj.get("sys")
        if isinstance(sys_obj, dict):
            fuel = sys_obj.get("fuel")
            fuelx = sys_obj.get("fuelx")
            # 油量字段类型不对就整包拒收：之前直接 float(fuelx) 会让一个脏包
            # 把 UDP 监听线程打死，而把脏字符串存进 _sys 又会让面板算出 NaN。
            # 宁可这一秒慢变量保持上一包，也不给假数。
            for v in (fuel, fuelx):
                if v is not None and not (isinstance(v, (int, float))
                                          and not isinstance(v, bool)):
                    with self._lock:
                        self._bad += 1
                    return None
            now = time.time()
            with self._lock:
                self._sys = sys_obj
                self._sys_at = now
                self._rx += 1
                if isinstance(fuel, (int, float)) and not isinstance(fuel, bool):
                    fx = fuelx if isinstance(fuelx, (int, float)) else 0
                    total = float(fuel) + float(fx)
                    # 油量**上升**只可能是加油、重新开始任务、换飞机 —— 都不
                    # 是「在燃烧」，旧历史留着会把斜率算成一个假的小数字，
                    # 续航跟着乱报。遇到就清空重算，宁可前几秒没有读数。
                    #
                    # 阈值必须跟量级走，不能写死一个数：公斤机型加满油会跳几
                    # 千，比例机型整个量程才 0–1，用一个固定阈值必然有一种机
                    # 型永远判不出来。
                    eps = 2e-4 if total <= 10 else 0.02
                    if self._fuel_hist and total > self._fuel_hist[-1][1] + eps:
                        self._fuel_hist.clear()
                    self._fuel_hist.append((now, total))
            return None

        now = time.time()
        with self._lock:
            self._latest = obj
            self._seq += 1
            self._rx += 1
            self._last_rx = now
            self._times.append(now)
        return obj

    def snapshot(self) -> dict:
        with self._lock:
            now = time.time()
            hz = 0.0
            if len(self._times) >= 2:
                span = self._times[-1] - self._times[0]
                if span > 0:
                    hz = (len(self._times) - 1) / span
            age_ms = int((now - self._last_rx) * 1000) if self._last_rx else None
            # 超过 2 秒没收到，认为上游已停，别让客户端看着旧数据以为还活着
            fresh = age_ms is not None and age_ms < 2000

            # 慢变量：同样有失效判定，但窗口放宽到 5 秒（它本来就 1Hz，
            # 卡 2 秒会因为网络抖动频繁闪成「无数据」）
            sys_age = int((now - self._sys_at) * 1000) if self._sys_at else None
            sys_fresh = sys_age is not None and sys_age < 5000
            sys_out = dict(self._sys) if (self._sys and sys_fresh) else None
            if sys_out is not None:
                ff, endurance = self._fuel_rate()
                sys_out["ff"] = ff                  # kg/h，负值表示在减少
                sys_out["endurance_s"] = endurance  # 按当前流量还能飞多久

            return {
                "server_ms": int(now * 1000),
                "seq": self._seq,
                "has_data": self._latest is not None and fresh,
                "frame": self._latest if fresh else None,
                "sys": sys_out,
                "sys_age_ms": sys_age,
                "stats": {
                    "rx": self._rx,
                    "bad": self._bad,
                    "hz": round(hz, 1),
                    "age_ms": age_ms,
                },
            }

    def _fuel_rate(self) -> tuple[float | None, int | None]:
        """用总油量的斜率算消耗率（kg/h），顺带算续航秒数。

        取窗口首尾而不是相邻两点：单点差值的噪声太大，而燃油这种量
        一秒只变零点几公斤，相邻两点根本分辨不出来。要求首尾跨度至少
        3 秒，否则不给结论 —— 给个假数字比不给更糟。
        """
        if len(self._fuel_hist) < 2:
            return None, None
        t0, f0 = self._fuel_hist[0]
        t1, f1 = self._fuel_hist[-1]
        span = t1 - t0
        if span < 3.0:
            return None, None
        rate = (f1 - f0) / span * 3600.0     # kg/h，通常为负
        cur = max(f1, 0.0)
        endurance = int(cur / -rate * 3600.0) if rate < -0.01 else None
        return round(rate, 1), endurance


HUB = TelemetryHub()


# ---------------------------------------------------------------- 输入汇聚

class InputHub:
    """收手机发来的操纵量，转发给 vJoy 进程。

    和遥测分开成两条流，因为它们的失败代价不同：
    遥测断了只是看不到数据，控制断了会让人以为杆在中位 —— 所以控制侧
    必须有自己的看门狗（在 vjoy_out.py 里，500ms 没消息就回中）。

    通道分两类，这个区分很重要：

      **回中类**（x/y/r，-1..1）
          松手就该回零。断线时全部归零是安全的。

      **保持类**（t 油门，0..1）
          松手**不该**回零 —— 油门就是要停在原地。所以它可以是缺省的：
          手机未解锁时不发这个字段，桥接和 vjoy_out 都不去碰这根轴，
          DCS 里的油门保持原样。断线看门狗也只回中，不动油门。
    """

    MAX_ABS = 1.0
    VJOY_STALE_S = 2.5
    INPUT_FRESH_S = 1.5
    SPRING = ("x", "y", "r")     # 松手回零的轴（视角移除后只剩这三根）
    HOLD = ("t",)                            # 松手保持的轴
    # 2026-12-21：用户在 Configure vJoy 里把 Device 1 按钮数调到 40，
    # 掩码跟着放宽 —— 否则 BTN31 起的按钮位在这里就被静默砍掉。
    MAX_BUTTONS = 40
    GAP_WINDOW = 100             # 到达间隔的滑动窗口（帧）

    def __init__(self):
        self._lock = threading.Lock()
        # vJoy 状态单独一把锁：snapshot() 会持有 _lock 再读它，
        # 共用一把 Lock 就是自死锁（Lock 不可重入）。
        self._vlock = threading.Lock()
        self._axes = {k: 0.0 for k in self.SPRING}
        self._axes["t"] = None               # None = 手机没在管油门
        self._buttons = 0
        self._seq = 0
        self._last_rx = 0.0
        self._secure: bool | None = None    # 最近一帧走的是不是 TLS；None = 还没收到过
        self._sink: tuple[str, int] | None = None
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self._vjoy: dict = {}
        # 到达间隔：均值好看不代表能用，摇杆怕的是偶发的长间隔（"杆卡了一下"）。
        # 用滑动窗口而不是累计值 —— 一次卡顿不该永久污染统计。
        self._gaps: collections.deque[float] = collections.deque(maxlen=self.GAP_WINDOW)

    def set_sink(self, host: str, port: int) -> None:
        self._sink = (host, port)

    def mark_vjoy(self, obj: dict) -> None:
        """vjoy_out.py 每隔一秒来报一次活。

        为什么值得专门做这条心跳：操纵链是「手机 → 桥接 → vjoy_out → 驱动
        → DCS」五跳，任何一跳断了，飞行员看到的现象都是**杆不动**。
        没有这条心跳，只能靠猜；有了它，桥接自己就能回答「操纵量到底走到
        第几跳断的」。
        """
        with self._vlock:
            self._vjoy = {
                "at": time.time(),
                "ok": bool(obj.get("ok", True)),
                "msg": str(obj.get("msg", ""))[:200],
            }

    def vjoy_status(self) -> dict:
        with self._vlock:
            v = dict(self._vjoy)
        if not v:
            return {"alive": False, "ok": False, "age_ms": None, "msg": "vjoy_out.py 没在跑"}
        age = time.time() - v["at"]
        return {
            "alive": age <= self.VJOY_STALE_S,
            "ok": v["ok"],
            "age_ms": int(age * 1000),
            "msg": v["msg"],
        }

    @classmethod
    def _clamp(cls, v) -> float:
        """-1..1。非数字、NaN、Inf 全部当 0 —— 绝不能把 NaN 传进驱动。"""
        try:
            f = float(v)
        except (TypeError, ValueError):
            return 0.0
        if f != f or f in (float("inf"), float("-inf")):
            return 0.0
        return max(-cls.MAX_ABS, min(cls.MAX_ABS, f))

    @classmethod
    def _clamp01(cls, v) -> float:
        try:
            f = float(v)
        except (TypeError, ValueError):
            return 0.0
        if f != f or f in (float("inf"), float("-inf")):
            return 0.0
        return max(0.0, min(1.0, f))

    def feed(self, obj: dict, secure: bool | None = None) -> dict:
        axes = {k: self._clamp(obj.get(k, 0.0)) for k in self.SPRING}
        # 油门单独处理：字段缺失表示「这次别管油门」，不能当成 0，
        # 否则手机一解锁中没动油门，DCS 里的油门就被拽到慢车。
        raw_t = obj.get("t")
        axes["t"] = None if raw_t is None else self._clamp01(raw_t)

        try:
            buttons = int(obj.get("b", 0)) & ((1 << self.MAX_BUTTONS) - 1)
        except (TypeError, ValueError):
            buttons = 0

        with self._lock:
            now = time.time()
            # 间隔只统计"连续帧"：超过 0.5s 视为断流，不把断流后的第一帧算成抖动
            if self._last_rx and (now - self._last_rx) < 0.5:
                self._gaps.append((now - self._last_rx) * 1000.0)
            # 这一帧是从 https 还是 http 进来的。放进快照和回包，
            # 页面就能在顶栏直说「链路 http」—— 主屏 standalone 没有地址栏，
            # 用户没法从界面上看出自己开的是哪个入口。
            if secure is not None:
                self._secure = secure
            self._axes = dict(axes)
            self._buttons = buttons
            self._seq += 1
            self._last_rx = now
            seq = self._seq
            sink = self._sink
            gap_max = max(self._gaps) if self._gaps else None

        if sink:
            payload = {k: v for k, v in axes.items() if v is not None}
            payload["b"] = buttons
            payload["seq"] = seq
            try:
                self._sock.sendto(json.dumps(payload).encode(), sink)
            except OSError:
                pass
        return {"axes": axes, "buttons": buttons, "seq": seq, "gap_max": gap_max}

    def gap_stats(self) -> dict | None:
        with self._lock:
            gaps = list(self._gaps)
        if not gaps:
            return None
        total = sum(gaps)
        return {
            "avg_ms": round(total / len(gaps), 1),
            "max_ms": round(max(gaps), 1),
            "rate_hz": round(len(gaps) * 1000.0 / total, 1) if total else None,
            "window": len(gaps),
        }

    def snapshot(self) -> dict:
        stats = self.gap_stats()
        with self._lock:
            age = (time.time() - self._last_rx) if self._last_rx else None
            return {
                "axes": dict(self._axes),
                "buttons": self._buttons,
                "seq": self._seq,
                "age_ms": int(age * 1000) if age is not None else None,
                "forwarding": self._sink is not None,
                "secure": self._secure,
                "vjoy": self.vjoy_status(),
                # 到达间隔：avg 看出帧率、max 看抖动。摇杆能不能用，看的是 max。
                "gap_ms": stats,
            }

    def brief(self) -> dict:
        """给辅助面板用的极小摘要，塞进 /state 一起发。

        面板上是 1Hz 轮询，snapshot() 里那些 vjoy/forwarding 诊断信息对它
        全是噪声。它真正需要知道的只有一件事：**杆现在是不是在中位**。

        原因在「配平」这个值上：DCS 的 Export API 根本不提供配平位置，
        唯一能反推的办法是「杆回中时读舵面偏度」。而要判断杆回没回中，
        只有桥接同时握着操纵量和遥测，别的地方都拿不到。
        """
        with self._lock:
            age = (time.time() - self._last_rx) if self._last_rx else None
            axes = dict(self._axes)
            seq = self._seq
        t = axes.get("t")
        return {
            "live": age is not None and age <= self.INPUT_FRESH_S,
            "age_ms": int(age * 1000) if age is not None else None,
            "x": round(axes.get("x") or 0.0, 3),
            "y": round(axes.get("y") or 0.0, 3),
            "r": round(axes.get("r") or 0.0, 3),
            "t": None if t is None else round(t, 3),
            "seq": seq,
        }


INPUT = InputHub()
_last_input_peer: str | None = None


class Recorder:
    """把收到的每一帧落成 jsonl，用于回放和回归。

    为什么记两份时间：
        `d.t`  是 DCS 的模型时间，暂停/加载时会跳变甚至倒退；
        `w`    是主机墙钟毫秒偏移，回放时按它控制节奏才能还原真实观感。
    只记一种都会在某些场景下还原失真。
    """

    def __init__(self, path: str):
        self.path = path
        self._f = open(path, "w", encoding="utf-8")
        # t0 在**第一帧**到达时才定，不是进程启动时。
        # 否则「桥接先起、游戏后开」的常见顺序会让录制开头带一长段静默，
        # 回放时这段空白也要等一遍。
        self._t0: float | None = None
        self._n = 0

    def write(self, frame: dict) -> None:
        now = time.time()
        if self._t0 is None:
            self._t0 = now
        w = int((now - self._t0) * 1000)
        self._f.write(
            json.dumps({"w": w, "d": frame}, ensure_ascii=False, separators=(",", ":")) + "\n"
        )
        self._n += 1
        if self._n % 30 == 0:       # 每 0.5 秒落一次盘：被强杀最多丢半秒
            self._f.flush()

    @property
    def count(self) -> int:
        return self._n

    def close(self) -> None:
        try:
            self._f.flush()
            self._f.close()
        except Exception:
            pass


def udp_listener(port: int, hub: TelemetryHub, stop: threading.Event,
                 recorder: Recorder | None = None) -> None:
    """只绑回环：mock 与 Export.lua 都发到本机，不该暴露到局域网。"""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind(("127.0.0.1", port))
    except OSError as e:
        print(f"  [x] UDP {port} 绑定失败：{e}（可能已被占用）")
        s.close()
        return

    s.settimeout(1.0)
    print(f"  UDP 监听 127.0.0.1:{port} —— 等待 mock 或 DCS 发数据")
    if recorder:
        print(f"  录制中 -> {recorder.path}")
    try:
        while not stop.is_set():
            try:
                data, _ = s.recvfrom(16384)
            except socket.timeout:
                continue
            except OSError:
                break
            try:
                frame = hub.feed(data)
            except Exception as e:
                # 单个坏包不许结束监听线程：线程一死，后面所有遥测都收不到，
                # /state 会永久冻结，而且从外面看不出原因。
                hub.note_bad()
                print(f"  [!] 遥测帧处理异常（已跳过）：{e}")
                continue
            if frame is not None and recorder is not None:
                recorder.write(frame)
    finally:
        s.close()


# ---------------------------------------------------------------- 服务

class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"   # 开 keep-alive，这样 RTT 才反映真实链路而不是每次都重建 TCP
    server_version = "DCSBeacon/0.1"

    # 关键：关掉 Nagle。
    #
    # 我们把响应分两次写（状态行+头部一次，body 一次），都是小包。
    # Nagle 会把第二个小包扣住，等第一个包的 ACK；而 Android 的延迟 ACK
    # 会等 100–200ms 才回。两者凑在一起，实测有线上 RTT 从 2ms 涨到 900ms。
    # 走 USB（adb reverse）时因为 adbd 在中间转发，这个效应被掩盖了，
    # 换成真实 Wi-Fi 才暴露出来 —— 典型的「挪到真链路才炸」的问题。
    disable_nagle_algorithm = True

    def log_message(self, fmt, *args):
        # /ping 每 250ms 一次，全打出来会把控制台刷爆；只记录页面级请求。
        # 外网扫描器（路径千奇百怪，正好绕开这个静音名单）另走
        # note_public_request() 降噪 —— 每秒十几行的「[外网IP] GET …」
        # 会把 [input] / 防火墙 这些真正要看的行整个淹掉。
        try:
            msg = fmt % args
        except Exception:
            msg = str(fmt)
        if "/ping" in msg or "/input" in msg or "/vjoy" in msg:
            return
        if not _peer_is_local(self.client_address[0]):
            note_public_request(self.client_address[0])
            return
        sys.stderr.write(f"  [{self.client_address[0]}] {msg}\n")

    def _send(self, code: int, body: bytes, ctype: str):
        """把状态行 + 头部 + 响应体合成**一次** write 发出去。

        标准写法是先 send_response/send_header 再单独写 body，也就是两个
        小包。在本机环回上这没任何问题（实测 0.21ms），但走 USB / 真实
        链路就不行：第二个小包会撞上 Nagle 与 delayed-ACK 的相互等待，
        实测给每个请求凭空加了 20–45ms。

        这类毛病在本机测不出来，只有在「延迟不可忽略且不是环回」的链路
        上才现形 —— 所以统一压成一个包，不依赖对端和对端协议栈的脾气。
        """
        reason = self.responses.get(code, ("Unknown", ""))[0]
        head = (
            f"HTTP/1.1 {code} {reason}\r\n"
            f"Server: {self.server_version}\r\n"
            f"Date: {self.date_time_string()}\r\n"
            f"Content-Type: {ctype}\r\n"
            f"Content-Length: {len(body)}\r\n"
            f"Cache-Control: no-store\r\n"
            f"Access-Control-Allow-Origin: *\r\n"
            f"\r\n"
        ).encode("latin-1")
        try:
            self.wfile.write(head + body)
        except (BrokenPipeError, ConnectionResetError):
            pass
        # 页面级请求落一行到 .tls.log：能回答「请求到底到没到服务端、
        # 服务端回没回、走的 TLS 还是明文」。50Hz 的三条数据通道不记。
        if not any(k in self.path for k in ("/input", "/vjoy", "/ping")):
            secure = isinstance(self.connection, ssl.SSLSocket)
            tls_log(f"REQ   {self.client_address[0]} {'TLS' if secure else 'PLAIN'}"
                    f" {code} {self.path}")

    def do_GET(self):
        u = urlparse(self.path)
        # 尾部斜杠归一化。iPad/iPhone 的地址栏经常把 `/panel` 自动补成
        # `/panel/`，而路由是精确匹配 —— 手机上看到的就是一句「not found」，
        # 看着像服务没起。这种细节不该让用户去记。
        path = u.path.rstrip("/") or "/"
        local_ip = self.connection.getsockname()[0]

        if path == "/ping":
            body = json_bytes({
                "now": time.time(),
                "server_ms": int(time.time() * 1000),
                "uptime_s": round(time.time() - START_TIME, 1),
                "peer": self.client_address[0],
            })
            self._send(200, body, "application/json")
            return

        if path == "/state":
            st = HUB.snapshot()
            # 面板要靠操纵量判断「杆是否回中」才能反推配平，所以一并带上。
            # 控制器没连时也无害，只是个 live=false 的小对象。
            st["input"] = INPUT.brief()
            body = json_bytes(st)
            self._send(200, body, "application/json")
            return

        if path == "/input":
            # 只读快照，用来确认手机端的操纵量有没有真的到桥接、转发有没有开
            body = json_bytes(INPUT.snapshot())
            self._send(200, body, "application/json")
            return

        if path == "/info":
            body = json_bytes({
                "ipv4": enumerate_ipv4(),
                "ipv6": global_ipv6_addresses(),
                "uptime_s": round(time.time() - START_TIME, 1),
                # 0 表示这台机器没开 HTTPS —— 页面上就该提示「去重启成 https 版」，
                # 而不是给一条打不开的链接。
                "https_port": TLS_PORT,
            }, indent=2)
            self._send(200, body, "application/json")
            return

        if path in ("/", "/index.html"):
            html = page_html(self.server.server_address[1]).replace(
                "{server_ip}", str(local_ip)
            )
            self._send(200, html.encode("utf-8"), "text/html; charset=utf-8")
            return

        if path in ("/panel", "/panel.html"):
            self._send(200, panel_body(), "text/html; charset=utf-8")
            return

        if path in ("/yoke", "/yoke.html"):
            self._send(200, yoke_body(), "text/html; charset=utf-8")
            return

        # 描述文件走 HTTP 下载：装证书这一步本身不需要 https，
        # 而让 iPad 直接打开链接去装，比 AirDrop/邮件少折腾一次。
        # 连字符别名是给「某些客户端把点号吃掉」兜的，顺手也给 /ca。
        if path in ("/ca.mobileconfig", "/ca-mobileconfig", "/profile.mobileconfig", "/ca"):
            prof = Path(__file__).resolve().parent / "certs" / "dcs-peripheral-ca.mobileconfig"
            if not prof.is_file():
                self._send(404, b"no profile: run python tools/make-cert.py",
                           "text/plain; charset=utf-8")
                return
            self._send(200, prof.read_bytes(), "application/x-apple-aspen-config")
            return

        # 404 也给人话：把可用入口列出来，拼错了能自己看出来
        self._send(404, not_found_html(self.path), "text/html; charset=utf-8")

    # ------------------------------------------------------------ 控制入口
    #
    # 为什么控制走 HTTP POST 而不是另开一条裸 TCP：
    #   手机经 USB 接进来时，唯一现成的隧道是 `adb reverse tcp:8080`，
    #   它只转 TCP，不转 UDP。既然拥有一条 keep-alive 的 HTTP 连接，
    #   就沿用它，少一层自研协议、少一处能出错的地方。
    #   50Hz 下每包 ~40 字节 + 头部，USB 上可忽略。
    #
    # 为什么响应体只有 {"s":n}：
    #   50Hz × 每字节都是白扔的带宽。序号够手机判断「对端还活着」。
    def do_POST(self):
        u = urlparse(self.path)
        if u.path not in ("/input", "/vjoy", "/cmd"):
            self._send(404, b"not found", "text/plain; charset=utf-8")
            return

        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            n = 0
        # 控制报文只该有几十字节。超过 4KB 一律当异常丢弃，
        # 免得某个客户端发错东西把内存吃掉。
        if n <= 0 or n > 4096:
            self._send(413, b"bad length", "text/plain; charset=utf-8")
            return

        try:
            obj = json.loads(self.rfile.read(n).decode("utf-8", "replace"))
        except Exception:
            obj = None
        if not isinstance(obj, dict):
            self._send(400, b"bad json", "text/plain; charset=utf-8")
            return

        if u.path == "/vjoy":
            INPUT.mark_vjoy(obj)
            self._send(200, b'{"ok":1}', "application/json")
            return

        if u.path == "/cmd":
            # 座舱操作转发：{dev, cmd, val} → UDP 127.0.0.1:5020（Export.lua 收）
            #
            # dev/cmd 的具体含义由飞机决定，我们不解释，但**格式必须校验**：
            # Export.lua 只认 ^(%d+):(%d+):(%-?[%d%.]+)$。NaN / Inf /
            # 科学计数法（1e+300）/ 负设备号都会变成永远等不到回执的废命令，
            # 而旧实现还照样回 ok:1。宁可在这里 400，也别让 iPad 干等。
            try:
                dev = int(obj.get("dev"))
                cmd = int(obj.get("cmd"))
                val = float(obj.get("val", 1))
            except (TypeError, ValueError):
                self._send(400, b'{"ok":0,"err":"bad fields"}', "application/json")
                return
            if not (0 <= dev <= 999999 and 0 <= cmd <= 999999) \
                    or not math.isfinite(val) or abs(val) > 1e6:
                self._send(400, b'{"ok":0,"err":"out of range"}', "application/json")
                return
            # 定点小数，去掉尾随 0 和小数点；绝不用 :g（会产生 1e+300）
            val_s = ("%.4f" % val).rstrip("0").rstrip(".")
            if val_s in ("", "-0"):
                val_s = "0"
            line = f"{dev}:{cmd}:{val_s}"
            raw = line.encode("ascii")
            # 双通道：UDP（实测 DCS 那边收不到，先留着）+ 文件（确定能用）。
            # 文件是兜底，不能省 —— 没有它这条链路目前是断的。
            try:
                with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                    s.sendto(raw, ("127.0.0.1", CMD_UDP_PORT))
            except OSError:
                pass
            ok, err = write_cmd_file(line)
            if not ok:
                self._send(500, json_bytes({"ok": 0, "err": err}), "application/json")
                return
            self._send(200, b'{"ok":1}', "application/json")
            return

        # 连接对象是不是 SSLSocket，就是这一帧走没走 https 的唯一判据。
        _secure = isinstance(self.connection, ssl.SSLSocket)
        st = INPUT.feed(obj, secure=_secure)
        # 「谁在喂操纵量」只在来源变化时打一行。
        # 这条是为了一个很贵的坑：手机 App 没关、iPad 页面又开着，两边同时 POST，
        # 杆量会一半被覆盖成别人的值，现象是「杆一顿一顿回中」，光看数字查不出来。
        # 打一次来源，一眼就能看出有几个客户端在抢。
        global _last_input_peer
        if self.client_address[0] != _last_input_peer:
            _last_input_peer = self.client_address[0]
            print(f"  [input] 操纵量来源 → {_last_input_peer}")
        # 顺手把 vJoy 的状态塞进回包：手机每帧都会读这个响应，于是
        # 「虚拟摇杆没起来 / 缺轴」不用额外查询、不用额外轮询，顺路就
        # 送到屏幕上了。多几个字节，省一个接口。
        #   0 = vjoy_out 没在跑   1 = 就绪   2 = 在跑但有轴/按钮不可用
        vs = INPUT.vjoy_status()
        flag = 1 if (vs["alive"] and vs["ok"]) else (2 if vs["alive"] else 0)
        # g = 近 100 帧里最长的到达间隔（ms）。客户端把它显示出来，
        # 就是为了让「均值 10ms」这种好看的数字不能掩盖偶发卡顿。
        g = st.get("gap_max")
        gtxt = "null" if g is None else ("%.1f" % g)
        body = ('{"s":%d,"v":%d,"g":%s,"sec":%d}'
                % (st["seq"], flag, gtxt, 1 if _secure else 0)).encode()
        self._send(200, body, "application/json")


class V4Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True
    # 默认 backlog 只有 5。客户端 10Hz 轮询时，一旦不复用长连接，
    # 新建连接的速度就会超过 accept 的速度，表现为「连接被拒绝」。
    request_queue_size = 64

    def handle_error(self, request, client_address):
        # 默认实现打一整段 traceback 到 stderr。外网扫描器半路断开、
        # 发垃圾字节掐掉连接，都会走到这里 —— 每秒十几段 traceback
        # 能把窗口彻底淹掉。断连是常态，静默即可（TLS 版同理见上）。
        pass


class V6Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True
    address_family = socket.AF_INET6
    request_queue_size = 64

    handle_error = V4Server.handle_error


class TLS4Server(V4Server):
    """HTTPS 版本 —— 把握手从 accept 线程挪到每个连接自己的线程。

    之前的写法是在**监听 socket 上** wrap_socket（`server.socket =
    ctx.wrap_socket(server.socket, server_side=True)`）。那样 TLS 握手发生在
    `serve_forever()` 里的 `accept()` 内部，也就是主线程：
    任何一个「TCP 连上了但迟迟不发 ClientHello」的对端 —— 浏览器的预连接、
    iOS 的探测、掉线留下的半开连接 —— 都会让 accept 卡住，
    此后**所有**新连接都排在后面拿不到处理，8443 看起来就是彻底死了，
    而 8080 照常工作。症状正是「刚才还能打开，现在打不开」，且不带任何报错。

    所以这里只 accept 裸 TCP，把握手丢进线程池的线程里做：
    一个握手慢/失败只毁掉它自己那条连接。

    同一个端口还兼收**明文 HTTP**：地址栏里只写 `ip:8443` 时 Safari 默认按
    http 发，请求会被当成坏 TLS 记录掐掉，用户看到的就是「打不开网页」。
    TLS 记录的第一个字节固定是 0x16，一眼就分得出来，所以两种都收。
    """
    ssl_ctx: ssl.SSLContext | None = None

    def process_request(self, request, client_address):
        threading.Thread(target=self._tls_serve, args=(request, client_address),
                         daemon=True).start()

    def _tls_serve(self, request, client_address):
        # 先偷看一个字节再决定怎么伺候：
        #   0x16 = TLS handshake record → 正常 HTTPS
        #   其它（'G' 'P' 'H' ...）= 明文 HTTP 打到了这个端口上
        #
        # 为什么需要后一种：iOS 的地址栏里只写 `192.168.137.1:8443` 时，
        # Safari **默认按 http 发**（它不会给非 443 端口自动升 https）。
        # 而 8443 只讲 TLS，于是明文请求被当成坏记录直接掐断，
        # 用户在屏幕上看到的就是「打不开网页」/「已丢失网络连接」。
        # 同源的两件事：被"跳回 http"、以及这个端口看起来彻底不通。
        # 既然一个字节就能分辨，那就两种都收 —— 明文进来照样给页面，
        # 页面自己会用顶栏的 http 标记 + 体感引导告诉用户该怎么换。
        try:
            request.settimeout(20)
            first = request.recv(1, socket.MSG_PEEK)
        except OSError as e:
            tls_log(f"ABORT {client_address[0]} {type(e).__name__}")
            _safe_close(request)
            return
        if not first:
            _safe_close(request)
            return

        if first[0] == 0x16:
            try:
                conn = self.ssl_ctx.wrap_socket(request, server_side=True)
            except ssl.SSLError as e:
                # 这一类才值得追：证书被拒、协议/密码套件谈不拢、iOS 判证书不合规。
                tls_log(f"FAIL  {client_address[0]} SSLError: {e}")
                _safe_close(request)
                return
            except OSError as e:
                # 10053/10054 之类 = 对端自己断开（浏览器预连接被取消是常态），
                # 和「证书被拒」是两回事，别混在一起看。
                tls_log(f"ABORT {client_address[0]} {type(e).__name__}")
                _safe_close(request)
                return
            tls_log(f"OK    {client_address[0]} {conn.version()} {conn.cipher()[0]}")
        else:
            conn = request
            tls_log(f"PLAIN {client_address[0]} http-on-tls-port")

        try:
            # 180 秒：yoke 是 50Hz 长连接，本来不会空闲这么久；
            # 用户切后台忘了关时，别让线程和连接永远挂着。
            conn.settimeout(180)
        except OSError:
            pass
        try:
            self.finish_request(conn, client_address)
        except Exception:
            pass          # 客户端半路断开是常态，别刷屏
        finally:
            _safe_close(conn)

    def handle_error(self, request, client_address):
        # 超时/断连走这里。默认实现会打一整段 traceback，一条一条淹掉有用的日志。
        pass


# ---------------------------------------------------------------- 启动

def start_servers(port: int, ipv4_only: bool,
                  tls_port: int = 0, tls_cert: str | None = None,
                  tls_key: str | None = None) -> list:
    global TLS_PORT
    servers = []

    try:
        s4 = V4Server(("0.0.0.0", port), Handler)
        threading.Thread(target=s4.serve_forever, daemon=True).start()
        servers.append(("IPv4 0.0.0.0", s4))
    except OSError as e:
        print(f"  [x] IPv4 :{port} 起不来 —— {e}")

    if not ipv4_only:
        try:
            s6 = V6Server(("::", port), Handler)
            threading.Thread(target=s6.serve_forever, daemon=True).start()
            servers.append(("IPv6 ::", s6))
        except OSError as e:
            print(f"  [–] IPv6 :{port} 不可用（{e}），仅 IPv4 运行")

    # HTTPS 单独一个端口：8080 继续留给 vjoy_out 的内部回报（它写死了 http），
    # 8443 才是 iPad 用的那个。iOS 只对安全上下文发传感器数据，所以体感必须有它。
    if tls_port and tls_cert and tls_key:
        try:
            ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            ctx.minimum_version = ssl.TLSVersion.TLSv1_2
            ctx.load_cert_chain(tls_cert, tls_key)
            st = TLS4Server(("0.0.0.0", tls_port), Handler)
            st.ssl_ctx = ctx          # 监听 socket 保持裸 TCP，握手在每连接的线程里做
            threading.Thread(target=st.serve_forever, daemon=True).start()
            servers.append(("HTTPS", st))
            TLS_PORT = tls_port
        except Exception as e:
            print(f"  [x] HTTPS :{tls_port} 起不来 —— {e}")
            print("      （证书缺失或过期？python tools/make-cert.py）")

    return servers


def main() -> int:
    ap = argparse.ArgumentParser(description="多端 DCS 外设 · 可达性信标")
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--ipv4-only", action="store_true", help="不监听 IPv6")
    ap.add_argument("--udp-in", type=int, default=5010,
                    help="遥测 UDP 端口，0 表示不接收遥测")
    ap.add_argument("--record", metavar="PATH", default=None,
                    help="把收到的每一帧录成 jsonl，用于回放与回归")
    ap.add_argument("--input-out", metavar="HOST:PORT", default="127.0.0.1:5011",
                    help="把手机发来的操纵量转成 UDP 发给 vjoy_out.py"
                         "（默认 127.0.0.1:5011，给 none 关闭转发）")
    ap.add_argument("--usb", action="store_true",
                    help="USB / adb 隧道模式：不列 Wi-Fi 地址、不提 HTTPS —— 手机走的是 127.0.0.1")
    ap.add_argument("--tls-port", type=int, default=0,
                    help="额外开一个 HTTPS 端口（iPad 体感必须有 https），如 8443")
    ap.add_argument("--tls-cert", default=None, help="服务端证书 PEM")
    ap.add_argument("--tls-key", default=None, help="服务端私钥 PEM")
    args = ap.parse_args()

    stop = threading.Event()
    recorder = None
    if args.record:
        p = Path(args.record)
        # 给目录就按时间戳自动命名：同一条命令跑两次不会把上次的录制覆盖掉
        if args.record.endswith(("/", "\\")) or p.is_dir():
            p.mkdir(parents=True, exist_ok=True)
            p = p / f"dcs-{datetime.now():%Y%m%d-%H%M%S}.jsonl"
        p.parent.mkdir(parents=True, exist_ok=True)
        recorder = Recorder(str(p))

    print()
    print("═" * 62)
    print("  可达性信标 · " + ("手机走 USB 隧道（adb reverse）" if args.usb
                             else "用手机浏览器打开下面任意一个地址"))
    print("═" * 62)

    servers = start_servers(args.port, args.ipv4_only,
                            args.tls_port, args.tls_cert, args.tls_key)
    if not servers:
        print("  [x] 没有成功监听任何地址，检查端口是否被占用")
        return 1

    if args.udp_in:
        threading.Thread(
            target=udp_listener,
            args=(args.udp_in, HUB, stop, recorder),
            daemon=True,
        ).start()

    # 控制转发目标。解析不出来就明确报错，不要静默按默认值跑 ——
    # 否则「杆没反应」会变成又一个查不出原因的谜。
    if args.input_out and args.input_out.lower() != "none":
        try:
            ih, ip = args.input_out.rsplit(":", 1)
            INPUT.set_sink(ih.strip("[]"), int(ip))
        except ValueError:
            print(f"  [x] --input-out 格式应为 host:port，收到 {args.input_out!r}")
            return 1

    if args.usb:
        # USB 模式只印这一条。手机是经 adb reverse 把 127.0.0.1:<port> 接到这台
        # 机器的，局域网 IP 走的是另一条完全不同的路（Wi-Fi），在这儿全列出来
        # 只会让人去打开一个「有时候能通」的地址，然后以为 USB 坏了。
        print()
        print("· 手机打开")
        print(f"  http://127.0.0.1:{args.port}/yoke")
        tips = [
            f"隧道断了用 adb reverse tcp:{args.port} tcp:{args.port} 重建（本窗口的看守会自动试）",
            "页面上能看到 RTT 数字跳动 = 链路通；一直 --  = 不通",
        ]
        if args.udp_in:
            tips.append(f"遥测出口 http://127.0.0.1:{args.port}/state —— Android 客户端读这个")
        if INPUT.snapshot()["forwarding"]:
            tips.append(f"操纵量转发到 {args.input_out} —— 手机 POST /input 即生效")
            tips.append("  没装 vJoy 也不会报错，只是 DCS 看不见轴；用 /input 可查收包数")
        if recorder:
            tips.append(f"正在录制到 {recorder.path} —— 关掉本窗口即结束")
    else:
        print()
        print("· 候选地址")
        n = 0
        for a in enumerate_ipv4():
            if a.get("virtual"):
                continue
            print(f"  http://{a['ip']}:{args.port}/          {a['adapter']}")
            n += 1
        for ip in global_ipv6_addresses():
            print(f"  http://[{ip}]:{args.port}/")
            n += 1
        if n == 0:
            print("  （没找到可用地址，检查 Wi-Fi 连接）")

        if args.tls_port and any(name == "HTTPS" for name, _ in servers):
            print()
            print("· HTTPS（iPad 体感 / 陀螺仪必须走这个）")
            for a in enumerate_ipv4():
                if a.get("virtual"):
                    continue
                print(f"  https://{a['ip']}:{args.tls_port}/yoke")
            print("  [i] 第一次用要把根证书装到 iPad 并信任，步骤见 docs/YOKE-IPAD.md")
            print(f"      iPad Safari 打开 http://<本机IP>:{args.port}/ca.mobileconfig 即可下载")
        elif args.tls_port:
            print()
            print("  [!] HTTPS 没起来 —— 体感将不可用（http 下 iOS 不给传感器数据）")

        tips = [
            "手机必须连同一个 Wi-Fi（或已接入同一 Tailscale 网络）",
            "首次启动 Windows 会弹防火墙框，务必勾选「专用网络」并允许",
            "页面上能看到 RTT 数字跳动 = 链路通；一直 --  = 不通",
            "逐个地址试，哪个通用哪个 —— 不同地址走的是不同路径",
        ]
        if args.udp_in:
            tips.append(f"遥测出口 http://<上面的IP>:{args.port}/state —— Android 客户端读这个")
        if recorder:
            tips.append(f"正在录制到 {recorder.path} —— 关掉本窗口即结束")
        if INPUT.snapshot()["forwarding"]:
            tips.append(f"操纵量转发到 {args.input_out} —— 手机 POST /input 即生效")
            tips.append("  没装 vJoy 也不会报错，只是 DCS 看不见轴；用 /input 可查收包数")

    print()
    print("· 提示")
    for i, t in enumerate(tips, 1):
        print(f"  {i}) {t}")
    print()
    print(f"  服务端时间 {datetime.now().strftime('%H:%M:%S')}   Ctrl+C 退出")
    print("═" * 62)
    print()

    try:
        while True:
            time.sleep(3600)
    except KeyboardInterrupt:
        print("\n  已停止。")
    finally:
        stop.set()
        for _, s in servers:
            try:
                s.shutdown()
            except Exception:
                pass
        if recorder:
            recorder.close()
            print(f"  录制结束：{recorder.count} 帧 -> {recorder.path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
