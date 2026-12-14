# -*- coding: utf-8 -*-
"""
IPTV CHECKER PRO - version fiabilisée - Pydroid 3 / Kivy
Vérifie jusqu'à trois comptes Xtream ou liens M3U indépendants.
Dépendances : pip install requests
Kivy doit être installé dans Pydroid 3.

Note : exp_date, active_cons et max_connections sont affichés uniquement
lorsque le serveur Xtream les communique. Une M3U brute ne fournit pas
nécessairement ces informations.
"""
import threading
from datetime import datetime
from urllib.parse import urlparse, parse_qs, urlencode

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from kivy.app import App
from kivy.clock import Clock
from kivy.core.clipboard import Clipboard
from kivy.metrics import dp
from kivy.utils import get_color_from_hex
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.scrollview import ScrollView
from kivy.graphics import Color, RoundedRectangle

# Palette claire et élégante : fond perle, cartes pastel, champs lumineux
BG = "#F3F6FC"
PANEL = "#FFFFFF"
PANEL_COLORS = ("#F0E5FF",)  # lavande claire
PANEL2 = "#FFFFFF"
GOLD = "#F4B942"
WHITE = "#24324A"
MUTED = "#52627A"
GREEN = "#168B62"
RED = "#E34D70"
BLUE = "#2585D8"
ORANGE = "#E88932"
PURPLE = "#8652C7"
CYAN = "#168FA5"


def rgba(value):
    return get_color_from_hex(value)


def create_http_session():
    """Session HTTP avec reprises limitées pour les erreurs temporaires."""
    retry = Retry(
        total=2,
        connect=2,
        read=1,
        status=2,
        backoff_factor=1.0,
        status_forcelist=(500, 502, 503, 504),
        allowed_methods=frozenset(("GET",)),
        raise_on_status=False,
        respect_retry_after_header=False,
    )
    adapter = HTTPAdapter(max_retries=retry, pool_connections=4, pool_maxsize=4)
    session = requests.Session()
    session.mount("http://", adapter)
    session.mount("https://", adapter)
    session.headers.update({"User-Agent": "IPTV-Checker-Pro/2.1"})
    return session


class AccountCard(BoxLayout):
    def __init__(self, app, index, **kwargs):
        super().__init__(orientation="vertical", padding=dp(12),
                         spacing=dp(6), size_hint_y=None, **kwargs)
        self.bind(minimum_height=self.setter("height"))
        self.app = app
        self.index = index
        with self.canvas.before:
            Color(*rgba(PANEL_COLORS[(index - 1) % len(PANEL_COLORS)]))
            self.bg_rect = RoundedRectangle(pos=self.pos, size=self.size,
                                             radius=[dp(16)])
        self.bind(pos=self._update_bg, size=self._update_bg)

        self.add_widget(Label(
            text=f"[b][color=F4B942]ABONNEMENT {index}[/color][/b]",
            markup=True, font_size="16sp", size_hint_y=None, height=dp(28),
            halign="left"
        ))

        self.host = self.field("🌐 SERVEUR / URL", "http://serveur:8080",
                               copy_color=CYAN)
        self.username = self.field("👤 USERNAME", "Username",
                                   copy_color=PURPLE)
        self.password = self.field("🔐 PASSWORD", "Password", password=True,
                                   copy_color=ORANGE)

        self.add_widget(Label(
            text="[b][color=F4B942]🔗 LIEN M3U[/color][/b]",
            markup=True, font_size="12sp", size_hint_y=None, height=dp(23),
            halign="left"
        ))
        m3u_row = BoxLayout(size_hint_y=None, height=dp(78), spacing=dp(6))
        self.m3u = TextInput(
            hint_text="Collez le lien M3U complet ici", multiline=True,
            background_normal="", background_active="",
            background_color=rgba("#FFFFFF"), foreground_color=rgba("#26354D"),
            cursor_color=rgba(BLUE), hint_text_color=rgba("#91A0B5"),
            font_size="12sp", padding=[dp(8), dp(8)]
        )
        m3u_row.add_widget(self.m3u)
        tools = BoxLayout(orientation="vertical", size_hint_x=.29, spacing=dp(5))
        paste = self.make_button("📥 COLLER", BLUE, WHITE, "11sp")
        paste.bind(on_release=lambda *_: self.app.paste_field(self))
        copy = self.make_button("📋 COPIER", PANEL2, WHITE, "11sp")
        copy.bind(on_release=lambda *_: self.app.copy_field(self))
        tools.add_widget(paste)
        tools.add_widget(copy)
        m3u_row.add_widget(tools)
        self.add_widget(m3u_row)

        # Résultats agrandis pour rester lisibles sur les écrans Android.
        self.status = Label(text="EN ATTENTE", color=rgba(MUTED), bold=True,
                            font_size="25sp", size_hint_y=None, height=dp(44))
        self.expiry = Label(text="Expiration : —", color=rgba("#514078"), bold=True,
                            font_size="17sp", size_hint_y=None, height=dp(38),
                            halign="center", valign="middle")
        self.remaining = Label(text="Durée restante : —", color=rgba("#3478A8"),
                               bold=True, font_size="16sp", size_hint_y=None,
                               height=dp(36), halign="center", valign="middle")
        self.connections = Label(text="Connexions actives : — / —",
                                 color=rgba("#147A70"), bold=True,
                                 font_size="17sp", size_hint_y=None, height=dp(38),
                                 halign="center", valign="middle")
        for widget in (self.status, self.expiry, self.remaining,
                       self.connections):
            self.add_widget(widget)

    def _update_bg(self, *_):
        self.bg_rect.pos = self.pos
        self.bg_rect.size = self.size

    def field(self, caption, hint, password=False, copy_color=BLUE):
        self.add_widget(Label(text=caption, color=rgba(MUTED), bold=True,
                              font_size="12sp", halign="left",
                              size_hint_y=None, height=dp(21)))
        row = BoxLayout(size_hint_y=None, height=dp(43), spacing=dp(5))
        item = TextInput(
            hint_text=hint, multiline=False, password=password,
            size_hint_x=1, size_hint_y=None, height=dp(43),
            padding=[dp(9), dp(9)],
            background_normal="", background_active="",
            background_color=rgba("#FFFFFF"), foreground_color=rgba("#26354D"),
            cursor_color=rgba(BLUE), hint_text_color=rgba("#91A0B5"),
            font_size="13sp"
        )
        row.add_widget(item)
        paste = self.make_button("📥", BLUE, WHITE, "16sp")
        paste.size_hint_x = None
        paste.width = dp(43)
        paste.bind(on_release=lambda *_: self.app.paste_value(item, self.index, caption))
        copy = self.make_button("📋", copy_color, "#07101F", "16sp")
        copy.size_hint_x = None
        copy.width = dp(43)
        copy.bind(on_release=lambda *_: self.app.copy_value(item, self.index, caption))
        row.add_widget(paste)
        row.add_widget(copy)
        self.add_widget(row)
        return item

    @staticmethod
    def make_button(text, bg, fg, font_size="12sp"):
        return Button(text=text, bold=True, font_size=font_size,
                      background_normal="", background_color=rgba(bg),
                      color=rgba(fg))


class CheckerApp(App):
    def build(self):
        self.title = "IPTV CHECKER PRO - 1 ABONNEMENT"
        self.running = False
        self.cards = []
        self.http = create_http_session()

        root = BoxLayout(orientation="vertical", padding=[dp(11), dp(9)],
                         spacing=dp(8))
        with root.canvas.before:
            Color(*rgba(BG))
            self.bg_rect = RoundedRectangle(pos=root.pos, size=root.size)
        root.bind(pos=lambda w, p: setattr(self.bg_rect, "pos", p),
                  size=lambda w, s: setattr(self.bg_rect, "size", s))

        header = BoxLayout(orientation="vertical", size_hint_y=None,
                           height=dp(62), spacing=dp(1))
        header.add_widget(Label(
            text="[b]IPTV CHECKER [color=2585D8]PRO[/color][/b]",
            markup=True, font_size="23sp", color=rgba(WHITE)
        ))
        header.add_widget(Label(
            text="VÉRIFICATION D’UN ABONNEMENT",
            font_size="9sp", color=rgba(MUTED)
        ))
        root.add_widget(header)

        scroll = ScrollView(do_scroll_x=False, bar_width=dp(3))
        content = BoxLayout(orientation="vertical", spacing=dp(10),
                            size_hint_y=None, padding=[0, 0, 0, dp(8)])
        content.bind(minimum_height=content.setter("height"))

        card = AccountCard(self, 1)
        self.cards.append(card)
        content.add_widget(card)

        actions = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(7))
        self.check_btn = Button(text="✓  VÉRIFIER L’ABONNEMENT", bold=True,
                                background_normal="", background_color=rgba("#A8E6CF"),
                                color=rgba("#174B3A"), font_size="13sp")
        self.check_btn.bind(on_release=self.check_all)
        clear_btn = Button(text="EFFACER", size_hint_x=.32, bold=True,
                           background_normal="", background_color=rgba(PANEL2),
                           color=rgba(WHITE), font_size="12sp")
        clear_btn.bind(on_release=self.clear_all)
        actions.add_widget(self.check_btn)
        actions.add_widget(clear_btn)
        content.add_widget(actions)

        self.message = Label(text="Saisissez les informations de vos abonnements.",
                             color=rgba(MUTED), font_size="11sp",
                             size_hint_y=None, height=dp(32))
        content.add_widget(self.message)

        self.copy_report_btn = Button(
            text="📋 COPIER LE RAPPORT",
            size_hint_y=None, height=dp(44), bold=True,
            background_normal="", background_color=rgba("#DCCBFA"),
            color=rgba("#49306F"), disabled=True
        )
        self.copy_report_btn.bind(on_release=self.copy_report)
        content.add_widget(self.copy_report_btn)

        content.add_widget(Label(
            text="Les informations affichées dépendent des données retournées par le serveur.",
            color=rgba("#64748B"), font_size="9sp",
            size_hint_y=None, height=dp(24)
        ))
        scroll.add_widget(content)
        root.add_widget(scroll)
        return root

    def set_message(self, text, color=MUTED):
        self.message.text = text
        self.message.color = rgba(color)

    def paste_value(self, widget, index, caption):
        try:
            value = Clipboard.paste()
            if value is None:
                value = ""
            widget.text = value.strip()
            self.set_message(f"{caption} collé — abonnement {index}.", GREEN)
        except Exception:
            self.set_message("Impossible de lire le presse-papiers.", RED)

    def copy_value(self, widget, index, caption):
        value = widget.text.strip()
        if not value:
            self.set_message(f"Champ {caption} vide — abonnement {index}.", ORANGE)
            return
        try:
            Clipboard.copy(value)
            self.set_message(f"{caption} copié — abonnement {index}.", GREEN)
        except Exception:
            self.set_message("Impossible de copier dans le presse-papiers.", RED)

    def paste_field(self, card):
        try:
            card.m3u.text = Clipboard.paste().strip()
            self.set_message(f"Lien M3U collé dans l'abonnement {card.index}.", GREEN)
        except Exception:
            self.set_message("Impossible de lire le presse-papiers.", RED)

    def copy_field(self, card):
        value = card.m3u.text.strip()
        if not value:
            self.set_message(f"Aucun lien M3U à copier pour l'abonnement {card.index}.", ORANGE)
            return
        Clipboard.copy(value)
        self.set_message(f"Lien M3U de l'abonnement {card.index} copié.", GREEN)

    @staticmethod
    def parse_m3u(url):
        parsed = urlparse(url)
        params = parse_qs(parsed.query)
        host = f"{parsed.scheme}://{parsed.netloc}" if parsed.netloc else ""
        user = (params.get("username") or params.get("user") or [""])[0]
        password = (params.get("password") or params.get("pass") or [""])[0]
        return host.rstrip("/"), user, password

    def check_all(self, *_):
        if self.running:
            return
        jobs = []
        for card in self.cards:
            host = card.host.text.strip().rstrip("/")
            username = card.username.text.strip()
            password = card.password.text.strip()
            m3u = card.m3u.text.strip()

            if m3u and not m3u.startswith(("http://", "https://")):
                self.set_message(f"Abonnement {card.index} : URL M3U invalide.", RED)
                return
            if not (host and username and password) and m3u:
                mh, mu, mp = self.parse_m3u(m3u)
                host, username, password = host or mh, username or mu, password or mp
                if host and username and password:
                    card.host.text = host
                    card.username.text = username
                    card.password.text = password

            if host and username and password:
                if not host.startswith(("http://", "https://")):
                    host = "http://" + host
                    card.host.text = host
                if not urlparse(host).netloc:
                    self.set_message(f"Abonnement {card.index} : serveur invalide.", RED)
                    return
                jobs.append((card, host, username, password, m3u, "XTREAM"))
            elif m3u:
                jobs.append((card, "", "", "", m3u, "M3U"))
            elif username or password or host:
                self.set_message(f"Abonnement {card.index} : identifiants incomplets.", ORANGE)
                return

        if not jobs:
            self.set_message("Saisissez au moins un compte ou un lien M3U.", ORANGE)
            return

        self.running = True
        self.check_btn.disabled = True
        self.check_btn.text = "VÉRIFICATION..."
        self.copy_report_btn.disabled = True
        self.set_message(f"Vérification de {len(jobs)} abonnement(s)...", GOLD)
        for card, *_ in jobs:
            card.status.text = "TEST EN COURS..."
            card.status.color = rgba(GOLD)
        self.results = {}
        for job in jobs:
            threading.Thread(target=self.check_one, args=job, daemon=True).start()

    def check_one(self, card, host, username, password, m3u, mode):
        started = datetime.now()
        try:
            if mode == "XTREAM":
                response = self.http.get(
                    host + "/player_api.php",
                    params={"username": username, "password": password},
                    timeout=(10, 30)
                )
                elapsed = (datetime.now() - started).total_seconds()
                if response.status_code == 504:
                    raise ValueError(
                        "HTTP 504 : passerelle du serveur en délai dépassé. "
                        "Deux nouvelles tentatives ont été effectuées ; réessayez plus tard."
                    )
                if response.status_code == 429:
                    raise ValueError(
                        "HTTP 429 : trop de requêtes. Attendez avant de réessayer."
                    )
                if response.status_code != 200:
                    raise ValueError(f"HTTP {response.status_code}")
                try:
                    data = response.json()
                except ValueError:
                    raise ValueError("Réponse serveur invalide : JSON non reconnu.")
                finally:
                    response.close()
                if not isinstance(data, dict) or "user_info" not in data:
                    raise ValueError("Réponse Xtream inattendue")
                user = data.get("user_info") or {}
                server = data.get("server_info") or {}
                result = self.format_xtream(user, server, elapsed, username)
                # Génère automatiquement le lien M3U à partir des identifiants Xtream.
                m3u_params = urlencode({
                    "username": username,
                    "password": password,
                    "type": "m3u_plus",
                    "output": "ts",
                })
                result["generated_m3u"] = f"{host}/get.php?{m3u_params}"
            else:
                response = self.http.get(
                    m3u, timeout=(10, 35), stream=True
                )
                elapsed = (datetime.now() - started).total_seconds()
                if response.status_code == 504:
                    response.close()
                    raise ValueError(
                        "HTTP 504 : le serveur M3U ou sa passerelle ne répond pas à temps. "
                        "Deux nouvelles tentatives ont été effectuées ; réessayez plus tard."
                    )
                if response.status_code == 429:
                    response.close()
                    raise ValueError(
                        "HTTP 429 : trop de requêtes. Attendez avant de réessayer."
                    )
                if response.status_code != 200:
                    code = response.status_code
                    response.close()
                    raise ValueError(f"HTTP {code}")
                sample = ""
                total = 0
                try:
                    for chunk in response.iter_content(chunk_size=8192):
                        if chunk:
                            sample += chunk.decode("utf-8", errors="ignore")
                            total += len(chunk)
                            if total >= 250000:
                                break
                finally:
                    response.close()
                if "#EXTM3U" not in sample and "#EXTINF" not in sample:
                    raise ValueError("Le contenu reçu n'est pas une playlist M3U valide")
                result = {
                    "status": "ONLINE - M3U ACCESSIBLE", "color": GREEN,
                    "expiry": "Non communiquée par M3U brute", "expiry_color": ORANGE,
                    "remaining": "Durée restante : inconnue",
                    "connections": "Connexions : non fournies par M3U",
                    "details": f"Serveur : {urlparse(m3u).netloc}\\nUsername : —",
                    "report": f"Abonnement {card.index}\nM3U accessible\nExpiration : non communiquée\nConnexions : inconnues\nEntrées détectées : {sample.count('#EXTINF')}"
                }
            Clock.schedule_once(lambda dt, c=card, r=result: self.render_card(c, r), 0)
        except requests.exceptions.Timeout:
            self.deliver_error(
                card,
                "Délai de connexion ou de lecture dépassé. Le serveur peut être lent ou indisponible."
            )
        except requests.exceptions.ConnectionError:
            self.deliver_error(card, "Connexion impossible : vérifiez le réseau ou le lien.")
        except Exception as exc:
            self.deliver_error(card, str(exc))

    def format_xtream(self, user, server, elapsed, requested_username):
        status = str(user.get("status") or "Inconnu")
        status_lower = status.lower()
        auth = user.get("auth")
        if auth is not None and str(auth) == "0":
            status_lower = "unauthorized"

        exp_raw = user.get("exp_date")
        try:
            exp_num = int(exp_raw) if exp_raw not in (None, "", "null") else 0
        except (TypeError, ValueError):
            exp_num = 0

        expiry = "Illimitée ou non renseignée"
        remaining = "Durée restante : inconnue"
        expiry_color = WHITE
        now = int(datetime.now().timestamp())
        if exp_num > 0:
            expiry_dt = datetime.fromtimestamp(exp_num)
            expiry = expiry_dt.strftime("%d-%m-%Y %H:%M")
            delta = expiry_dt - datetime.now()
            if delta.total_seconds() > 0:
                remaining = f"Durée restante : {delta.days} jour(s), {delta.seconds // 3600} h"
            else:
                remaining = "Durée restante : abonnement expiré"
                expiry_color = RED

        if status_lower in ("active", "enabled") and (exp_num == 0 or exp_num > now):
            main_status, main_color = "ACTIF", GREEN
        elif status_lower in ("expired", "disabled", "banned", "unauthorized") or (exp_num > 0 and exp_num <= now):
            main_status, main_color = "EXPIRÉ / INACTIF", RED
        else:
            main_status, main_color = status.upper(), ORANGE

        active = user.get("active_cons", "—")
        maximum = user.get("max_connections", "—")
        server_name = server.get("url") or server.get("server_protocol") or "—"
        username = user.get("username") or requested_username
        return {
            "status": main_status, "color": main_color,
            "expiry": "Expiration : " + expiry, "expiry_color": expiry_color,
            "remaining": remaining,
            "connections": f"Connexions actives : {active} / {maximum}",
            "details": f"Serveur : {server_name}\\nUsername : {username}",
            "report": (
                f"Statut : {main_status}\nExpiration : {expiry}\n{remaining}\n"
                f"Connexions actives : {active}\nConnexions max. : {maximum}\n"
                f"Serveur : {server_name}\nUsername : {username}\n"
                f"Temps de réponse : {elapsed:.2f} s"
            )
        }

    def render_card(self, card, result):
        card.status.text = result["status"]
        card.status.color = rgba(result["color"])
        card.expiry.text = result["expiry"]
        card.expiry.color = rgba(result["expiry_color"])
        card.remaining.text = result["remaining"]
        card.connections.text = result["connections"]
        if result.get("generated_m3u"):
            card.m3u.text = result["generated_m3u"]
        self.results[card.index] = result["report"]
        self.finish_if_ready()

    def deliver_error(self, card, message):
        result = {
            "status": "ERREUR / OFFLINE", "color": RED,
            "expiry": "Expiration : indisponible", "expiry_color": RED,
            "remaining": "Durée restante : —",
            "connections": "Connexions : indisponibles",
            "details": message,
            "report": f"Abonnement {card.index}\nErreur : {message}"
        }
        Clock.schedule_once(lambda dt, c=card, r=result: self.render_card(c, r), 0)

    def finish_if_ready(self):
        expected = sum(1 for c in self.cards if c.status.text == "TEST EN COURS...")
        if expected == 0:
            self.running = False
            self.check_btn.disabled = False
            self.check_btn.text = "✓  VÉRIFIER L’ABONNEMENT"
            self.copy_report_btn.disabled = not bool(self.results)
            self.set_message("Vérification terminée.", GREEN)

    def clear_all(self, *_):
        if self.running:
            self.set_message("Attendez la fin des vérifications.", ORANGE)
            return
        for card in self.cards:
            card.host.text = ""
            card.username.text = ""
            card.password.text = ""
            card.m3u.text = ""
            card.status.text = "EN ATTENTE"
            card.status.color = rgba(MUTED)
            card.expiry.text = "Expiration : —"
            card.expiry.color = rgba(WHITE)
            card.remaining.text = "Durée restante : —"
            card.connections.text = "Connexions : — / —"
        self.results = {}
        self.copy_report_btn.disabled = True
        self.set_message("Champs et résultats effacés.", MUTED)

    def copy_report(self, *_):
        if getattr(self, "results", None):
            report = "\n\n".join(
                f"ABONNEMENT {i}\n{self.results[i]}"
                for i in sorted(self.results)
            )
            Clipboard.copy("IPTV CHECKER PRO\n\n" + report)
            self.set_message("Rapport des abonnements copié.", GREEN)


if __name__ == "__main__":
    CheckerApp().run()
