# -*- coding: utf-8 -*-
"""
ZenithProxy 启动器（多实例 · 深色圆角 UI）

- 单窗口，左侧实例列表可切换；可添加已有实例 / 新建实例（自动复制程序与插件）
- 每个实例单独保存账号类型（离线 / 正版设备码）、密码、端口、白名单
- 代理在后台运行（无黑色控制台窗口），日志显示在窗口里
- 关窗口只隐藏，代理继续运行；点“退出程序”才停止全部代理并退出
- 深色主题：黑底 + 浅蓝 + 白字 + 圆角

用法：pythonw launcher_gui.py [--autostart]
"""
import hashlib
import json
import os
import queue
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import uuid
from collections import deque

import tkinter as tk
from tkinter import filedialog, messagebox

import customtkinter as ctk

try:
    from commands_guide import (COMMANDS as GUIDE_COMMANDS, GUIDE_INTRO, GUIDE_VERSION,
                                CATEGORY_ORDER as GUIDE_CATEGORY_ORDER,
                                CATEGORY_TITLES as GUIDE_CATEGORY_TITLES)
except Exception:
    GUIDE_COMMANDS = []
    GUIDE_INTRO = "命令指南数据未加载。"
    GUIDE_VERSION = ""
    GUIDE_CATEGORY_ORDER = []
    GUIDE_CATEGORY_TITLES = {}

def _base_dir():
    """打包成 exe 后以 exe 所在目录为 BASE；直接跑脚本时用脚本目录"""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


BASE = _base_dir()


def find_java():
    """优先用包内自带的 jdk/bin/java.exe，其次 JAVA_HOME / PATH"""
    cands = [
        os.path.join(BASE, "jdk", "bin", "java.exe"),
        os.path.join(BASE, "jdk-25", "bin", "java.exe"),
    ]
    jh = os.environ.get("JAVA_HOME")
    if jh:
        cands.append(os.path.join(jh, "bin", "java.exe"))
    try:
        w = shutil.which("java")
        if w:
            cands.append(w)
    except Exception:
        pass
    for c in cands:
        try:
            if c and os.path.isfile(c):
                return c
        except Exception:
            pass
    return cands[0]


JAVA = find_java()
INSTANCES_DIR = os.path.join(BASE, "instances")
REGISTRY = os.path.join(BASE, "instances.json")
ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")

# 日志缓冲保护：一个实例刷错误日志时，不能把界面拖死。
LOG_BACKLOG_LIMIT = 2000
PUMP_MAX_EVENTS = 120
PUMP_TIME_BUDGET = 0.012
FLOOD_WARNING = ("[启动器] 日志输出过快，已省略刷屏内容（完整日志仍写在实例的 log 文件夹里）。"
                 "如果实例反复刷屏，请停止该代理并检查账号/登录指令。")


def status_from_log(line):
    """从一行 ZenithProxy 输出推断实例状态。"""
    s = line.strip()
    if "Starting ZenithProxy" in s:
        return "启动中…"
    if "Connecting to" in s:
        return "连接中…"
    if s == "Online":
        return "在线"
    if s == "Disconnected" or "AutoReconnecting" in s or \
            ("Disconnected" in s and ("[Client]" in s or "[Auth]" in s)):
        return "已断开（重连中）"
    if "Reconnect" in s or "Reconnecting" in s:
        return "重连中…"
    return None


def _find_stale_proxy_pids(instances):
    """通过 WMI 找本启动器各实例目录下残留的 ZenithProxy java 进程（上次异常退出的）。"""
    jars = []
    for inst in instances:
        try:
            jars.append(os.path.abspath(inst.jar()).lower())
        except Exception:
            pass
    if not jars:
        return []
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    literals = ",".join("'" + p.replace("'", "''") + "'" for p in jars)
    script = (
        "$paths = @(" + literals + "); "
        "Get-CimInstance Win32_Process -Filter \"Name='java.exe'\" | ForEach-Object { "
        "$c = $_.CommandLine; if ($c) { $lc = $c.ToLower(); "
        "foreach ($p in $paths) { if ($lc.Contains($p)) { $_.ProcessId; break } } } }"
    )
    for exe in ("powershell.exe", "pwsh.exe"):
        try:
            r = subprocess.run(
                [exe, "-NoProfile", "-NonInteractive", "-Command", script],
                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                text=True, encoding="utf-8", errors="replace", timeout=10, creationflags=flags)
        except FileNotFoundError:
            continue
        except Exception:
            return []
        pids = []
        for tok in (r.stdout or "").split():
            if tok.isdigit():
                pids.append(int(tok))
        return sorted(set(pids))
    return []


def _kill_proxy_pids(pids):
    killed, failed = [], []
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    for pid in pids:
        try:
            r = subprocess.run(["taskkill.exe", "/F", "/PID", str(pid)],
                               stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL, timeout=10, creationflags=flags)
            (killed if r.returncode == 0 else failed).append(pid)
        except Exception:
            failed.append(pid)
    return killed, failed

JVM_ARGS = [
    "-XX:+IgnoreUnrecognizedVMOptions",
    "-XX:+UnlockExperimentalVMOptions",
    "-XX:+UseG1GC",
    "-Xms32m",
    "-XX:MinHeapFreeRatio=10",
    "-XX:MaxHeapFreeRatio=20",
    "-XX:G1PeriodicGCInterval=30000",
    "-XX:TrimNativeHeapInterval=30000",
    "-XX:+PerfDisableSharedMem",
    "-XX:-UseBASE64Intrinsics",
    "-XX:+UseCompactObjectHeaders",
    "--sun-misc-unsafe-memory-access=allow",
    "--enable-native-access=ALL-UNNAMED",
    "-Dfile.encoding=UTF-8",
    "-Xmx300M",
]

AUTH_OFFLINE = "离线账号"
AUTH_PREMIUM = "正版账号（微软设备码）"

# ZenithProxy 官方 java 发布通道（预发布 .pre 渠道没有列出）
MC_VERSIONS = ["1.21.11", "1.21.10", "1.21.8", "1.21.7", "1.21.5", "1.21.4", "1.21.3", "1.21.0",
               "1.20.6", "1.20.4", "1.20.1", "26.3.0", "26.2.0", "26.1.2", "26.1.1"]
GH_RELEASES = "https://github.2b2t.vc/repos/rfresh2/ZenithProxy/releases"
GH_UA = "ZenithProxy/3.4.7"

# ---------------- 颜色（黑底 + 浅蓝 + 白字）
BG = "#0e1116"
CARD = "#1a1f29"
CARD2 = "#252b37"
CARD2_HOVER = "#33415a"
FIELD = "#0f131b"
TEXT = "#e9eef8"
MUTED = "#93a1b8"
ACCENT = "#8fb8ff"
ACCENT_HOVER = "#b0ceff"
ACCENT_TEXT = "#0b1220"
SELECT = "#2d4b7e"
SELECT_HOVER = "#3b5f9c"
DANGER_BG = "#3a2831"
DANGER_HOVER = "#4f333f"
DANGER_TEXT = "#ffb4be"


def _font(size=12, bold=False):
    return ctk.CTkFont(family="Microsoft YaHei UI", size=size, weight="bold" if bold else "normal")


FONT = FONT_SMALL = FONT_BOLD = FONT_TITLE = FONT_MONO = None


def init_fonts():
    global FONT, FONT_SMALL, FONT_BOLD, FONT_TITLE, FONT_MONO
    FONT = _font(12)
    FONT_SMALL = _font(11)
    FONT_BOLD = _font(12, True)
    FONT_TITLE = _font(15, True)
    FONT_MONO = ctk.CTkFont(family="Consolas", size=11)


# ------------------------------------------------------------ config helpers

def offline_uuid(name):
    h = bytearray(hashlib.md5(("OfflinePlayer:" + name).encode("utf-8")).digest())
    h[6] = (h[6] & 0x0F) | 0x30
    h[8] = (h[8] & 0x3F) | 0x80
    return str(uuid.UUID(bytes=bytes(h)))


def resolve_player(name):
    """按正版名查 UUID（Mojang API）；查不到就按离线账号算。返回 (uuid, 类型)"""
    name = name.strip()
    try:
        import urllib.parse
        import urllib.request
        url = "https://api.mojang.com/users/profiles/minecraft/" + urllib.parse.quote(name)
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=3) as r:
            data = json.loads(r.read().decode("utf-8"))
        pid = data.get("id") or ""
        if len(pid) == 32:
            return str(uuid.UUID(pid)), "正版"
    except Exception:
        pass
    return offline_uuid(name), "离线"


def load_cfg(path):
    with open(os.path.join(path, "config.json"), encoding="utf-8") as f:
        return json.load(f)


def save_cfg(path, cfg):
    p = os.path.join(path, "config.json")
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)
    os.replace(tmp, p)


def simplify_login_command(cmd):
    """自动登录任务里存的命令（如 "say /login xxx"）→ 显示给用户的登录指令（如 "/login xxx"）"""
    cmd = (cmd or "").strip()
    m = re.match(r"(?:say|sendmessage)\s+(.*)", cmd, re.I)
    if m:
        return m.group(1).strip()
    return cmd


def build_login_command(text):
    """用户填的登录指令 → 任务里实际执行的命令（前面加 say）；留空返回 None（不自动登录）"""
    text = (text or "").strip()
    if not text:
        return None
    if re.match(r"^(say|sendmessage)\s+", text, re.I):
        return text
    return "say " + text


def extract_account(cfg):
    user = (cfg.get("authentication") or {}).get("username") or ""
    login = ""
    tasks = ((((cfg.get("client") or {}).get("extra") or {}).get("tasks") or {}).get("tasks") or {})
    t = tasks.get("autoLogin")
    if isinstance(t, dict):
        cmd = (((t.get("action") or {}).get("data") or {}).get("command") or "")
        login = simplify_login_command(cmd)
    return user, login


def extract_port(cfg):
    try:
        return int((((cfg.get("server") or {}).get("bind") or {}).get("port")))
    except Exception:
        return 25565


def extract_target(cfg):
    c = ((cfg.get("client") or {}).get("server") or {})
    addr = c.get("address") or ""
    try:
        port = int(c.get("port") or 25565)
    except Exception:
        port = 25565
    return addr, port


def save_instance_config(path, user, login_cmd, port, account_type="offline", target_addr=None, target_port=None):
    cfg = load_cfg(path)
    auth = cfg.setdefault("authentication", {})
    if account_type == "offline":
        auth["accountType"] = "offline"
        auth["username"] = user
    else:
        auth["accountType"] = "device_code"

    srv = cfg.setdefault("server", {})
    bind = srv.setdefault("bind", {})
    bind["port"] = int(port)
    if not bind.get("address"):
        bind["address"] = "127.0.0.1"
    pi = srv.get("proxyIP") or ""
    host = pi.rsplit(":", 1)[0] if ":" in pi else (pi or "localhost")
    srv["proxyIP"] = "%s:%d" % (host, int(port))

    if target_addr is not None:
        cs = cfg.setdefault("client", {}).setdefault("server", {})
        cs["address"] = (target_addr or "").strip()
        if target_port is not None:
            cs["port"] = int(target_port)

    tasks = cfg.setdefault("client", {}).setdefault("extra", {}).setdefault("tasks", {}).setdefault("tasks", {})
    cmd = build_login_command(login_cmd)
    if cmd:
        tasks["autoLogin"] = {
            "id": "autoLogin",
            "action": {"type": "CommandAction", "data": {"command": cmd}},
            "condition": {"type": "EventCondition",
                          "data": {"eventName": "com.zenith.event.client.ClientOnlineEvent"}},
            "continuation": {"type": "ForeverContinuation", "data": {}},
        }
    else:
        tasks.pop("autoLogin", None)

    wl = cfg.setdefault("server", {}).setdefault("extra", {}).setdefault("whitelist", {})
    wl["enable"] = True
    entries = [e for e in (wl.get("whitelist") or []) if isinstance(e, dict)]
    if account_type == "offline" and user:
        uid = offline_uuid(user)
        entries = [e for e in entries if e.get("uuid") != uid]
        entries.insert(0, {"username": user, "uuid": uid, "lastRefreshed": 0})
    wl["whitelist"] = entries

    save_cfg(path, cfg)


def port_in_use(port=25565):
    s = socket.socket()
    s.settimeout(0.3)
    try:
        s.connect(("127.0.0.1", port))
        return True
    except OSError:
        return False
    finally:
        s.close()


# ------------------------------------------------------------ ZenithProxy 版本 / 下载

def _get_json(url, timeout=20):
    import urllib.request
    req = urllib.request.Request(url, headers={"User-Agent": GH_UA, "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def latest_release_info(channel):
    """返回 (tag, asset_id, size, browser_download_url)：某个 java 通道的最新 ZenithProxy 发布"""
    releases = _get_json(GH_RELEASES + "?per_page=100")
    cands = [r for r in releases if not r.get("draft") and str(r.get("tag_name", "")).endswith("+" + channel)]
    if not cands:
        raise RuntimeError("找不到渠道 %s 的 ZenithProxy 发布" % channel)
    rel = max(cands, key=lambda r: r.get("published_at") or "")
    for a in (rel.get("assets") or []):
        if a.get("name") == "ZenithProxy.jar":
            return rel["tag_name"], int(a["id"]), int(a.get("size") or 0), a.get("browser_download_url") or ""
    raise RuntimeError("渠道 %s 的版本没有 ZenithProxy.jar 资源" % channel)


def _download_ranged(url, start, end, timeout=60):
    import urllib.request
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0",
                                               "Range": "bytes=%d-%d" % (start, end)})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        if r.status != 206:
            raise RuntimeError("不支持分段下载（HTTP %s）" % r.status)
        data = r.read()
    want = end - start + 1
    if len(data) != want:
        raise RuntimeError("分段长度不对：%d != %d" % (len(data), want))
    return data


def download_zenith_jar(asset_id, dl_url, dest, size, progress=None):
    """下载 ZenithProxy.jar；优先走 gh-proxy 并行分段，失败再走官方镜像单线程"""
    import urllib.request
    if not size and dl_url:
        try:
            req = urllib.request.Request("https://gh-proxy.com/" + dl_url, method="HEAD",
                                         headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=30) as r:
                size = int(r.headers.get("Content-Length") or 0)
        except Exception:
            size = 0
    if size <= 0:
        raise RuntimeError("无法获取 ZenithProxy.jar 的大小")
    asset_url = "https://github.2b2t.vc/repos/rfresh2/ZenithProxy/releases/assets/%d" % int(asset_id)
    bases = []
    if dl_url:
        bases.append("https://gh-proxy.com/" + dl_url)
    bases.append(asset_url)
    last_err = None
    for base in bases:
        try:
            import concurrent.futures as cf
            chunk = 2 * 1024 * 1024
            ranges = [(s, min(size - 1, s + chunk - 1)) for s in range(0, size, chunk)]
            parts = [None] * len(ranges)
            done = [0]

            def task(i):
                s, e = ranges[i]
                data = None
                for attempt in range(3):
                    try:
                        data = _download_ranged(base, s, e)
                        break
                    except Exception:
                        time.sleep(0.8 + attempt)
                if data is None:
                    raise RuntimeError("分段 %d 下载失败" % i)
                parts[i] = data
                done[0] += len(data)
                if progress:
                    try:
                        progress(done[0], size)
                    except Exception:
                        pass

            with cf.ThreadPoolExecutor(max_workers=8) as ex:
                list(ex.map(task, range(len(ranges))))
            tmp = dest + ".download"
            with open(tmp, "wb") as f:
                for p in parts:
                    f.write(p)
            if os.path.getsize(tmp) != size:
                raise RuntimeError("下载大小不符")
            os.replace(tmp, dest)
            return size
        except Exception as e:
            last_err = e
    # 最后兜底：官方镜像单线程
    try:
        req = urllib.request.Request(asset_url, headers={"User-Agent": GH_UA, "Accept": "application/octet-stream"})
        with urllib.request.urlopen(req, timeout=60) as r:
            total = int(r.headers.get("Content-Length") or size)
            tmp = dest + ".download"
            done = 0
            with open(tmp, "wb") as f:
                while True:
                    b = r.read(1024 * 128)
                    if not b:
                        break
                    f.write(b)
                    done += len(b)
                    if progress:
                        try:
                            progress(done, total)
                        except Exception:
                            pass
        if os.path.getsize(tmp) != size:
            raise RuntimeError("下载大小不符")
        os.replace(tmp, dest)
        return size
    except Exception as e:
        raise RuntimeError("下载失败：%r / %r" % (last_err, e))


# ------------------------------------------------------------ instances

def discover_instances():
    """扫描 instances 文件夹（BASE\\instances）里的实例目录（有 config.json 的）"""
    found = []
    try:
        os.makedirs(INSTANCES_DIR, exist_ok=True)
        for name in sorted(os.listdir(INSTANCES_DIR)):
            p = os.path.join(INSTANCES_DIR, name)
            if os.path.isdir(p) and os.path.isfile(os.path.join(p, "config.json")):
                found.append(os.path.abspath(p))
    except Exception:
        pass
    return found


def load_registry():
    paths = []
    try:
        with open(REGISTRY, encoding="utf-8") as f:
            for p in json.load(f):
                if isinstance(p, str) and os.path.isfile(os.path.join(p, "config.json")):
                    ap = os.path.abspath(p)
                    if ap not in paths:
                        paths.append(ap)
    except Exception:
        pass
    if BASE not in paths:
        paths.insert(0, BASE)
    # 同级 zenithproxy* 实例目录：自动发现并直接加入列表
    for p in discover_instances():
        if p not in paths:
            paths.append(p)
    save_registry(paths)
    return paths


def save_registry(paths):
    try:
        with open(REGISTRY, "w", encoding="utf-8") as f:
            json.dump(paths, f, indent=2, ensure_ascii=False)
    except Exception:
        pass


class Instance:
    def __init__(self, path):
        self.path = path
        self.name = os.path.basename(os.path.normpath(path))
        self.proc = None
        self.logs = deque(maxlen=5000)
        self.status = "未启动"
        self.user = ""
        self.pw = ""
        self.auth_type = "offline"
        self.port = 25565
        self.target = "?:25565"
        self.target_addr = ""
        self.target_port = 25565
        self.release_channel = "java.1.21.11"
        self.mc_version = "1.21.11"
        self.zenith_version = ""
        self.reload()

    def reload(self):
        try:
            cfg = load_cfg(self.path)
            self.user, self.pw = extract_account(cfg)
            self.port = extract_port(cfg)
            at = str((cfg.get("authentication") or {}).get("accountType") or "offline").lower()
            self.auth_type = "offline" if at == "offline" else "premium"
            self.target_addr, self.target_port = extract_target(cfg)
            self.target = "%s:%s" % (self.target_addr or "?", self.target_port)
        except Exception:
            pass
        self._reload_launch()

    def _reload_launch(self):
        self.release_channel = "java.1.21.11"
        self.mc_version = "1.21.11"
        self.zenith_version = ""
        try:
            with open(os.path.join(self.path, "launch_config.json"), encoding="utf-8-sig") as f:
                lc = json.load(f)
            ch = lc.get("release_channel") or "java.1.21.11"
            self.release_channel = ch
            self.mc_version = ch.split(".", 1)[1] if "." in ch else ch
            self.zenith_version = lc.get("version") or lc.get("local_version") or ""
        except Exception:
            pass

    def is_running(self):
        return self.proc is not None and self.proc.poll() is None

    def jar(self):
        return os.path.join(self.path, "launcher", "ZenithProxy.jar")

    def display_who(self):
        if self.auth_type == "premium":
            return "正版账号"
        return self.user or "未设置"

    def label(self):
        return "%s   %s:%s" % (self.name, self.display_who(), self.port)
# ------------------------------------------------------------ GUI

class App:
    def __init__(self, root, autostart=False):
        self.root = root
        self.instances = []
        self.current = None
        self.q = queue.Queue()
        self._closing = False
        self._hidden_notice = False
        self._busy = False
        self.inst_buttons = []
        self._guide_win = None
        self._guide_text = None
        self._guide_search_var = None
        self._guide_cat_var = None
        self._guide_count_var = None
        self._guide_icon_img = None

        root.title("ZenithProxy 启动器")
        root.configure(fg_color=BG)
        try:
            ico = os.path.join(BASE, "icon.ico")
            if os.path.isfile(ico):
                root.iconbitmap(default=ico)
            png = os.path.join(BASE, "icon.png")
            if os.path.isfile(png):
                self._icon_img = tk.PhotoImage(file=png)
                root.iconphoto(True, self._icon_img)
        except Exception:
            pass

        # ---------- 顶栏
        top = ctk.CTkFrame(root, fg_color="transparent", corner_radius=0)
        top.pack(fill="x", padx=18, pady=(12, 6))
        self.status_var = tk.StringVar(value="● 未启动")
        self.status_label = ctk.CTkLabel(top, textvariable=self.status_var, font=FONT_TITLE, text_color=MUTED)
        self.status_label.pack(side="left")
        self.pid_var = tk.StringVar(value="")
        ctk.CTkLabel(top, textvariable=self.pid_var, font=FONT_SMALL, text_color=MUTED).pack(side="right")
        self.target_var = tk.StringVar(value="")
        ctk.CTkLabel(top, textvariable=self.target_var, font=FONT_SMALL, text_color=MUTED).pack(side="right", padx=16)

        body = ctk.CTkFrame(root, fg_color="transparent", corner_radius=0)
        body.pack(fill="both", expand=True, padx=16, pady=(2, 14))

        # ---------- 左：实例列表
        left = ctk.CTkFrame(body, width=300, fg_color=CARD, corner_radius=18)
        left.pack(side="left", fill="y")
        left.pack_propagate(False)
        ctk.CTkLabel(left, text="实例", font=FONT_BOLD, text_color=TEXT, anchor="w").pack(
            fill="x", padx=18, pady=(14, 4))
        ctk.CTkLabel(left, text="存放：" + INSTANCES_DIR, font=FONT_SMALL, text_color=MUTED,
                     anchor="w", justify="left", wraplength=250).pack(fill="x", padx=18, pady=(0, 2))

        self.inst_list_frame = ctk.CTkScrollableFrame(
            left, fg_color="transparent", corner_radius=0,
            scrollbar_button_color=CARD2, scrollbar_button_hover_color=CARD2_HOVER)
        self.inst_list_frame.pack(fill="both", expand=True, padx=8)

        # ---------- 左：命令卡片
        cmd_card = ctk.CTkFrame(left, fg_color=CARD2, corner_radius=14)
        cmd_card.pack(fill="x", padx=12, pady=(0, 8))
        ctk.CTkLabel(cmd_card, text="命令", font=FONT_BOLD, text_color=TEXT, anchor="w").pack(
            fill="x", padx=14, pady=(10, 0))
        ctk.CTkLabel(cmd_card, text="全部指令与使用指南 · %d 个内置命令" % len(GUIDE_COMMANDS),
                     font=FONT_SMALL, text_color=MUTED, anchor="w", justify="left",
                     wraplength=250).pack(fill="x", padx=14, pady=(0, 4))
        self.cmd_guide_btn = ctk.CTkButton(
            cmd_card, text="打开命令指南  →", font=FONT_SMALL, height=30, corner_radius=9,
            fg_color=ACCENT, hover_color=ACCENT_HOVER, text_color=ACCENT_TEXT,
            command=self.open_command_guide)
        self.cmd_guide_btn.pack(fill="x", padx=12, pady=(2, 10))

        row1 = ctk.CTkFrame(left, fg_color="transparent", corner_radius=0)
        row1.pack(fill="x", padx=12, pady=(8, 12))
        self.add_btn = ctk.CTkButton(row1, text="添加实例…", font=FONT_SMALL, height=32, corner_radius=9,
                                     fg_color=CARD2, hover_color=CARD2_HOVER, text_color=TEXT,
                                     command=self.add_instance)
        self.add_btn.pack(side="left", expand=True, fill="x", padx=(0, 4))
        self.del_btn = ctk.CTkButton(row1, text="删除（含目录）", font=FONT_SMALL, height=32, corner_radius=9,
                                     fg_color=DANGER_BG, hover_color=DANGER_HOVER, text_color=DANGER_TEXT,
                                     command=self.delete_instance)
        self.del_btn.pack(side="left", expand=True, fill="x", padx=(4, 0))

        # ---------- 右：当前实例
        right = ctk.CTkFrame(body, fg_color="transparent", corner_radius=0)
        right.pack(side="left", fill="both", expand=True, padx=(12, 0))

        card = ctk.CTkFrame(right, fg_color=CARD, corner_radius=18)
        card.pack(fill="x")
        card.grid_columnconfigure(4, weight=1)

        ctk.CTkLabel(card, text="账号类型", font=FONT_SMALL, text_color=MUTED, anchor="w").grid(
            row=0, column=0, sticky="w", padx=(18, 4), pady=(14, 6))
        self.auth_var = tk.StringVar(value=AUTH_OFFLINE)
        self.auth_combo = ctk.CTkComboBox(
            card, variable=self.auth_var, values=[AUTH_OFFLINE, AUTH_PREMIUM], state="readonly",
            width=210, height=34, corner_radius=9, fg_color=FIELD, border_width=0,
            button_color=CARD2, button_hover_color=CARD2_HOVER,
            dropdown_fg_color=CARD, dropdown_text_color=TEXT, dropdown_hover_color=CARD2,
            text_color=TEXT, font=FONT_SMALL, command=self.on_auth_change)
        self.auth_combo.grid(row=0, column=1, sticky="w", padx=4, pady=(14, 6))

        ctk.CTkLabel(card, text="登录指令", font=FONT_SMALL, text_color=MUTED).grid(
            row=0, column=2, sticky="w", padx=(14, 4), pady=(14, 6))
        self.pw_var = tk.StringVar()
        self.pw_entry = ctk.CTkEntry(card, textvariable=self.pw_var, show="*", width=190, height=34,
                                     corner_radius=9, fg_color=FIELD, border_width=0, text_color=TEXT,
                                     font=FONT_SMALL, placeholder_text="可选：/login 密码（留空=不自动发送）")
        self.pw_entry.grid(row=0, column=3, sticky="w", padx=4, pady=(14, 6))

        self.show_pw = tk.BooleanVar(value=False)
        self.show_chk = ctk.CTkCheckBox(card, text="显示", variable=self.show_pw, command=self.toggle_pw,
                                        font=FONT_SMALL, text_color=MUTED, fg_color=ACCENT,
                                        hover_color=ACCENT_HOVER, border_color="#4c5a72",
                                        checkmark_color=ACCENT_TEXT, checkbox_width=18, checkbox_height=18,
                                        corner_radius=6)
        self.show_chk.grid(row=0, column=4, sticky="w", padx=6, pady=(14, 6))

        ctk.CTkLabel(card, text="离线账号", font=FONT_SMALL, text_color=MUTED, anchor="w").grid(
            row=1, column=0, sticky="w", padx=(18, 4), pady=6)
        self.user_var = tk.StringVar()
        self.user_entry = ctk.CTkEntry(card, textvariable=self.user_var, width=210, height=34,
                                       corner_radius=9, fg_color=FIELD, border_width=0, text_color=TEXT,
                                       font=FONT_SMALL)
        self.user_entry.grid(row=1, column=1, sticky="w", padx=4, pady=6)

        ctk.CTkLabel(card, text="监听端口", font=FONT_SMALL, text_color=MUTED).grid(
            row=1, column=2, sticky="w", padx=(14, 4), pady=6)
        self.port_var = tk.StringVar(value="25565")
        self.port_entry = ctk.CTkEntry(card, textvariable=self.port_var, width=90, height=34,
                                       corner_radius=9, fg_color=FIELD, border_width=0, text_color=TEXT,
                                       font=FONT_SMALL)
        self.port_entry.grid(row=1, column=3, sticky="w", padx=4, pady=6)

        self.copy_btn = ctk.CTkButton(card, text="复制地址", font=FONT_SMALL, width=90, height=32,
                                      corner_radius=9, fg_color=CARD2, hover_color=CARD2_HOVER,
                                      text_color=TEXT, command=self.copy_addr)
        self.copy_btn.grid(row=1, column=4, sticky="w", padx=6, pady=6)

        ctk.CTkLabel(card, text="目标服务器", font=FONT_SMALL, text_color=MUTED, anchor="w").grid(
            row=2, column=0, sticky="w", padx=(18, 4), pady=6)
        self.target_addr_var = tk.StringVar()
        self.target_addr_entry = ctk.CTkEntry(card, textvariable=self.target_addr_var, width=210, height=34,
                                              corner_radius=9, fg_color=FIELD, border_width=0, text_color=TEXT,
                                              font=FONT_SMALL, placeholder_text="服务器地址，如 example.org")
        self.target_addr_entry.grid(row=2, column=1, sticky="w", padx=4, pady=6)
        ctk.CTkLabel(card, text="端口", font=FONT_SMALL, text_color=MUTED).grid(
            row=2, column=2, sticky="w", padx=(14, 4), pady=6)
        self.target_port_var = tk.StringVar()
        self.target_port_entry = ctk.CTkEntry(card, textvariable=self.target_port_var, width=90, height=34,
                                              corner_radius=9, fg_color=FIELD, border_width=0, text_color=TEXT,
                                              font=FONT_SMALL)
        self.target_port_entry.grid(row=2, column=3, sticky="w", padx=4, pady=6)

        ctk.CTkLabel(card, text="MC 版本", font=FONT_SMALL, text_color=MUTED, anchor="w").grid(
            row=3, column=0, sticky="w", padx=(18, 4), pady=6)
        self.mc_var = tk.StringVar(value="1.21.11")
        self.mc_combo = ctk.CTkComboBox(card, variable=self.mc_var, values=MC_VERSIONS, state="readonly",
                                        width=120, height=34, corner_radius=9, fg_color=FIELD, border_width=0,
                                        button_color=CARD2, button_hover_color=CARD2_HOVER,
                                        dropdown_fg_color=CARD, dropdown_text_color=TEXT,
                                        dropdown_hover_color=CARD2, text_color=TEXT, font=FONT_SMALL,
                                        command=self.on_version_change)
        self.mc_combo.grid(row=3, column=1, sticky="w", padx=4, pady=6)
        self.zenith_var = tk.StringVar(value="")
        ctk.CTkLabel(card, textvariable=self.zenith_var, font=FONT_SMALL, text_color=MUTED,
                     anchor="w").grid(row=3, column=2, columnspan=3, sticky="w", padx=8, pady=6)

        self.connect_var = tk.StringVar(value="")
        ctk.CTkLabel(card, textvariable=self.connect_var, font=FONT_BOLD, text_color=ACCENT,
                     anchor="w").grid(row=4, column=0, columnspan=5, sticky="w", padx=18, pady=(6, 2))

        self.save_btn = ctk.CTkButton(card, text="保存设置", font=FONT_BOLD, width=110, height=36,
                                      corner_radius=10, fg_color=ACCENT, hover_color=ACCENT_HOVER,
                                      text_color=ACCENT_TEXT, text_color_disabled=ACCENT_TEXT,
                                      command=self.on_save)
        self.save_btn.grid(row=5, column=0, sticky="w", padx=(18, 8), pady=(6, 14))
        ctk.CTkLabel(card, wraplength=430, justify="left", anchor="w",
                     text="离线账号改动会更新白名单；登录指令留空则不自动发送；正版账号用微软设备码登录，启动后按日志里的链接和代码完成验证",
                     font=FONT_SMALL, text_color=MUTED).grid(
            row=5, column=1, columnspan=4, sticky="w", padx=4, pady=(6, 14))

        self.wl_btn = ctk.CTkButton(card, text="白名单管理…", font=FONT_SMALL, width=120, height=32,
                                    corner_radius=9, fg_color=CARD2, hover_color=CARD2_HOVER,
                                    text_color=TEXT, command=self.open_whitelist)
        self.wl_btn.grid(row=6, column=0, sticky="w", padx=(18, 8), pady=(0, 14))
        self.wl_summary = tk.StringVar(value="")
        ctk.CTkLabel(card, textvariable=self.wl_summary, font=FONT_SMALL, text_color=MUTED,
                     anchor="w").grid(row=6, column=1, columnspan=4, sticky="w", padx=4, pady=(0, 14))

        # 代理开关
        ctl = ctk.CTkFrame(right, fg_color=CARD, corner_radius=18)
        ctl.pack(fill="x", pady=(10, 0))
        self.start_btn = ctk.CTkButton(ctl, text="启动代理", font=FONT_BOLD, width=120, height=38,
                                       corner_radius=10, fg_color=ACCENT, hover_color=ACCENT_HOVER,
                                       text_color=ACCENT_TEXT, text_color_disabled=ACCENT_TEXT,
                                       command=self.start_proxy)
        self.start_btn.pack(side="left", padx=(18, 0), pady=12)
        self.stop_btn = ctk.CTkButton(ctl, text="停止代理", font=FONT_BOLD, width=120, height=38,
                                      corner_radius=10, fg_color=CARD2, hover_color=CARD2_HOVER,
                                      text_color=TEXT, command=self.stop_proxy, state="disabled")
        self.stop_btn.pack(side="left", padx=10, pady=12)
        self.exit_btn = ctk.CTkButton(ctl, text="退出程序", font=FONT_SMALL, width=100, height=36,
                                      corner_radius=10, fg_color=CARD2, hover_color=CARD2_HOVER,
                                      text_color=TEXT, command=self.quit_app)
        self.exit_btn.pack(side="right", padx=18, pady=12)

        # 指令
        cmdbar = ctk.CTkFrame(right, fg_color=CARD, corner_radius=18)
        cmdbar.pack(fill="x", pady=(10, 0))
        self.cmd_var = tk.StringVar()
        self.cmd_entry = ctk.CTkEntry(cmdbar, textvariable=self.cmd_var, height=36, corner_radius=9,
                                      fg_color=FIELD, border_width=0, text_color=TEXT, font=FONT_SMALL,
                                      placeholder_text="输入控制台指令，例如 status")
        self.cmd_entry.pack(side="left", fill="x", expand=True, padx=(16, 6), pady=12)
        self.cmd_entry.bind("<Return>", lambda e: self.send())
        ctk.CTkButton(cmdbar, text="发送", font=FONT_BOLD, width=66, height=36, corner_radius=9,
                      fg_color=ACCENT, hover_color=ACCENT_HOVER, text_color=ACCENT_TEXT,
                      command=self.send).pack(side="left", padx=4, pady=12)
        for label, cmd in (("状态", "status"), ("帮助", "help"), ("重连", "reconnect")):
            ctk.CTkButton(cmdbar, text=label, font=FONT_SMALL, width=58, height=36, corner_radius=9,
                          fg_color=CARD2, hover_color=CARD2_HOVER, text_color=TEXT,
                          command=lambda c=cmd: self.quick(c)).pack(side="left", padx=3, pady=12)
        ctk.CTkButton(cmdbar, text="发送登录", font=FONT_SMALL, width=88, height=36, corner_radius=9,
                      fg_color=CARD2, hover_color=CARD2_HOVER, text_color=TEXT,
                      command=self.send_login).pack(side="left", padx=(3, 16), pady=12)

        # 日志
        self.log_text = ctk.CTkTextbox(right, fg_color="#0a0e14", corner_radius=16, border_width=0,
                                       text_color="#c7d2e5", font=FONT_MONO, wrap="word")
        self.log_text.pack(fill="both", expand=True, pady=(10, 0))
        self.log_text.configure(state="disabled")

        self.user_var.trace_add("write", lambda *a: self.update_title())
        self.port_var.trace_add("write", lambda *a: (self.update_connect_label(), self.update_title()))
        self.target_addr_var.trace_add("write", lambda *a: self.update_target_label())
        self.target_port_var.trace_add("write", lambda *a: self.update_target_label())

        # 按当前 DPI 下控件的实际需求自动确定窗口大小（CTk 的 geometry 用逻辑像素，会按缩放再放大）
        try:
            self.root.update_idletasks()
            scale = max(1.0, self.root.winfo_fpixels("1i") / 96.0)
            req_w = self.root.winfo_reqwidth() / scale
            req_h = self.root.winfo_reqheight() / scale
            sw = self.root.winfo_screenwidth() / scale
            sh = self.root.winfo_screenheight() / scale
            w = min(max(req_w + 30, 1000), sw - 40)
            h = min(max(req_h + 20, 600), sh - 60)
            x = max(0, (sw - w) // 2)
            y = max(0, (sh - h) // 3)
            self.root.geometry("%dx%d+%d+%d" % (w, h, x, y))
            self.root.minsize(min(900, w), min(560, h))
        except Exception:
            self.root.geometry("1100x640")

        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.root.after(100, self._pump)

        self._load_instances()
        if autostart and self.current:
            self.root.after(600, self.start_proxy)

    # ------------------------------------------------------------ 实例列表

    def _load_instances(self):
        self.instances = [Instance(p) for p in load_registry()]
        if self.instances:
            self.current = self.instances[0]
        self.refresh_list()
        self.load_current()
        self._cleanup_stale_proxies()

    def _cleanup_stale_proxies(self):
        """启动时清理上次异常退出（如界面卡死被强制结束）留下的代理，避免端口被占用。"""
        try:
            pids = _find_stale_proxy_pids(self.instances)
        except Exception:
            pids = []
        active = {i.proc.pid for i in self.instances if i.is_running()}
        pids = [p for p in pids if p not in active]
        if not pids:
            return
        killed, failed = _kill_proxy_pids(pids)
        if killed:
            self.log("[启动器] 已结束上次异常退出残留的代理进程：PID %s" % ", ".join(map(str, killed)))
        if failed:
            self.log("[启动器] 以下残留代理进程无法结束：PID %s" % ", ".join(map(str, failed)))

    def refresh_list(self):
        for w in self.inst_buttons:
            try:
                w.destroy()
            except Exception:
                pass
        self.inst_buttons = []
        for inst in self.instances:
            running = inst.is_running()
            text = ("●  " if running else "○  ") + inst.label()
            if running:
                text += "   " + inst.status
            selected = inst is self.current
            btn = ctk.CTkButton(self.inst_list_frame, text=text, height=34, corner_radius=10, anchor="w",
                                font=FONT_SMALL, fg_color=(SELECT if selected else CARD2),
                                hover_color=SELECT_HOVER if selected else CARD2_HOVER,
                                text_color=(TEXT if selected else "#c8d3e6"),
                                command=lambda i=inst: self.select_instance(i))
            btn.pack(fill="x", padx=4, pady=3)
            self.inst_buttons.append(btn)

    def select_instance(self, inst):
        if inst is self.current:
            return
        self.current = inst
        self.load_current()

    def load_current(self):
        inst = self.current
        if inst is not None:
            inst.reload()
            self.user_var.set(inst.user)
            self.pw_var.set(inst.pw)
            self.auth_var.set(AUTH_PREMIUM if inst.auth_type == "premium" else AUTH_OFFLINE)
            self.port_var.set(str(inst.port))
            self.target_addr_var.set(inst.target_addr or "")
            self.target_port_var.set(str(inst.target_port))
            self.mc_var.set(inst.mc_version or "")
            self.zenith_var.set("ZenithProxy " + (inst.zenith_version or "?"))
            self.update_target_label()
            self.update_connect_label()
            self.update_title()
            self.set_status(inst.status if inst.is_running() else "未启动")
            self.pid_var.set(("PID %d" % inst.proc.pid) if inst.is_running() else "")
            self.set_controls(inst.is_running(), True)
            self.refresh_wl_summary(inst)
            self.set_log(inst.logs)
        else:
            self.user_var.set("")
            self.pw_var.set("")
            self.auth_var.set(AUTH_OFFLINE)
            self.target_addr_var.set("")
            self.target_port_var.set("")
            self.target_var.set("")
            self.mc_var.set("")
            self.zenith_var.set("")
            self.connect_var.set("没有实例")
            self.wl_summary.set("")
            self.set_status("未启动")
            self.pid_var.set("")
            self.set_controls(False, False)
            self.set_log([])
        self.refresh_list()

    def add_instance(self):
        """直接扫描实例存放文件夹（BASE\\instances）并添加，不再弹文件夹选择框"""
        new = []
        for path in discover_instances():
            ap = os.path.abspath(path)
            if any(os.path.abspath(i.path) == ap for i in self.instances):
                continue
            inst = Instance(ap)
            self.instances.append(inst)
            new.append(inst)
        if new:
            save_registry([i.path for i in self.instances])
            self.current = new[0]
            self.refresh_list()
            self.load_current()
            messagebox.showinfo("已添加", "自动添加了 %d 个实例：\n%s" %
                                (len(new), "\n".join(i.path for i in new)))
            return
        self.new_instance()

    def _add_instance_dialog(self):
        path = filedialog.askdirectory(initialdir=INSTANCES_DIR, title="选择 ZenithProxy 实例目录")
        if not path:
            return
        path = os.path.abspath(path)
        if any(os.path.abspath(i.path) == path for i in self.instances):
            messagebox.showinfo("提示", "该实例已经在列表中")
            return
        if not os.path.isfile(os.path.join(path, "config.json")):
            messagebox.showwarning("提示", "该目录里没有 config.json，不是 ZenithProxy 实例目录")
            return
        if os.path.abspath(path) == os.path.abspath(BASE):
            messagebox.showinfo("提示", "这是启动器自己所在的目录，已经在列表里")
            return
        inside = path.lower().startswith(os.path.abspath(INSTANCES_DIR).lower() + os.sep)
        if not inside:
            if not messagebox.askyesno(
                    "复制到实例文件夹",
                    "实例会统一存放到：\n%s\n\n是否把这个目录复制进去？\n%s" % (INSTANCES_DIR, path)):
                return
            name0 = os.path.basename(os.path.normpath(path))
            dest = os.path.join(INSTANCES_DIR, name0)
            n = 2
            while os.path.exists(dest):
                dest = os.path.join(INSTANCES_DIR, "%s-%d" % (name0, n))
                n += 1
            try:
                os.makedirs(INSTANCES_DIR, exist_ok=True)
                shutil.copytree(path, dest)
            except Exception as e:
                messagebox.showerror("复制失败", repr(e))
                return
            messagebox.showinfo("已复制", "已复制到：\n%s\n（原目录未改动）" % dest)
            path = os.path.abspath(dest)
        self._add_instance_path(path)

    def _add_instance_path(self, path):
        inst = Instance(path)
        self.instances.append(inst)
        save_registry([i.path for i in self.instances])
        self.current = inst
        self.refresh_list()
        self.load_current()

    def _suggest_name(self):
        n = 2
        while True:
            cand = "zenithproxy%d" % n
            if not os.path.exists(os.path.join(INSTANCES_DIR, cand)):
                return cand
            n += 1

    def _suggest_port(self):
        used = {i.port for i in self.instances}
        p = 25566
        while p in used or port_in_use(p):
            p += 1
        return p

    def new_instance(self):
        dlg = ctk.CTkToplevel(self.root)
        dlg.title("添加实例")
        dlg.configure(fg_color=BG)
        dlg.geometry("440x260")
        dlg.transient(self.root)
        dlg.grab_set()
        dlg.resizable(False, False)

        name_var = tk.StringVar(value=self._suggest_name())
        port_var = tk.StringVar(value=str(self._suggest_port()))
        frm = ctk.CTkFrame(dlg, fg_color=CARD, corner_radius=16)
        frm.pack(fill="both", expand=True, padx=14, pady=14)

        ctk.CTkLabel(frm, text="实例名（存放在 %s 下）" % INSTANCES_DIR,
                     font=FONT_SMALL, text_color=MUTED).pack(anchor="w", padx=16, pady=(14, 2))
        ctk.CTkEntry(frm, textvariable=name_var, height=34, corner_radius=9, fg_color=FIELD,
                     border_width=0, text_color=TEXT, font=FONT_SMALL).pack(fill="x", padx=16, pady=4)
        ctk.CTkLabel(frm, text="监听端口", font=FONT_SMALL, text_color=MUTED).pack(anchor="w", padx=16, pady=(8, 2))
        ctk.CTkEntry(frm, textvariable=port_var, width=120, height=34, corner_radius=9, fg_color=FIELD,
                     border_width=0, text_color=TEXT, font=FONT_SMALL).pack(anchor="w", padx=16, pady=4)
        res = {}

        def ok():
            name = name_var.get().strip()
            try:
                port = int(port_var.get().strip())
                if not (1 <= port <= 65535):
                    raise ValueError
            except Exception:
                messagebox.showwarning("提示", "端口必须是 1-65535 的数字", parent=dlg)
                return
            if not name or any(c in name for c in '\\/:*?"<>|'):
                messagebox.showwarning("提示", "目录名无效", parent=dlg)
                return
            res["name"] = name
            res["port"] = port
            dlg.destroy()

        bf = ctk.CTkFrame(frm, fg_color="transparent")
        bf.pack(pady=12)
        ctk.CTkButton(bf, text="确定", font=FONT_BOLD, width=90, height=36, corner_radius=9,
                      fg_color=ACCENT, hover_color=ACCENT_HOVER, text_color=ACCENT_TEXT,
                      command=ok).pack(side="left", padx=6)
        ctk.CTkButton(bf, text="取消", font=FONT_SMALL, width=90, height=36, corner_radius=9,
                      fg_color=CARD2, hover_color=CARD2_HOVER, text_color=TEXT,
                      command=dlg.destroy).pack(side="left", padx=6)
        dlg.bind("<Return>", lambda e: ok())
        self.root.wait_window(dlg)
        if not res:
            return

        name, port = res["name"], res["port"]
        path = os.path.join(INSTANCES_DIR, name)
        if os.path.exists(path):
            if os.path.isfile(os.path.join(path, "config.json")):
                if messagebox.askyesno("目录已存在", "目录已存在：\n%s\n\n要直接把它作为实例添加吗？" % path):
                    if any(os.path.abspath(i.path) == os.path.abspath(path) for i in self.instances):
                        messagebox.showinfo("提示", "该目录已经在列表里")
                    else:
                        self._add_instance_path(path)
            else:
                messagebox.showerror("错误", "目录已存在（里面没有 config.json）：\n%s" % path)
            return
        if any(i.port == port for i in self.instances):
            messagebox.showwarning("提示", "端口 %d 已被其他实例使用" % port)
            return
        try:
            os.makedirs(path)
            shutil.copytree(os.path.join(BASE, "launcher"), os.path.join(path, "launcher"))
            src_plugins = os.path.join(BASE, "plugins")
            if os.path.isdir(src_plugins):
                shutil.copytree(src_plugins, os.path.join(path, "plugins"))
            for fn in ("launch_config.json", "viaversion.yml", "viabackwards.yml",
                       "viarewind.yml", "start.bat", "server-icon.png"):
                src = os.path.join(BASE, fn)
                if os.path.isfile(src):
                    shutil.copy2(src, os.path.join(path, fn))
            cfg = load_cfg(BASE)
            auth_cfg = cfg.setdefault("authentication", {})
            auth_cfg["username"] = ""
            auth_cfg["accountType"] = "offline"
            cfg.setdefault("client", {}).setdefault("extra", {}).setdefault("tasks", {}).setdefault("tasks", {}).pop("autoLogin", None)
            # 新实例的目标服务器留空，由用户自己填
            target_cfg = cfg.setdefault("client", {}).setdefault("server", {})
            target_cfg["address"] = ""
            target_cfg["port"] = 25565
            srv = cfg.setdefault("server", {})
            srv.setdefault("bind", {})["port"] = port
            pi = srv.get("proxyIP") or ("localhost:%d" % port)
            host = pi.rsplit(":", 1)[0] if ":" in pi else pi
            srv["proxyIP"] = "%s:%d" % (host, port)
            save_cfg(path, cfg)
        except Exception as e:
            messagebox.showerror("失败", repr(e))
            return
        messagebox.showinfo("完成", "已创建实例目录：\n%s\n端口 %d\n\n请填写账号和密码后点“保存设置”，再启动代理。" % (path, port))
        self._add_instance_path(path)

    def remove_instance(self):
        """仅从列表移除（保留目录）。否 = 什么都不做。"""
        inst = self.current
        if inst is None:
            return
        if inst.is_running():
            messagebox.showwarning("提示", "请先停止该实例的代理")
            return
        if not messagebox.askyesno(
                "仅移除",
                "从列表移除 %s ？（保留目录）\n\n是 = 从列表移除\n否 = 什么都不做" % inst.name):
            return
        self.instances.remove(inst)
        save_registry([i.path for i in self.instances])
        self.current = self.instances[0] if self.instances else None
        self.refresh_list()
        self.load_current()

    def delete_instance(self):
        """删除目录并从列表移除。否 = 什么都不做。"""
        inst = self.current
        if inst is None:
            return
        if inst.is_running():
            messagebox.showwarning("提示", "请先停止该实例的代理")
            return
        if os.path.abspath(inst.path) == os.path.abspath(BASE):
            messagebox.showwarning("提示", "这是启动器所在目录，不能删除（只能用“仅移除”从列表移除）。")
            return
        if not messagebox.askyesno(
                "删除实例",
                "删除实例 %s 并删除目录？\n\n%s\n\n是 = 移除并删除目录\n否 = 什么都不做" % (inst.name, inst.path)):
            return
        try:
            shutil.rmtree(inst.path)
        except Exception as e:
            messagebox.showerror("删除目录失败", repr(e))
            return
        self.instances.remove(inst)
        save_registry([i.path for i in self.instances])
        self.current = self.instances[0] if self.instances else None
        self.refresh_list()
        self.load_current()

    # ------------------------------------------------------------ 白名单

    def _stop_inst_sync(self, inst, timeout=5.0):
        p = inst.proc
        if p is None or p.poll() is not None:
            inst.proc = None
            return
        try:
            p.stdin.write("shutdown\n")
            p.stdin.flush()
        except Exception:
            pass
        end = time.time() + timeout
        while time.time() < end and p.poll() is None:
            time.sleep(0.1)
        if p.poll() is None:
            try:
                p.kill()
            except Exception:
                pass
        inst.proc = None
        inst.status = "未启动"

    def _load_whitelist(self, inst):
        try:
            cfg = load_cfg(inst.path)
            wl = ((cfg.get("server") or {}).get("extra") or {}).get("whitelist") or {}
            return [e for e in (wl.get("whitelist") or []) if isinstance(e, dict)]
        except Exception:
            return []

    def _save_whitelist(self, inst, entries):
        try:
            cfg = load_cfg(inst.path)
            wl = cfg.setdefault("server", {}).setdefault("extra", {}).setdefault("whitelist", {})
            wl["enable"] = True
            wl["whitelist"] = entries
            save_cfg(inst.path, cfg)
            return True
        except Exception as e:
            messagebox.showerror("保存失败", repr(e))
            return False

    def refresh_wl_summary(self, inst=None):
        inst = inst or self.current
        if inst is None:
            self.wl_summary.set("")
            return
        wl = self._load_whitelist(inst)
        names = "、".join((e.get("username") or "?") for e in wl[:6])
        if len(wl) > 6:
            names += "…"
        self.wl_summary.set("白名单：%d 人 — %s" % (len(wl), names) if wl else "白名单：0 人")

    def open_whitelist(self):
        inst = self.current
        if inst is None:
            return
        was_running = inst.is_running()
        if was_running:
            if not messagebox.askyesno("白名单", "修改白名单需要重启代理（会短暂断开并自动重连）。继续？"):
                return
            self._stop_inst_sync(inst)
            self.set_status("未启动")
            self.pid_var.set("")
            self.set_controls(False)
            self.refresh_list()

        entries = self._load_whitelist(inst)

        dlg = ctk.CTkToplevel(self.root)
        dlg.title("白名单 - %s" % inst.name)
        dlg.configure(fg_color=BG)
        dlg.geometry("640x500")
        dlg.transient(self.root)
        dlg.grab_set()

        ctk.CTkLabel(dlg, text="白名单（%s）" % inst.name, font=FONT_TITLE, text_color=TEXT).pack(anchor="w", padx=18, pady=(14, 2))
        ctk.CTkLabel(dlg, text="能连上这个实例的玩家：游戏账号须在白名单里，否则会被踢（no whitelist?）",
                     font=FONT_SMALL, text_color=MUTED).pack(anchor="w", padx=18, pady=(0, 6))

        list_frame = ctk.CTkScrollableFrame(dlg, fg_color=CARD, corner_radius=14, height=260)
        list_frame.pack(fill="both", expand=True, padx=14, pady=4)

        def refresh():
            for w in list_frame.winfo_children():
                w.destroy()
            if not entries:
                ctk.CTkLabel(list_frame, text="（空）", font=FONT_SMALL, text_color=MUTED).pack(anchor="w", padx=10, pady=8)
            for i, e in enumerate(entries):
                row = ctk.CTkFrame(list_frame, fg_color=CARD2, corner_radius=10)
                row.pack(fill="x", padx=6, pady=3)
                ctk.CTkLabel(row, text="%s    %s" % (e.get("username", "?"), e.get("uuid", "?")),
                             font=FONT_SMALL, text_color=TEXT, anchor="w").pack(side="left", padx=10, pady=6)
                ctk.CTkButton(row, text="删除", width=56, height=28, corner_radius=8, font=FONT_SMALL,
                              fg_color=DANGER_BG, hover_color=DANGER_HOVER, text_color=DANGER_TEXT,
                              command=lambda idx=i: remove(idx)).pack(side="right", padx=8, pady=4)

        def remove(idx):
            if 0 <= idx < len(entries):
                removed = entries.pop(idx)
                if self._save_whitelist(inst, entries):
                    self.log("[启动器] 已从白名单移除 %s" % removed.get("username"))
                    self.refresh_wl_summary(inst)
                refresh()

        name_var = tk.StringVar()
        msg_var = tk.StringVar(value="")

        def add():
            name = name_var.get().strip()
            if not name:
                return
            u, kind = resolve_player(name)
            entries[:] = [e for e in entries if e.get("uuid") != u]
            entries.append({"username": name, "uuid": u, "lastRefreshed": 0})
            if self._save_whitelist(inst, entries):
                self.log("[启动器] 已加入白名单：%s（%s）" % (name, kind))
                msg_var.set("已添加 %s（%s）：%s" % (name, kind, u))
                name_var.set("")
                self.refresh_wl_summary(inst)
            refresh()

        refresh()

        addbar = ctk.CTkFrame(dlg, fg_color=CARD, corner_radius=14)
        addbar.pack(fill="x", padx=14, pady=(6, 4))
        ctk.CTkEntry(addbar, textvariable=name_var, height=34, corner_radius=9, fg_color=FIELD, border_width=0,
                     text_color=TEXT, font=FONT_SMALL,
                     placeholder_text="游戏账号名（正版名会查 UUID，查不到按离线算）").pack(
            side="left", fill="x", expand=True, padx=(10, 6), pady=10)
        ctk.CTkButton(addbar, text="添加", width=70, height=34, corner_radius=9, font=FONT_BOLD,
                      fg_color=ACCENT, hover_color=ACCENT_HOVER, text_color=ACCENT_TEXT,
                      command=add).pack(side="left", padx=(0, 10), pady=10)

        ctk.CTkLabel(dlg, textvariable=msg_var, font=FONT_SMALL, text_color=MUTED).pack(anchor="w", padx=18)

        def close():
            dlg.destroy()
            if was_running:
                self.root.after(200, self.start_proxy)

        ctk.CTkButton(dlg, text="关闭", width=90, height=34, corner_radius=9, font=FONT_SMALL,
                      fg_color=CARD2, hover_color=CARD2_HOVER, text_color=TEXT,
                      command=close).pack(pady=(6, 12))
        dlg.protocol("WM_DELETE_WINDOW", close)

    # ------------------------------------------------------------ UI 辅助

    def log(self, text):
        text = ANSI_RE.sub("", text).rstrip("\r\n")
        if not text.strip():
            return
        self.log_text.configure(state="normal")
        self.log_text.insert("end", text + "\n")
        if int(self.log_text.index("end-1c").split(".")[0]) > 2000:
            self.log_text.delete("1.0", "200.0")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def set_log(self, lines):
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        if lines:
            self.log_text.insert("end", "\n".join(lines) + "\n")
            self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def set_status(self, text):
        self.status_var.set("● " + text)
        try:
            self.status_label.configure(text_color=(MUTED if text == "未启动" else ACCENT))
        except Exception:
            pass

    def toggle_pw(self):
        self.pw_entry.configure(show="" if self.show_pw.get() else "*")

    def on_auth_change(self, *_):
        if self.current is not None:
            self.set_controls(self.current.is_running())
            self.update_title()

    def update_title(self):
        if self.current is None:
            self.root.title("ZenithProxy 启动器 (无实例)")
        else:
            who = "正版" if self.auth_var.get() == AUTH_PREMIUM else (self.user_var.get().strip() or "未设置")
            port = self.port_var.get().strip() or "?"
            self.root.title("ZenithProxy 启动器 - %s  %s:%s" % (self.current.name, who, port))

    def update_target_label(self):
        a = self.target_addr_var.get().strip() or "?"
        p = self.target_port_var.get().strip() or "?"
        self.target_var.set("目标服务器：%s:%s" % (a, p))

    def update_connect_label(self):
        if self.current is None:
            self.connect_var.set("没有实例")
            return
        addr = "127.0.0.1"
        try:
            b = ((load_cfg(self.current.path).get("server") or {}).get("bind") or {})
            a = (b.get("address") or "").strip()
            if a and a not in ("0.0.0.0", "::"):
                addr = a
        except Exception:
            pass
        port = self.port_var.get().strip() or "?"
        self.connect_var.set("连接地址：%s:%s" % (addr, port))

    def copy_addr(self):
        if self.current is None:
            return
        text = self.connect_var.get().replace("连接地址：", "").strip()
        try:
            self.root.clipboard_clear()
            self.root.clipboard_append(text)
            self.log("[启动器] 已复制连接地址：%s" % text)
        except Exception as e:
            self.log("[启动器] 复制失败: %r" % (e,))

    def open_command_guide(self):
        """打开【命令】窗口：全部 ZenithProxy 内置命令 + 中文使用指南。"""
        existing = self._guide_win
        if existing is not None:
            try:
                if existing.winfo_exists():
                    existing.deiconify()
                    existing.lift()
                    existing.focus_force()
                    return
            except Exception:
                pass

        win = ctk.CTkToplevel(self.root)
        self._guide_win = win
        win.title("命令 · ZenithProxy 使用指南")
        win.configure(fg_color=BG)
        try:
            win.update_idletasks()
            scale = max(1.0, win.winfo_fpixels("1i") / 96.0)
            sw = win.winfo_screenwidth() / scale
            sh = win.winfo_screenheight() / scale
            w = min(1080, max(760, sw - 100))
            h = min(820, max(560, sh - 160))
            x = max(0, int((sw - w) // 2))
            y = max(0, int((sh - h) // 3))
        except Exception:
            w, h, x, y = 1000, 700, 50, 50
        win.geometry("%dx%d+%d+%d" % (w, h, x, y))
        win.minsize(720, 480)
        try:
            ico = os.path.join(BASE, "icon.ico")
            if os.path.isfile(ico):
                win.iconbitmap(ico)
            png = os.path.join(BASE, "icon.png")
            if os.path.isfile(png):
                self._guide_icon_img = tk.PhotoImage(file=png)
                win.iconphoto(True, self._guide_icon_img)
        except Exception:
            pass

        header = ctk.CTkFrame(win, fg_color="transparent", corner_radius=0)
        header.pack(fill="x", padx=20, pady=(16, 6))
        ctk.CTkLabel(header, text="命令", font=FONT_TITLE, text_color=TEXT, anchor="w").pack(side="left")
        ctk.CTkLabel(header, text=GUIDE_VERSION, font=FONT_SMALL, text_color=MUTED,
                     anchor="w").pack(side="left", padx=(12, 0), pady=(6, 0))

        controls = ctk.CTkFrame(win, fg_color="transparent", corner_radius=0)
        controls.pack(fill="x", padx=20, pady=(2, 6))
        ctk.CTkLabel(controls, text="搜索：", font=FONT_SMALL, text_color=MUTED).pack(side="left", padx=(0, 6))
        self._guide_search_var = tk.StringVar()
        search = ctk.CTkEntry(controls, textvariable=self._guide_search_var, height=34,
                              corner_radius=10, fg_color=FIELD, border_width=1, border_color="#2d3748",
                              text_color=TEXT, placeholder_text_color=MUTED,
                              font=FONT_SMALL, placeholder_text="搜索命令、别名、中文说明或用法…")
        search.pack(side="left", fill="x", expand=True)
        titles = [GUIDE_CATEGORY_TITLES.get(c, c) for c in GUIDE_CATEGORY_ORDER]
        self._guide_cat_var = tk.StringVar(value="全部")
        seg = ctk.CTkSegmentedButton(controls, values=["全部"] + titles,
                                     variable=self._guide_cat_var,
                                     command=lambda *_: self._render_command_guide(),
                                     height=32, corner_radius=10, font=FONT_SMALL,
                                     fg_color=CARD2, selected_color=ACCENT,
                                     selected_hover_color=ACCENT_HOVER,
                                     unselected_color=CARD2, unselected_hover_color=CARD2_HOVER,
                                     text_color=TEXT)
        seg.pack(side="left", padx=(10, 0))

        status_row = ctk.CTkFrame(win, fg_color="transparent", corner_radius=0)
        status_row.pack(fill="x", padx=20, pady=(0, 4))
        self._guide_count_var = tk.StringVar(value="")
        ctk.CTkLabel(status_row, textvariable=self._guide_count_var, font=FONT_SMALL,
                     text_color=MUTED, anchor="w").pack(side="left")
        ctk.CTkButton(status_row, text="关闭", font=FONT_SMALL, height=28, width=64,
                      corner_radius=9, fg_color=CARD2, hover_color=CARD2_HOVER, text_color=TEXT,
                      command=self._close_command_guide).pack(side="right")

        self._guide_text = ctk.CTkTextbox(win, fg_color="#0a0e14", corner_radius=14,
                                          border_width=0, text_color="#c7d2e5", font=FONT,
                                          wrap="word")
        self._guide_text.pack(fill="both", expand=True, padx=20, pady=(0, 14))
        self._guide_text.configure(state="disabled")
        # 指南窗口不再提供任何复制操作（含 Ctrl+C / Ctrl+Insert）。
        for seq in ("<Control-c>", "<Control-C>", "<Control-Insert>", "<<Copy>>"):
            try:
                self._guide_text.bind(seq, lambda e: "break")
            except Exception:
                pass

        self._guide_search_var.trace_add("write", lambda *a: self._render_command_guide())
        win.bind("<Control-f>", lambda e: (search.focus_set(), "break")[1])
        win.bind("<Escape>", lambda e: self._close_command_guide())
        win.protocol("WM_DELETE_WINDOW", self._close_command_guide)
        self._render_command_guide()

    def _close_command_guide(self):
        win = self._guide_win
        if win is not None:
            try:
                win.destroy()
            except Exception:
                pass
        self._guide_win = None
        self._guide_text = None
        self._guide_search_var = None
        self._guide_cat_var = None
        self._guide_count_var = None

    def _render_command_guide(self):
        tb = self._guide_text
        if tb is None:
            return
        query = self._guide_search_var.get().strip().lower()
        selected = self._guide_cat_var.get()
        title_to_cat = {v: k for k, v in GUIDE_CATEGORY_TITLES.items()}
        cat_filter = title_to_cat.get(selected) if selected != "全部" else None
        tokens = [t for t in query.split() if t]

        def match(c):
            if cat_filter and c.get("category") != cat_filter:
                return False
            if not tokens:
                return True
            hay = (c.get("name", "") + " " + " ".join(c.get("aliases") or []) + " " +
                   c.get("summary", "") + " " + " ".join(c.get("usage") or [])).lower()
            return all(t in hay for t in tokens)

        lines = [GUIDE_INTRO, ""]
        shown = 0
        for cat in GUIDE_CATEGORY_ORDER:
            items = [c for c in GUIDE_COMMANDS if c.get("category") == cat and match(c)]
            if not items:
                continue
            lines.append("◆ %s（%s） · %d 个命令" % (GUIDE_CATEGORY_TITLES.get(cat, cat), cat, len(items)))
            lines.append("")
            for c in items:
                shown += 1
                head = "【%s】" % c.get("name", "")
                if c.get("aliases"):
                    head += "  别名：" + " / ".join(c["aliases"])
                lines.append(head)
                lines.append("  " + c.get("summary", ""))
                lines.append("  用法：")
                for u in (c.get("usage") or []):
                    lines.append("    " + u)
                lines.append("")
        if shown == 0:
            lines.append("没有匹配的命令；换一个搜索词或分类试试。")
        text = "\n".join(lines).rstrip() + "\n"
        try:
            tb.configure(state="normal")
            tb.delete("1.0", "end")
            tb.insert("end", text)
            tb.configure(state="disabled")
            if self._guide_count_var is not None:
                self._guide_count_var.set("显示 %d / %d 个命令" % (shown, len(GUIDE_COMMANDS)))
            tb.see("1.0")
        except Exception:
            pass

    def set_controls(self, running, has_instance=True):
        if not has_instance or self.current is None:
            for w in (self.start_btn, self.stop_btn, self.save_btn,
                      self.user_entry, self.pw_entry, self.port_entry,
                      self.target_addr_entry, self.target_port_entry):
                w.configure(state="disabled")
            self.auth_combo.configure(state="disabled")
            self.mc_combo.configure(state="disabled")
            return
        self.start_btn.configure(state="disabled" if (running or self._busy) else "normal")
        self.stop_btn.configure(state="normal" if running else "disabled")
        state = "disabled" if running else "normal"
        for w in (self.pw_entry, self.port_entry, self.save_btn,
                  self.target_addr_entry, self.target_port_entry):
            w.configure(state=state)
        self.user_entry.configure(
            state="disabled" if (running or self.auth_var.get() == AUTH_PREMIUM) else "normal")
        self.auth_combo.configure(state="disabled" if running else "readonly")
        self.mc_combo.configure(state="disabled" if (running or self._busy) else "readonly")

    def get_port(self):
        try:
            p = int(self.port_var.get().strip())
            if not (1 <= p <= 65535):
                raise ValueError
            return p
        except Exception:
            messagebox.showwarning("提示", "端口必须是 1-65535 的数字")
            return None

    def get_target_port(self):
        try:
            p = int(self.target_port_var.get().strip())
            if not (1 <= p <= 65535):
                raise ValueError
            return p
        except Exception:
            messagebox.showwarning("提示", "目标服务器端口必须是 1-65535 的数字")
            return None

    # ------------------------------------------------------------ 操作

    def on_save(self):
        inst = self.current
        if inst is None:
            return
        user = self.user_var.get().strip()
        pw = self.pw_var.get().strip()
        premium = self.auth_var.get() == AUTH_PREMIUM
        if not premium and not user:
            messagebox.showwarning("提示", "请填写离线账号")
            return
        port = self.get_port()
        if port is None:
            return
        target_addr = self.target_addr_var.get().strip()
        if not target_addr:
            messagebox.showwarning("提示", "请填写目标服务器地址")
            return
        target_port = self.get_target_port()
        if target_port is None:
            return
        try:
            save_instance_config(inst.path, user, pw, port, "premium" if premium else "offline",
                                 target_addr, target_port)
        except Exception as e:
            messagebox.showerror("保存失败", repr(e))
            return
        inst.reload()
        self.refresh_wl_summary(inst)
        self.update_target_label()
        self.update_connect_label()
        self.update_title()
        self.refresh_list()
        self.log("[启动器] 设置已保存：%s 类型 %s 端口 %d 目标 %s:%d 登录指令 %s" %
                 (inst.name, "正版" if premium else ("离线 " + user), port, target_addr, target_port,
                  "已填" if pw else "未填"))

    # ------------------------------------------------------------ MC 版本切换

    def on_version_change(self, *_):
        inst = self.current
        if inst is None or self._busy:
            return
        new_mc = self.mc_var.get().strip()
        if not new_mc:
            return
        target_channel = "java." + new_mc
        if target_channel == inst.release_channel:
            return
        if inst.is_running():
            messagebox.showwarning("提示", "请先停止该实例的代理，再切换 MC 版本")
            self.mc_var.set(inst.mc_version)
            return
        if not messagebox.askyesno(
                "切换 MC 版本",
                "把实例 %s 的代理从 MC %s 切换到 MC %s？\n\n"
                "会从 GitHub 下载该版本对应的 ZenithProxy.jar（约 45-60 MB）并替换这个实例的 jar。\n"
                "当前：%s\n\n是 = 下载并切换   否 = 不更改"
                % (inst.name, inst.mc_version, new_mc, inst.zenith_version or "未知版本")):
            self.mc_var.set(inst.mc_version)
            return
        self._switch_version(inst, target_channel, new_mc)

    def _switch_version(self, inst, channel, new_mc):
        self._busy = True
        self.set_controls(inst.is_running())
        self.set_status("下载版本…")
        self.log("[版本] 正在查询渠道 %s 的最新发布…" % channel)
        inst.logs.append("[版本] 正在查询渠道 %s 的最新发布…" % channel)
        threading.Thread(target=self._version_worker, args=(inst, channel, new_mc), daemon=True).start()

    def _version_worker(self, inst, channel, new_mc):
        try:
            tag, asset_id, size, dl_url = latest_release_info(channel)
            self.q.put(("line", inst, "[版本] 最新版本 %s，开始下载（约 %.1f MB）…" % (tag, size / 1048576.0)))
            last = [0.0]

            def progress(done, total):
                now = time.time()
                if now - last[0] >= 1.5 or done >= total:
                    last[0] = now
                    pct = int(done * 100 / total) if total else 0
                    self.q.put(("line", inst, "[版本] 已下载 %d%%（%.1f / %.1f MB）" %
                                (pct, done / 1048576.0, total / 1048576.0)))

            download_zenith_jar(asset_id, dl_url, inst.jar(), size, progress)
            lc_path = os.path.join(inst.path, "launch_config.json")
            try:
                with open(lc_path, encoding="utf-8-sig") as f:
                    lc = json.load(f)
            except Exception:
                lc = {}
            lc["auto_update"] = lc.get("auto_update", True)
            lc["auto_update_launcher"] = lc.get("auto_update_launcher", True)
            lc["release_channel"] = channel
            lc["version"] = tag
            lc["local_version"] = tag
            lc.setdefault("repo_owner", "rfresh2")
            lc.setdefault("repo_name", "ZenithProxy")
            tmp = lc_path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(lc, f, indent=2)
            os.replace(tmp, lc_path)
            self.q.put(("version_done", inst, (new_mc, tag)))
        except Exception as e:
            self.q.put(("version_fail", inst, repr(e)))

    def _on_version_done(self, inst, payload):
        self._busy = False
        new_mc, tag = payload
        inst.reload()
        self.refresh_list()
        if inst is self.current:
            self.mc_var.set(inst.mc_version)
            self.zenith_var.set("ZenithProxy " + (inst.zenith_version or "?"))
            self.set_status("未启动")
        if self.current is not None:
            self.set_controls(self.current.is_running())
        self.log("[版本] 已切换到 MC %s（%s），下次启动生效" % (inst.mc_version, tag))

    def _on_version_fail(self, inst, msg):
        self._busy = False
        inst.reload()
        self.refresh_list()
        if inst is self.current:
            self.mc_var.set(inst.mc_version)
            self.zenith_var.set("ZenithProxy " + (inst.zenith_version or "?"))
            self.set_status("未启动")
        if self.current is not None:
            self.set_controls(self.current.is_running())
        self.log("[版本] 切换失败：%s" % msg)
        messagebox.showerror("切换版本失败", msg)

    def _find_same_account_peer(self, inst, premium, user, target_addr, target_port):
        """找另一个正在运行、目标相同且账号相同的实例（同时上线会互相踢）。"""
        me = (inst.user if premium else user) or ""
        me = me.strip()
        if not me:
            return None
        for other in self.instances:
            if other is inst or not other.is_running():
                continue
            if (other.target_addr or "").strip().lower() != target_addr.strip().lower():
                continue
            if int(other.target_port or 0) != int(target_port):
                continue
            ou = (other.user or "").strip()
            if ou and ou.lower() == me.lower():
                return other
        return None

    def start_proxy(self):
        inst = self.current
        if inst is None or inst.is_running():
            return
        user = self.user_var.get().strip()
        pw = self.pw_var.get().strip()
        premium = self.auth_var.get() == AUTH_PREMIUM
        if not premium and not user:
            messagebox.showwarning("提示", "请填写离线账号")
            return
        port = self.get_port()
        if port is None:
            return
        target_addr = self.target_addr_var.get().strip()
        if not target_addr:
            messagebox.showwarning("提示", "请填写目标服务器地址")
            return
        target_port = self.get_target_port()
        if target_port is None:
            return
        if not os.path.isfile(JAVA):
            messagebox.showerror(
                "错误",
                "找不到 Java：\n%s\n\n请把 jdk 文件夹放在启动器旁边，或安装 Java 25 后把 java.exe 加入 PATH。" % JAVA)
            return
        if not os.path.isfile(inst.jar()):
            messagebox.showerror("错误", "找不到 %s" % inst.jar())
            return
        peer = self._find_same_account_peer(inst, premium, user, target_addr, target_port)
        if peer is not None:
            if not messagebox.askyesno(
                    "账号冲突警告",
                    "实例 %s 正在用同一个账号 %s 连接 %s:%d。\n\n"
                    "同一个账号同时运行两个代理会被服务器互相踢下线，"
                    "可能让代理不断重连并刷错误日志。\n"
                    "多个实例请给每个实例使用不同的账号。\n\n仍要启动吗？"
                    % (peer.name, (inst.user if premium else user) or user, target_addr, target_port),
                    default=messagebox.NO):
                return
        if port_in_use(port):
            stale = []
            try:
                stale = _find_stale_proxy_pids([inst])
            except Exception:
                pass
            active = {i.proc.pid for i in self.instances if i.is_running()}
            stale = [p for p in stale if p not in active]
            if stale:
                killed, _ = _kill_proxy_pids(stale)
                if killed:
                    self.log("[启动器] 已结束残留代理进程（PID %s），端口已尝试释放"
                             % ", ".join(map(str, killed)))
                    time.sleep(0.4)
            if port_in_use(port):
                messagebox.showwarning("提示", "端口 %d 已被占用（已有代理或其他程序在运行），请先停止它。" % port)
                return
        try:
            save_instance_config(inst.path, user, pw, port, "premium" if premium else "offline",
                                 target_addr, target_port)
        except Exception as e:
            messagebox.showerror("保存失败", repr(e))
            return
        inst.reload()
        self.refresh_wl_summary(inst)
        self.update_target_label()
        self.update_connect_label()
        self.update_title()
        self.refresh_list()
        who = "正版（微软设备码）" if premium else user
        inst.logs.append("[启动器] 启动 ZenithProxy：%s，目标 %s:%d，本机端口 %d" % (who, target_addr, target_port, port))
        self.log("[启动器] 启动 ZenithProxy：%s，目标 %s:%d，本机端口 %d" % (who, target_addr, target_port, port))
        try:
            inst.proc = subprocess.Popen(
                [JAVA] + JVM_ARGS + ["-jar", inst.jar()],
                cwd=inst.path,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except Exception as e:
            inst.logs.append("[启动器] 启动失败: %r" % (e,))
            self.log("[启动器] 启动失败: %r" % (e,))
            inst.proc = None
            self.set_status("启动失败")
            return
        inst.status = "启动中…"
        self.set_controls(True)
        self.set_status("启动中…")
        self.pid_var.set("PID %d" % inst.proc.pid)
        self.refresh_list()
        threading.Thread(target=self._reader, args=(inst, inst.proc), daemon=True).start()

    def _reader(self, inst, proc):
        flooded = False
        known_status = inst.status
        try:
            for raw in proc.stdout:
                new = status_from_log(ANSI_RE.sub("", raw))
                if new and new != known_status:
                    known_status = new
                    self.q.put(("status", inst, new))
                # 刷屏时丢弃显示队列里的旧日志，但状态变化仍然单独排队，不会被洪水淹没。
                if self.q.qsize() >= LOG_BACKLOG_LIMIT:
                    if not flooded:
                        flooded = True
                        self.q.put(("line", inst, FLOOD_WARNING))
                    continue
                self.q.put(("line", inst, raw))
        except Exception as e:
            self.q.put(("line", inst, "[启动器] 读取输出出错: %r" % (e,)))
        finally:
            self.q.put(("exit", inst, proc))

    def _pump(self):
        started = time.perf_counter()
        handled = 0
        while handled < PUMP_MAX_EVENTS and (time.perf_counter() - started) < PUMP_TIME_BUDGET:
            try:
                kind, inst, payload = self.q.get_nowait()
            except queue.Empty:
                break
            handled += 1
            if kind == "line":
                self._on_line(inst, payload)
            elif kind == "status":
                self._on_status(inst, payload)
            elif kind == "version_done":
                self._on_version_done(inst, payload)
            elif kind == "version_fail":
                self._on_version_fail(inst, payload)
            else:
                self._on_exit(inst, payload)
        if not self._closing:
            self.root.after(20 if not self.q.empty() else 100, self._pump)

    def _on_status(self, inst, new):
        if new == inst.status:
            return
        inst.status = new
        if inst is self.current:
            self.set_status(new)
        self.refresh_list()

    def _on_line(self, inst, raw):
        line = ANSI_RE.sub("", raw).rstrip("\r\n")
        if not line.strip():
            return
        inst.logs.append(line)
        if inst is self.current:
            self.log_text.configure(state="normal")
            self.log_text.insert("end", line + "\n")
            if int(self.log_text.index("end-1c").split(".")[0]) > 2000:
                self.log_text.delete("1.0", "200.0")
            self.log_text.see("end")
            self.log_text.configure(state="disabled")

    def _on_exit(self, inst, proc):
        if proc is not inst.proc:
            return
        inst.proc = None
        inst.status = "未启动"
        inst.logs.append("[启动器] 代理进程已退出")
        if inst is self.current:
            self.set_status("未启动")
            self.pid_var.set("")
            self.set_controls(False)
            self.log("[启动器] 代理进程已退出")
        self.refresh_list()

    def stop_proxy(self):
        inst = self.current
        if inst is None or not inst.is_running():
            return
        self.set_status("停止中…")
        p = inst.proc
        try:
            p.stdin.write("shutdown\n")
            p.stdin.flush()
        except Exception:
            pass

        def waiter():
            for _ in range(40):
                if p.poll() is not None:
                    return
                time.sleep(0.1)
            try:
                p.kill()
            except Exception:
                pass

        threading.Thread(target=waiter, daemon=True).start()

    def send(self):
        self.send_text(self.cmd_var.get(), clear=True)

    def quick(self, cmd):
        self.send_text(cmd, clear=False)

    def send_login(self):
        cmd = build_login_command(self.pw_var.get())
        if not cmd:
            messagebox.showinfo("提示", "未设置登录指令（登录指令栏为空）")
            return
        self.send_text(cmd, clear=False)

    def send_text(self, cmd, clear=False):
        cmd = (cmd or "").strip()
        if not cmd:
            return
        inst = self.current
        if inst is None or not inst.is_running():
            messagebox.showinfo("提示", "当前实例的代理未启动")
            return
        try:
            inst.proc.stdin.write(cmd + "\n")
            inst.proc.stdin.flush()
        except Exception as e:
            messagebox.showerror("发送失败", repr(e))
            return
        inst.logs.append("> " + cmd)
        self.log("> " + cmd)
        if clear:
            self.cmd_var.set("")

    def _stop_all_sync(self):
        running = [i for i in self.instances if i.is_running()]
        for inst in running:
            try:
                inst.proc.stdin.write("shutdown\n")
                inst.proc.stdin.flush()
            except Exception:
                pass
        deadline = time.time() + 3.0
        while time.time() < deadline and any(i.is_running() for i in running):
            time.sleep(0.1)
        for inst in running:
            if inst.is_running():
                try:
                    inst.proc.kill()
                except Exception:
                    pass

    def quit_app(self):
        if any(i.is_running() for i in self.instances):
            if not messagebox.askyesno("退出", "停止所有正在运行的代理并退出？"):
                return
            self._stop_all_sync()
        self._closing = True
        self.root.destroy()

    def on_close(self):
        # 关窗口只隐藏；有代理在跑就继续后台运行。完全退出用“退出程序”。
        if any(i.is_running() for i in self.instances):
            if not self._hidden_notice:
                self._hidden_notice = True
                messagebox.showinfo(
                    "ZenithProxy",
                    "窗口已隐藏，正在运行的代理会继续在后台运行。\n"
                    "再次双击桌面“ZenithProxy 启动器”可重新打开。\n"
                    "要停止并完全退出请点“退出程序”。",
                )
            self.root.withdraw()
            return
        self._closing = True
        self.root.destroy()


def show_existing_window():
    """若已有启动器窗口（可能被隐藏），把它显示出来。"""
    try:
        import ctypes
        from ctypes import wintypes
        user32 = ctypes.windll.user32
        prefix = "ZenithProxy 启动器"
        found = []

        EnumWindowsProc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

        def callback(hwnd, lparam):
            length = user32.GetWindowTextLengthW(hwnd)
            if length:
                buf = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buf, length + 1)
                if buf.value.startswith(prefix):
                    found.append(hwnd)
            return True

        user32.EnumWindows(EnumWindowsProc(callback), 0)
        if found:
            hwnd = found[0]
            user32.ShowWindow(hwnd, 9)  # SW_RESTORE
            user32.SetForegroundWindow(hwnd)
            return True
    except Exception:
        pass
    return False


def apply_taskbar_icon(root):
    """把任务栏图标换成 copper golem（WM_SETICON；配合 AppUserModelID）"""
    try:
        import ctypes
        from ctypes import wintypes
        u = ctypes.windll.user32
        ico = os.path.join(BASE, "icon.ico")
        if not os.path.isfile(ico):
            return
        u.LoadImageW.argtypes = [wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT,
                                 ctypes.c_int, ctypes.c_int, wintypes.UINT]
        u.LoadImageW.restype = wintypes.HANDLE
        cx = u.GetSystemMetrics(11) or 32
        cy = u.GetSystemMetrics(12) or 32
        scx = u.GetSystemMetrics(49) or 16
        scy = u.GetSystemMetrics(50) or 16
        big = u.LoadImageW(None, ico, 1, cx, cy, 0x10)
        small = u.LoadImageW(None, ico, 1, scx, scy, 0x10)
        u.GetParent.argtypes = [wintypes.HWND]
        u.GetParent.restype = wintypes.HWND
        w = wintypes.HWND(root.winfo_id())
        hwnd = u.GetParent(w) or w
        if not hwnd:
            return
        u.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
        u.SendMessageW.restype = wintypes.LPARAM
        if big:
            u.SendMessageW(hwnd, 0x80, 1, big)
        if small:
            u.SendMessageW(hwnd, 0x80, 0, small)
    except Exception:
        pass


def main():
    autostart = "--autostart" in sys.argv
    open_guide = "--command-guide" in sys.argv
    if show_existing_window():
        return
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("ZenithProxy.Launcher")
    except Exception:
        pass
    ctk.set_appearance_mode("dark")
    root = ctk.CTk(fg_color=BG)
    init_fonts()
    app = App(root, autostart=autostart)
    if open_guide:
        root.after(250, app.open_command_guide)
    root.update_idletasks()
    apply_taskbar_icon(root)
    root.after(800, lambda: apply_taskbar_icon(root))
    root.mainloop()


if __name__ == "__main__":
    main()
