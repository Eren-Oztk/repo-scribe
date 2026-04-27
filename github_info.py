import os
import json
import base64
import threading
import re
import time
import customtkinter as ctk
from tkinter import messagebox
import requests

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

CONFIG_FILE = "config.json"

# ─── PALETTE — yüksek kontrast, net görünür ───────────────────────────────────
C = {
    "bg":          "#111318",   # zemin
    "sidebar":     "#17191F",   # sol panel
    "card":        "#1E2028",   # input ve kartlar
    "card_border": "#2E3140",   # input kenarlık — görünür
    "hover":       "#252832",
    "selected":    "#252D45",   # seçili repo
    "accent":      "#4F8EF7",   # mavi accent
    "accent_hover":"#3A7AE4",
    "green":       "#2ECC71",
    "green_dark":  "#27AE60",
    "amber":       "#F0A500",
    "amber_dark":  "#D4900A",
    "red":         "#E05555",
    # Yazı renkleri — NET
    "text":        "#ECEEF5",   # ana yazı — neredeyse beyaz
    "text_sec":    "#A0A8C0",   # ikincil
    "text_dim":    "#5A6080",   # label, placeholder
    "text_label":  "#C8CCE0",   # form label
}

AI_PROVIDERS = {
    "OpenAI":   {"models": ["gpt-4o", "gpt-4o-mini", "gpt-3.5-turbo"],                    "ph": "sk-..."},
    "Claude":   {"models": ["claude-opus-4-5", "claude-sonnet-4-5", "claude-haiku-4-5"],   "ph": "sk-ant-..."},
    "Gemini":   {"models": ["gemini-2.0-flash", "gemini-1.5-pro", "gemini-1.5-flash"],     "ph": "AIza..."},
    "DeepSeek": {"models": ["deepseek-chat", "deepseek-reasoner"],                         "ph": "sk-..."},
}

LANGUAGES = ["Türkçe", "English", "Deutsch", "Español", "Français", "Русский", "Português", "日本語", "中文"]


# ─── AI ───────────────────────────────────────────────────────────────────────

def call_ai(provider, api_key, model, prompt):
    if provider == "OpenAI":
        h = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        r = requests.post("https://api.openai.com/v1/chat/completions", headers=h,
                          json={"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0.3}, timeout=30)
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]
    elif provider == "Claude":
        h = {"x-api-key": api_key, "anthropic-version": "2023-06-01", "Content-Type": "application/json"}
        r = requests.post("https://api.anthropic.com/v1/messages", headers=h,
                          json={"model": model, "max_tokens": 1024, "messages": [{"role": "user", "content": prompt}]}, timeout=30)
        r.raise_for_status()
        return r.json()["content"][0]["text"]
    elif provider == "Gemini":
        r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}",
                          json={"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.3}}, timeout=30)
        r.raise_for_status()
        return r.json()["candidates"][0]["content"]["parts"][0]["text"]
    elif provider == "DeepSeek":
        h = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        r = requests.post("https://api.deepseek.com/v1/chat/completions", headers=h,
                          json={"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0.3}, timeout=30)
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]
    raise ValueError(f"Bilinmeyen provider: {provider}")


def build_prompt(repo_name, readme, lang):
    return f"""GitHub repo: '{repo_name}'
README:
{readme[:2000]}

SADECE bu formatta yanıt ver:
DESCRIPTION: ({lang} dilinde, 1-2 cümle, ne yaptığını anlat)
TOPICS: (5-7 İngilizce etiket, sadece virgülle)
"""

def parse_ai(text):
    d = re.search(r'DESCRIPTION:\s*(.*?)(?=TOPICS:|$)', text, re.IGNORECASE | re.DOTALL)
    t = re.search(r'TOPICS:\s*(.*)', text, re.IGNORECASE | re.DOTALL)
    return (d.group(1).strip() if d else text.strip()), (t.group(1).strip() if t else "")

def clean_topics(raw):
    out = []
    for t in raw.split(","):
        t = re.sub(r'[^a-z0-9\-]', '', t.strip().lower().replace(" ", "-"))[:50]
        if t: out.append(t)
    return out


# ─── SETTINGS MODAL ───────────────────────────────────────────────────────────

class SettingsModal(ctk.CTkToplevel):
    def __init__(self, parent, cfg, on_save):
        super().__init__(parent)
        self.title("Ayarlar")
        self.geometry("480x520")
        self.resizable(False, False)
        self.configure(fg_color=C["card"])
        self.grab_set()
        self.on_save = on_save
        self.cfg = cfg.copy()

        ctk.CTkLabel(self, text="Ayarlar", font=ctk.CTkFont("Arial", 18, "bold"),
                     text_color=C["text"]).pack(anchor="w", padx=28, pady=(24, 20))

        def field(label, key, show=None, ph=""):
            ctk.CTkLabel(self, text=label, font=ctk.CTkFont("Arial", 11, "bold"),
                         text_color=C["text_label"]).pack(anchor="w", padx=28, pady=(8, 2))
            e = ctk.CTkEntry(self, show=show, placeholder_text=ph,
                             fg_color=C["bg"], border_color=C["card_border"], border_width=1,
                             text_color=C["text"], placeholder_text_color=C["text_dim"],
                             height=38, corner_radius=6, font=ctk.CTkFont("Arial", 13))
            e.pack(fill="x", padx=28)
            if cfg.get(key): e.insert(0, cfg[key])
            return e

        self.e_user = field("GitHub Kullanıcı Adı", "username", ph="octocat")
        self.e_gh   = field("GitHub Token", "gh_token", show="*", ph="ghp_...")
        self.e_key  = field("AI API Key", "api_key", show="*", ph="sk-...")

        ctk.CTkLabel(self, text="Çıktı Dili", font=ctk.CTkFont("Arial", 11, "bold"),
                     text_color=C["text_label"]).pack(anchor="w", padx=28, pady=(8, 2))
        self.lang = ctk.StringVar(value=cfg.get("language", "Türkçe"))
        ctk.CTkComboBox(self, variable=self.lang, values=LANGUAGES,
                        fg_color=C["bg"], border_color=C["card_border"], border_width=1,
                        button_color=C["card_border"], button_hover_color=C["accent"],
                        dropdown_fg_color=C["card"], text_color=C["text"],
                        height=38, corner_radius=6, font=ctk.CTkFont("Arial", 13)
                        ).pack(fill="x", padx=28)

        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(fill="x", padx=28, pady=28)

        ctk.CTkButton(row, text="İptal", width=110, height=40,
                      fg_color=C["hover"], hover_color=C["card_border"],
                      text_color=C["text_sec"], font=ctk.CTkFont("Arial", 13),
                      corner_radius=6, command=self.destroy).pack(side="left")

        ctk.CTkButton(row, text="Kaydet", width=110, height=40,
                      fg_color=C["accent"], hover_color=C["accent_hover"],
                      text_color="white", font=ctk.CTkFont("Arial", 13, "bold"),
                      corner_radius=6, command=self._save).pack(side="right")

    def _save(self):
        self.cfg.update({
            "username": self.e_user.get().strip(),
            "gh_token": self.e_gh.get().strip(),
            "api_key":  self.e_key.get().strip(),
            "language": self.lang.get(),
        })
        self.on_save(self.cfg)
        self.destroy()


# ─── ANA UYGULAMA ─────────────────────────────────────────────────────────────

class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("GitHub AI Repo Manager")
        self.geometry("1140x760")
        self.minsize(960, 640)
        self.configure(fg_color=C["bg"])

        self.repos_data   = {}
        self.current_repo = None
        self.repo_buttons = {}
        self.config_data  = {}
        self.provider_var = ctk.StringVar(value="Claude")
        self.model_var    = ctk.StringVar(value="claude-sonnet-4-5")

        self._ui()
        self.load_config()

    # ── UI ────────────────────────────────────────────────────────────────────

    def _ui(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self._sidebar()
        self._main()

    def _sidebar(self):
        sb = ctk.CTkFrame(self, fg_color=C["sidebar"], corner_radius=0, width=272)
        sb.grid(row=0, column=0, sticky="nsew")
        sb.grid_propagate(False)
        sb.grid_rowconfigure(5, weight=1)
        sb.grid_columnconfigure(0, weight=1)

        # Logo
        logo_row = ctk.CTkFrame(sb, fg_color="transparent", height=60)
        logo_row.grid(row=0, column=0, sticky="ew")
        logo_row.grid_propagate(False)
        ctk.CTkLabel(logo_row, text="◈  RepoAI",
                     font=ctk.CTkFont("Arial", 17, "bold"), text_color=C["text"]
                     ).place(x=20, y=18)

        # Divider
        ctk.CTkFrame(sb, height=1, fg_color=C["card_border"]).grid(row=1, column=0, sticky="ew")

        # Provider + Model
        pm = ctk.CTkFrame(sb, fg_color="transparent")
        pm.grid(row=2, column=0, sticky="ew", padx=16, pady=(14, 0))
        pm.grid_columnconfigure((0,1), weight=1)

        for col, label in enumerate(["PROVIDER", "MODEL"]):
            ctk.CTkLabel(pm, text=label, font=ctk.CTkFont("Arial", 9, "bold"),
                         text_color=C["text_dim"]).grid(row=0, column=col, sticky="w",
                                                         padx=(0, 8) if col == 0 else (8, 0))

        combo_kw = dict(
            fg_color=C["card"], border_color=C["card_border"], border_width=1,
            button_color=C["card_border"], button_hover_color=C["accent"],
            dropdown_fg_color=C["card"], text_color=C["text"],
            height=34, corner_radius=6, font=ctk.CTkFont("Arial", 12)
        )
        self.cb_provider = ctk.CTkComboBox(pm, variable=self.provider_var,
                                            values=list(AI_PROVIDERS.keys()),
                                            command=self._provider_changed, **combo_kw)
        self.cb_provider.grid(row=1, column=0, sticky="ew", pady=(4,0))

        self.cb_model = ctk.CTkComboBox(pm, variable=self.model_var,
                                         values=AI_PROVIDERS["Claude"]["models"], **combo_kw)
        self.cb_model.grid(row=1, column=1, sticky="ew", padx=(8,0), pady=(4,0))

        # Repo başlık + fetch butonu
        rh = ctk.CTkFrame(sb, fg_color="transparent")
        rh.grid(row=3, column=0, sticky="ew", padx=16, pady=(18, 0))
        rh.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(rh, text="REPOLAR", font=ctk.CTkFont("Arial", 9, "bold"),
                     text_color=C["text_dim"]).grid(row=0, column=0, sticky="w")

        self.btn_fetch = ctk.CTkButton(rh, text="Getir", width=56, height=26,
                                        fg_color=C["card"], hover_color=C["card_border"],
                                        text_color=C["text_sec"], border_color=C["card_border"],
                                        border_width=1, font=ctk.CTkFont("Arial", 10),
                                        corner_radius=5, command=self.load_repos_thread)
        self.btn_fetch.grid(row=0, column=1, sticky="e")

        # Search
        self.ent_search = ctk.CTkEntry(rh, placeholder_text="Ara...",
                                        fg_color=C["card"], border_color=C["card_border"],
                                        border_width=1, text_color=C["text"],
                                        placeholder_text_color=C["text_dim"],
                                        height=32, corner_radius=6, font=ctk.CTkFont("Arial", 12))
        self.ent_search.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(6, 0))
        self.ent_search.bind("<KeyRelease>", self._filter)

        # Repo scroll listesi
        self.repo_scroll = ctk.CTkScrollableFrame(
            sb, fg_color="transparent",
            scrollbar_button_color=C["card_border"],
            scrollbar_button_hover_color=C["text_dim"]
        )
        self.repo_scroll.grid(row=5, column=0, sticky="nsew", padx=6, pady=(6, 0))

        # Alt bar
        ctk.CTkFrame(sb, height=1, fg_color=C["card_border"]).grid(row=6, column=0, sticky="ew")

        bottom = ctk.CTkFrame(sb, fg_color="transparent")
        bottom.grid(row=7, column=0, sticky="ew", padx=16, pady=10)
        bottom.grid_columnconfigure(0, weight=1)

        self.lbl_status = ctk.CTkLabel(bottom, text="Bekleniyor",
                                        font=ctk.CTkFont("Arial", 11), text_color=C["text_dim"])
        self.lbl_status.grid(row=0, column=0, sticky="w")

        ctk.CTkButton(bottom, text="⚙", width=34, height=34,
                      fg_color=C["card"], hover_color=C["card_border"],
                      text_color=C["text_sec"], border_color=C["card_border"],
                      border_width=1, font=ctk.CTkFont("Arial", 15),
                      corner_radius=6, command=self._settings
                      ).grid(row=0, column=1, sticky="e")

    def _main(self):
        main = ctk.CTkFrame(self, fg_color="transparent")
        main.grid(row=0, column=1, sticky="nsew")
        main.grid_rowconfigure(2, weight=1)
        main.grid_columnconfigure(0, weight=1)

        # Repo başlık
        top = ctk.CTkFrame(main, fg_color="transparent")
        top.grid(row=0, column=0, sticky="ew", padx=36, pady=(32, 0))
        top.grid_columnconfigure(0, weight=1)

        self.lbl_name = ctk.CTkLabel(top, text="Soldan bir repo seç",
                                      font=ctk.CTkFont("Arial", 22, "bold"), text_color=C["text"])
        self.lbl_name.grid(row=0, column=0, sticky="w")

        self.lbl_meta = ctk.CTkLabel(top, text="",
                                      font=ctk.CTkFont("Arial", 12), text_color=C["text_sec"])
        self.lbl_meta.grid(row=1, column=0, sticky="w", pady=(2, 0))

        # Ince çizgi
        ctk.CTkFrame(main, height=1, fg_color=C["card_border"]
                     ).grid(row=1, column=0, sticky="ew", padx=36, pady=(16, 0))

        # İçerik scroll
        scroll = ctk.CTkScrollableFrame(
            main, fg_color="transparent",
            scrollbar_button_color=C["card_border"],
            scrollbar_button_hover_color=C["text_dim"]
        )
        scroll.grid(row=2, column=0, sticky="nsew")

        inner = ctk.CTkFrame(scroll, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=36, pady=24)
        inner.grid_columnconfigure(0, weight=1)

        # ── Description ──
        ctk.CTkLabel(inner, text="Description",
                     font=ctk.CTkFont("Arial", 12, "bold"), text_color=C["text_label"]
                     ).grid(row=0, column=0, sticky="w", pady=(0, 4))

        self.txt_desc = ctk.CTkTextbox(
            inner, height=100,
            font=ctk.CTkFont("Arial", 13),
            fg_color=C["card"], border_color=C["card_border"], border_width=1,
            text_color=C["text"], corner_radius=8
        )
        self.txt_desc.grid(row=1, column=0, sticky="ew", pady=(0, 20))

        # ── Topics ──
        ctk.CTkLabel(inner, text="Topics  —  virgülle ayır",
                     font=ctk.CTkFont("Arial", 12, "bold"), text_color=C["text_label"]
                     ).grid(row=2, column=0, sticky="w", pady=(0, 4))

        self.ent_topics = ctk.CTkEntry(
            inner, height=40,
            font=ctk.CTkFont("Arial", 13),
            fg_color=C["card"], border_color=C["card_border"], border_width=1,
            text_color=C["text"], placeholder_text_color=C["text_dim"],
            corner_radius=8
        )
        self.ent_topics.grid(row=3, column=0, sticky="ew", pady=(0, 24))

        # ── Diff Preview (gizli) ──
        self.diff_card = ctk.CTkFrame(inner, fg_color=C["card"],
                                       border_color=C["card_border"], border_width=1, corner_radius=8)
        self.diff_card.grid(row=4, column=0, sticky="ew", pady=(0, 12))
        self.diff_card.grid_remove()

        diff_top = ctk.CTkFrame(self.diff_card, fg_color="transparent")
        diff_top.pack(fill="x", padx=14, pady=(10, 0))
        ctk.CTkLabel(diff_top, text="● Önizleme",
                     font=ctk.CTkFont("Arial", 11, "bold"), text_color=C["text_sec"]).pack(side="left")
        ctk.CTkButton(diff_top, text="✕", width=24, height=24,
                      fg_color="transparent", hover_color=C["hover"],
                      text_color=C["text_dim"], font=ctk.CTkFont("Arial", 12),
                      command=lambda: self.diff_card.grid_remove()).pack(side="right")

        self.txt_diff = ctk.CTkTextbox(
            self.diff_card, height=80,
            font=ctk.CTkFont("Courier", 11),
            fg_color="transparent", text_color=C["text_sec"], state="disabled"
        )
        self.txt_diff.pack(fill="x", padx=10, pady=(4, 10))

        # ── Kayıt Feedback Banner (gizli) ──
        self.save_banner = ctk.CTkFrame(inner, fg_color=C["card"],
                                         border_color=C["card_border"], border_width=1, corner_radius=8)
        self.save_banner.grid(row=5, column=0, sticky="ew", pady=(0, 12))
        self.save_banner.grid_remove()

        banner_inner = ctk.CTkFrame(self.save_banner, fg_color="transparent")
        banner_inner.pack(fill="x", padx=14, pady=10)

        self.banner_icon = ctk.CTkLabel(banner_inner, text="●",
                                         font=ctk.CTkFont("Arial", 14, "bold"), text_color=C["green"])
        self.banner_icon.pack(side="left", padx=(0, 8))

        self.banner_msg = ctk.CTkLabel(banner_inner, text="",
                                        font=ctk.CTkFont("Arial", 12), text_color=C["text"])
        self.banner_msg.pack(side="left", fill="x", expand=True)

        ctk.CTkButton(banner_inner, text="✕", width=24, height=24,
                      fg_color="transparent", hover_color=C["hover"],
                      text_color=C["text_dim"], font=ctk.CTkFont("Arial", 12),
                      command=lambda: self.save_banner.grid_remove()).pack(side="right")

        # ── Butonlar ──
        btn_row = ctk.CTkFrame(inner, fg_color="transparent")
        btn_row.grid(row=6, column=0, sticky="ew")
        btn_row.grid_columnconfigure((0, 1, 2), weight=1)

        self.btn_ai = ctk.CTkButton(
            btn_row, text="🤖  AI ile Doldur", height=44,
            fg_color=C["amber"], hover_color=C["amber_dark"],
            text_color="#111318", font=ctk.CTkFont("Arial", 13, "bold"),
            corner_radius=8, state="disabled", command=self.ask_ai_thread
        )
        self.btn_ai.grid(row=0, column=0, sticky="ew", padx=(0, 8))

        self.btn_save = ctk.CTkButton(
            btn_row, text="💾  GitHub'a Kaydet", height=44,
            fg_color=C["green"], hover_color=C["green_dark"],
            text_color="#111318", font=ctk.CTkFont("Arial", 13, "bold"),
            corner_radius=8, state="disabled", command=self.save_to_github
        )
        self.btn_save.grid(row=0, column=1, sticky="ew", padx=(0, 8))

        self.btn_bulk = ctk.CTkButton(
            btn_row, text="⚡  Toplu Güncelle", height=44,
            fg_color=C["accent"], hover_color=C["accent_hover"],
            text_color="white", font=ctk.CTkFont("Arial", 13, "bold"),
            corner_radius=8, state="disabled", command=self.bulk_update_thread
        )
        self.btn_bulk.grid(row=0, column=2, sticky="ew")

        # ── Bulk Progress (gizli) ──
        self.bulk_card = ctk.CTkFrame(inner, fg_color=C["card"],
                                       border_color=C["card_border"], border_width=1, corner_radius=8)
        self.bulk_card.grid(row=7, column=0, sticky="ew", pady=(16, 0))
        self.bulk_card.grid_remove()

        self.lbl_bulk = ctk.CTkLabel(self.bulk_card, text="",
                                      font=ctk.CTkFont("Arial", 12), text_color=C["text_sec"])
        self.lbl_bulk.pack(anchor="w", padx=16, pady=(14, 6))

        self.progress = ctk.CTkProgressBar(self.bulk_card, height=6, corner_radius=3,
                                            fg_color=C["card_border"], progress_color=C["accent"])
        self.progress.pack(fill="x", padx=16, pady=(0, 14))
        self.progress.set(0)

    # ── YARDIMCILAR ───────────────────────────────────────────────────────────

    def _set_status(self, msg, color=None):
        self.lbl_status.configure(text=msg, text_color=color or C["text_dim"])

    def _provider_changed(self, val=None):
        p = self.provider_var.get()
        models = AI_PROVIDERS[p]["models"]
        self.cb_model.configure(values=models)
        self.model_var.set(models[0])

    def _settings(self):
        SettingsModal(self, self.config_data, self._save_config)

    def _save_config(self, cfg):
        self.config_data = cfg
        self.config_data["provider"] = self.provider_var.get()
        self.config_data["model"] = self.model_var.get()
        with open(CONFIG_FILE, "w") as f:
            json.dump(self.config_data, f, indent=2)
        self._set_status("Ayarlar kaydedildi ✓", C["green"])

    # ── CONFIG ────────────────────────────────────────────────────────────────

    def load_config(self):
        if not os.path.exists(CONFIG_FILE):
            return
        try:
            with open(CONFIG_FILE) as f:
                self.config_data = json.load(f)
            p = self.config_data.get("provider", "Claude")
            self.provider_var.set(p)
            self._provider_changed()
            m = self.config_data.get("model", "")
            if m: self.model_var.set(m)
        except Exception as e:
            print(f"Config err: {e}")

    # ── REPO LİSTESİ ─────────────────────────────────────────────────────────

    def load_repos_thread(self):
        self._set_status("Yükleniyor...")
        self.btn_fetch.configure(text="...", state="disabled")
        threading.Thread(target=self._load_repos, daemon=True).start()

    def _load_repos(self):
        try:
            from github import Github
            u = self.config_data.get("username", "").strip()
            t = self.config_data.get("gh_token", "").strip()
            if not u or not t:
                raise ValueError("Ayarlardan (⚙) kullanıcı adı ve token gir")
            repos = Github(t).get_user(u).get_repos()
            self.repos_data = dict(sorted({r.name: r for r in repos}.items(), key=lambda x: x[0].lower()))
            self._render_repos(list(self.repos_data.keys()))
            self._set_status(f"{len(self.repos_data)} repo yüklendi", C["green"])
            self.btn_bulk.configure(state="normal")
        except Exception as e:
            self._set_status(f"Hata: {e}", C["red"])
        finally:
            self.btn_fetch.configure(text="Getir", state="normal")

    def _render_repos(self, names):
        for w in self.repo_scroll.winfo_children():
            w.destroy()
        self.repo_buttons.clear()
        for name in names:
            btn = ctk.CTkButton(
                self.repo_scroll, text=name, anchor="w",
                fg_color="transparent", hover_color=C["hover"],
                text_color=C["text_sec"],
                font=ctk.CTkFont("Arial", 12),
                height=34, corner_radius=6,
                command=lambda r=name: self.on_repo_select(r)
            )
            btn.pack(fill="x", padx=4, pady=1)
            self.repo_buttons[name] = btn

    def _filter(self, _=None):
        q = self.ent_search.get().strip().lower()
        self._render_repos([n for n in self.repos_data if q in n.lower()])

    # ── REPO SEÇ ──────────────────────────────────────────────────────────────

    def on_repo_select(self, name):
        for btn in self.repo_buttons.values():
            btn.configure(fg_color="transparent", text_color=C["text_sec"])
        if name in self.repo_buttons:
            self.repo_buttons[name].configure(fg_color=C["selected"], text_color=C["text"])

        self.current_repo = r = self.repos_data[name]
        self.lbl_name.configure(text=name)

        parts = [f"github.com/{r.full_name}"]
        if r.language:   parts.append(r.language)
        if r.stargazers_count: parts.append(f"★ {r.stargazers_count}")
        self.lbl_meta.configure(text="  ·  ".join(parts))

        self.txt_desc.delete("1.0", "end")
        if r.description: self.txt_desc.insert("1.0", r.description)

        self.ent_topics.delete(0, "end")
        topics = r.get_topics()
        if topics: self.ent_topics.insert(0, ", ".join(topics))

        self.diff_card.grid_remove()
        self.btn_ai.configure(state="normal")
        self.btn_save.configure(state="normal")

    # ── AI ────────────────────────────────────────────────────────────────────

    def ask_ai_thread(self):
        self._set_status(f"{self.provider_var.get()} / {self.model_var.get()}...")
        self.btn_ai.configure(state="disabled")
        threading.Thread(target=self._ask_ai, daemon=True).start()

    def _ask_ai(self):
        try:
            key = self.config_data.get("api_key", "").strip()
            if not key: raise ValueError("Ayarlardan (⚙) API Key gir")

            readme = "No README."
            try:
                rf = self.current_repo.get_readme()
                readme = base64.b64decode(rf.content).decode("utf-8")
            except: pass

            lang   = self.config_data.get("language", "Türkçe")
            result = call_ai(self.provider_var.get(), key, self.model_var.get(),
                             build_prompt(self.current_repo.name, readme, lang))
            desc, topics = parse_ai(result)

            old_d = self.txt_desc.get("1.0", "end-1c").strip()
            old_t = self.ent_topics.get().strip()

            self.txt_desc.delete("1.0", "end")
            self.txt_desc.insert("end", desc)
            self.ent_topics.delete(0, "end")
            self.ent_topics.insert(0, topics)

            diff = []
            if old_d != desc:    diff += [f"− {old_d[:90]}", f"+ {desc[:90]}"]
            if old_t != topics:  diff += [f"− {old_t[:90]}", f"+ {topics[:90]}"]
            if diff:
                self.txt_diff.configure(state="normal")
                self.txt_diff.delete("1.0", "end")
                self.txt_diff.insert("end", "\n".join(diff))
                self.txt_diff.configure(state="disabled")
                self.diff_card.grid()

            self._set_status("Yanıt alındı ✓", C["green"])
        except Exception as e:
            self._set_status(f"Hata: {e}", C["red"])
            messagebox.showerror("AI Hatası", str(e))
        finally:
            self.btn_ai.configure(state="normal")

    # ── KAYDET ───────────────────────────────────────────────────────────────

    def _show_banner(self, msg, success=True):
        """İçerik alanında inline banner göster — başarı veya hata."""
        color = C["green"] if success else C["red"]
        icon  = "✓" if success else "✗"
        self.banner_icon.configure(text=icon, text_color=color)
        self.banner_msg.configure(text=msg, text_color=C["text"])
        self.save_banner.configure(border_color=color)
        self.save_banner.grid()
        # 5 saniye sonra otomatik kapat (başarı için)
        if success:
            self.after(5000, lambda: self.save_banner.grid_remove())

    def save_to_github(self):
        if not self.current_repo: return
        desc   = self.txt_desc.get("1.0", "end-1c").strip()
        topics = clean_topics(self.ent_topics.get())

        # Butonu "kaydediliyor" moduna al
        self.btn_save.configure(text="⏳  Kaydediliyor...", state="disabled")
        self._set_status("Kaydediliyor...")
        self.save_banner.grid_remove()

        def _do_save():
            try:
                self.current_repo.edit(description=desc)
                self.current_repo.replace_topics(topics)
                self.ent_topics.delete(0, "end")
                self.ent_topics.insert(0, ", ".join(topics))
                self.diff_card.grid_remove()
                self._set_status("Kaydedildi ✓", C["green"])
                self.btn_save.configure(text="💾  GitHub'a Kaydet", state="normal")
                self._show_banner(f"'{self.current_repo.name}' başarıyla GitHub'a kaydedildi.", success=True)
            except Exception as e:
                self._set_status(f"Kayıt hatası: {e}", C["red"])
                self.btn_save.configure(text="💾  GitHub'a Kaydet", state="normal")
                self._show_banner(f"Hata: {e}", success=False)

        threading.Thread(target=_do_save, daemon=True).start()

    # ── BULK ──────────────────────────────────────────────────────────────────

    def bulk_update_thread(self):
        if not self.repos_data: return
        if not messagebox.askyesno("Toplu Güncelleme",
            f"{len(self.repos_data)} repo AI ile güncellenip GitHub'a kaydedilecek.\nDevam edilsin mi?"): return
        for b in (self.btn_ai, self.btn_save, self.btn_bulk): b.configure(state="disabled")
        self.bulk_card.grid()
        self.progress.set(0)
        threading.Thread(target=self._bulk, daemon=True).start()

    def _bulk(self):
        key      = self.config_data.get("api_key", "").strip()
        provider = self.provider_var.get()
        model    = self.model_var.get()
        lang     = self.config_data.get("language", "Türkçe")
        repos    = list(self.repos_data.items())
        total    = len(repos)
        ok = fail = 0

        for i, (name, repo) in enumerate(repos):
            self.lbl_bulk.configure(text=f"İşleniyor: {name}  ({i+1} / {total})")
            self.progress.set((i+1) / total)
            try:
                readme = "No README."
                try:
                    rf = repo.get_readme()
                    readme = base64.b64decode(rf.content).decode("utf-8")
                except: pass
                result = call_ai(provider, key, model, build_prompt(name, readme, lang))
                desc, topics_raw = parse_ai(result)
                repo.edit(description=desc)
                repo.replace_topics(clean_topics(topics_raw))
                ok += 1
                time.sleep(0.8)
            except Exception as e:
                fail += 1
                print(f"[BULK] {name}: {e}")

        self.lbl_bulk.configure(text=f"Tamamlandı — {ok} başarılı, {fail} hatalı")
        self._set_status(f"Toplu güncelleme bitti: {ok}/{total}", C["green"])
        self.btn_bulk.configure(state="normal")
        if self.current_repo:
            self.btn_ai.configure(state="normal")
            self.btn_save.configure(state="normal")


if __name__ == "__main__":
    app = App()
    app.mainloop()