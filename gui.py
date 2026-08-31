"""科小助 桌面版 GUI（tkinter，Python 自带，零额外依赖）。

用法：
    python gui.py        # 或双击 run.bat / 运行 bash run.sh

功能：
    - 聊天对话（多轮、来源链接可点击、预置问题）
    - 设置面板：配置 API Key / 接口地址 / 模型，保存即生效，可测试连接、清除 Key
    - 与网页版共用 backend 包逻辑（RAG、多智能体、离线降级），无需启动 Web 服务

注意：LLM 调用在网络线程中执行，界面不会卡顿。
"""
import threading
import webbrowser
import tkinter as tk
from tkinter import messagebox

from backend import config
from backend.agents.orchestrator import Orchestrator
from backend.rag.retriever import ensure_index

FONT = ("Microsoft YaHei UI", 11)
FONT_SMALL = ("Microsoft YaHei UI", 9)
BOT_BG = "#ffffff"
USER_BG = "#2b5fbf"
USER_FG = "#ffffff"
META_FG = "#8a919c"
BG = "#f2f5fa"

GREETING = "你好，我是科小助！可以问我校园生活相关问题，例如：\n· 东区到西区的校车几点发车\n· 图书馆几点开门\n· 成绩单怎么打印"
SUGGESTIONS = ["东区到西区的校车几点发车", "图书馆几点开门", "成绩单怎么打印"]
INTENT_LABEL = {"tool_bus": "校车", "knowledge": "知识问答", "general": "闲聊"}


class KexiaozhuApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.orch = Orchestrator()
        self.history: list[dict] = []
        self.busy = False
        self._build_ui()
        self._append_bot(GREETING, meta=None)
        self.refresh_status()

    # ---------- 界面构建 ----------

    def _build_ui(self) -> None:
        self.root.title("科小助 · 中国科大校园智能问答助手")
        self.root.geometry("760x620")
        self.root.minsize(560, 440)
        self.root.configure(bg=BG)

        header = tk.Frame(self.root, bg="#2b5fbf")
        header.pack(fill="x")
        tk.Label(header, text="科小助", font=("Microsoft YaHei UI", 15, "bold"),
                 bg="#2b5fbf", fg="white").pack(side="left", padx=14, pady=10)
        tk.Label(header, text="中国科大校园智能问答助手", font=FONT_SMALL,
                 bg="#2b5fbf", fg="#dce6f8").pack(side="left", pady=10)

        self.status_label = tk.Label(header, text="…", font=FONT_SMALL,
                                     bg="#2b5fbf", fg="#fbbf24")
        self.status_label.pack(side="right", padx=8, pady=10)

        tk.Button(header, text="清空对话", command=self.clear_chat,
                  bg="#2b5fbf", fg="white", relief="flat", activebackground="#1e4588",
                  activeforeground="white", font=FONT_SMALL, cursor="hand2"
                  ).pack(side="right", padx=4, pady=8)
        tk.Button(header, text="设置", command=self.open_settings,
                  bg="#2b5fbf", fg="white", relief="flat", activebackground="#1e4588",
                  activeforeground="white", font=FONT_SMALL, cursor="hand2"
                  ).pack(side="right", padx=10, pady=8)

        self.chat = tk.Text(self.root, state="disabled", wrap="word", font=FONT,
                            bg=BG, relief="flat", padx=16, pady=12, cursor="arrow",
                            spacing1=3, spacing3=5)
        self.chat.pack(fill="both", expand=True)

        self.chat.tag_configure("user", background=USER_BG, foreground=USER_FG,
                                justify="right", lmargin1=90, lmargin2=90,
                                spacing1=4, spacing3=4)
        self.chat.tag_configure("bot", background=BOT_BG, justify="left",
                                lmargin1=6, lmargin2=6, spacing1=4, spacing3=4)
        self.chat.tag_configure("meta", foreground=META_FG, font=FONT_SMALL, spacing1=2)
        self.chat.tag_configure("src", foreground="#2b5fbf", font=FONT_SMALL, underline=True)

        tips = tk.Frame(self.root, bg=BG)
        tips.pack(fill="x", padx=12, pady=(0, 6))
        for q in SUGGESTIONS:
            tk.Button(tips, text=q, font=FONT_SMALL, bg="white", fg="#2b5fbf",
                      relief="flat", cursor="hand2", activebackground="#eef3fc",
                      command=lambda q=q: self._quick_ask(q)
                      ).pack(side="left", padx=(0, 6), pady=4)

        bottom = tk.Frame(self.root, bg="white")
        bottom.pack(fill="x", padx=0, pady=0)
        self.entry = tk.Entry(bottom, font=FONT, relief="solid", bd=1)
        self.entry.pack(side="left", fill="x", expand=True, padx=(12, 8), pady=10)
        self.entry.bind("<Return>", self.send)
        self.send_btn = tk.Button(bottom, text="发送", command=self.send,
                                  bg="#2b5fbf", fg="white", font=FONT,
                                  relief="flat", cursor="hand2", padx=20,
                                  activebackground="#1e4588", activeforeground="white")
        self.send_btn.pack(side="right", padx=(0, 12), pady=10)

    # ---------- 对话 ----------

    def _append_bot(self, text: str, meta: str | None) -> None:
        self.chat.configure(state="normal")
        self.chat.insert("end", text + "\n", ("bot",))
        if meta:
            self.chat.insert("end", meta + "\n", ("meta",))
        self.chat.configure(state="disabled")
        self.chat.see("end")

    def _append_user(self, text: str) -> None:
        self.chat.configure(state="normal")
        self.chat.insert("end", text + "\n", ("user",))
        self.chat.configure(state="disabled")
        self.chat.see("end")

    def _append_sources(self, sources: list[dict]) -> None:
        if not sources:
            return
        self.chat.configure(state="normal")
        parts = []
        for i, s in enumerate(sources):
            tag = f"src{i}"
            self.chat.tag_configure(tag, foreground="#2b5fbf", font=FONT_SMALL, underline=True)
            if s.get("url"):
                self.chat.tag_bind(tag, "<Button-1>", lambda e, u=s["url"]: webbrowser.open(u))
                self.chat.tag_bind(tag, "<Enter>", lambda e: self.chat.configure(cursor="hand2"))
                self.chat.tag_bind(tag, "<Leave>", lambda e: self.chat.configure(cursor="arrow"))
            parts.append(f"  来源{i + 1}：{s['title']}")
            self.chat.insert("end", f"  来源{i + 1}：{s['title']}", ("meta",))
            if s.get("url"):
                self.chat.insert("end", f"  {s['url']}", (tag,))
            self.chat.insert("end", "\n", ("meta",))
        self.chat.configure(state="disabled")
        self.chat.see("end")

    def send(self, _event=None) -> None:
        if self.busy:
            return
        q = self.entry.get().strip()
        if not q:
            return
        self.entry.delete(0, "end")
        self._append_user(q)
        self.history.append({"role": "user", "content": q})
        self._set_busy(True)
        threading.Thread(target=self._worker, daemon=True).start()

    def _worker(self) -> None:
        try:
            res = self.orch.chat(self.history)
        except Exception as exc:  # noqa: BLE001
            res = {"reply": f"出错了：{exc}", "sources": [], "intent": "error"}
        self.root.after(0, lambda: self._done(res))

    def _done(self, res: dict) -> None:
        meta = "意图：" + INTENT_LABEL.get(res["intent"], res["intent"])
        self._append_bot(res["reply"], meta=meta)
        self._append_sources(res.get("sources", []))
        self.history.append({"role": "assistant", "content": res["reply"]})
        self._set_busy(False)

    def _quick_ask(self, q: str) -> None:
        self.entry.delete(0, "end")
        self.entry.insert(0, q)
        self.send()

    def _set_busy(self, busy: bool) -> None:
        self.busy = busy
        self.send_btn.configure(state="disabled" if busy else "normal",
                                text="思考中…" if busy else "发送")

    def clear_chat(self) -> None:
        self.history = []
        self.chat.configure(state="normal")
        self.chat.delete("1.0", "end")
        self.chat.configure(state="disabled")
        self._append_bot("已清空对话。有什么可以帮你的？", meta=None)

    # ---------- 状态与设置 ----------

    def refresh_status(self) -> None:
        if self.orch.llm.available:
            self.status_label.configure(text=f"● 大模型已连接：{self.orch.llm.model}", fg="#4ade80")
        elif config.llm_api_key():
            self.status_label.configure(text="● 已配置 Key，连接不可用", fg="#fbbf24")
        else:
            self.status_label.configure(text="● 离线演示模式（点击「设置」配置）", fg="#fbbf24")

    def open_settings(self) -> None:
        win = tk.Toplevel(self.root)
        win.title("设置")
        win.geometry("480x380")
        win.transient(self.root)
        win.grab_set()
        win.resizable(False, False)

        def mask(key: str) -> str:
            if not key:
                return ""
            return key[:4] + "****" + key[-4:] if len(key) > 8 else key[:2] + "****"

        key = config.llm_api_key()
        base_url = config.llm_base_url()
        model = config.llm_model()

        tk.Label(win, text="大模型连接状态", font=FONT).pack(anchor="w", padx=16, pady=(14, 4))
        state_text = "已连接（" + model + "）" if self.orch.llm.available else (
            "已配置 Key，连接不可用" if key else "离线演示模式：未配置大模型")
        tk.Label(win, text=state_text, font=FONT_SMALL, fg="#2e9e5b" if self.orch.llm.available else "#d97706"
                 ).pack(anchor="w", padx=16)

        tk.Label(win, text="API Key", font=FONT).pack(anchor="w", padx=16, pady=(14, 2))
        key_var = tk.StringVar()
        key_entry = tk.Entry(win, textvariable=key_var, show="*", font=FONT, width=46)
        key_entry.pack(anchor="w", padx=16)
        key_hint = tk.Label(win, font=FONT_SMALL, fg=META_FG,
                            text=("已保存：" + mask(key) + "（输入新值覆盖，留空保持不变）") if key else "尚未配置，将使用离线演示模式")
        key_hint.pack(anchor="w", padx=16, pady=(2, 0))

        def toggle_key() -> None:
            key_entry.configure(show="" if key_entry.cget("show") else "*")

        tk.Checkbutton(win, text="显示 Key", font=FONT_SMALL, command=toggle_key
                       ).pack(anchor="w", padx=16)

        tk.Label(win, text="接口地址 Base URL（OpenAI 兼容）", font=FONT).pack(anchor="w", padx=16, pady=(12, 2))
        url_var = tk.StringVar(value=base_url)
        tk.Entry(win, textvariable=url_var, font=FONT, width=46).pack(anchor="w", padx=16)
        tk.Label(win, text="留空则使用离线演示模式", font=FONT_SMALL, fg=META_FG).pack(anchor="w", padx=16)

        tk.Label(win, text="模型名称", font=FONT).pack(anchor="w", padx=16, pady=(12, 2))
        model_var = tk.StringVar(value=model)
        tk.Entry(win, textvariable=model_var, font=FONT, width=46).pack(anchor="w", padx=16)
        tk.Label(win, text="如 deepseek-v4、GLM5.2 等", font=FONT_SMALL, fg=META_FG).pack(anchor="w", padx=16)

        status_lbl = tk.Label(win, text="", font=FONT_SMALL, fg="#2e9e5b")
        status_lbl.pack(anchor="w", padx=16, pady=(10, 0))

        def save(test: bool) -> None:
            config.update_settings(
                api_key=key_var.get().strip() or None,
                base_url=url_var.get().strip() or None,
                model=model_var.get().strip() or None,
            )
            self.orch.reload_llm()
            self.refresh_status()
            new_key = config.llm_api_key()
            key_hint.configure(text=("已保存：" + mask(new_key)) if new_key else "尚未配置，将使用离线演示模式")
            if not test:
                status_lbl.configure(text="已保存，立即生效")
                return
            if not self.orch.llm.available:
                status_lbl.configure(text="已保存，但未配置 Key 或地址（离线演示模式）", fg="#d97706")
                return
            status_lbl.configure(text="正在测试连接…")
            win.update_idletasks()

            def worker() -> None:
                ok = bool(self.orch.llm.chat(
                    [{"role": "system", "content": "只回复两个字：OK"}],
                    temperature=0.0, max_tokens=8,
                ))
                self.root.after(0, lambda: status_lbl.configure(
                    text="连接成功，大模型已就绪" if ok else "连接失败，请检查地址和 Key",
                    fg="#2e9e5b" if ok else "#c0392b"))

            threading.Thread(target=worker, daemon=True).start()

        btns = tk.Frame(win)
        btns.pack(fill="x", padx=16, pady=(18, 14))
        tk.Button(btns, text="清除 Key", font=FONT_SMALL, fg="#c0392b", relief="flat",
                  cursor="hand2", command=lambda: clear_key()
                  ).pack(side="left")
        tk.Button(btns, text="仅保存", font=FONT, relief="flat", bg="#eef0f4", fg="#23272e",
                  cursor="hand2", command=lambda: save(False)
                  ).pack(side="right", padx=(8, 0))
        tk.Button(btns, text="保存并测试连接", font=FONT, bg="#2b5fbf", fg="white", relief="flat",
                  cursor="hand2", command=lambda: save(True)
                  ).pack(side="right")

        def clear_key() -> None:
            config.update_settings(api_key="")
            self.orch.reload_llm()
            self.refresh_status()
            key_var.set("")
            key_hint.configure(text="已清除，将使用离线演示模式")
            status_lbl.configure(text="API Key 已清除", fg="#d97706")

    # ---------- 启动 ----------

    def run(self) -> None:
        self.entry.focus_set()
        self.root.mainloop()


def main() -> None:
    ensure_index()
    root = tk.Tk()
    app = KexiaozhuApp(root)
    app.run()


if __name__ == "__main__":
    main()
