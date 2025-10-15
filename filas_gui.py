#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GUI de Modelos de Fila (Teoria das Filas) usando Tkinter

Modelos implementados:
  • M/M/1          (capacidade infinita)
  • M/M/c          (capacidade infinita, c servidores)
  • M/M/1/K        (capacidade finita K, 1 servidor) — com bloqueio
  • M/D/1          (capacidade infinita, serviço determinístico)

Novidades:
  • Cálculo de caudas: P(W>t) e P(Wq>t) (itens h e i).
  • Campo **W alvo** para inverter e encontrar **λ** que produz W desejado:
      - Exato para M/M/1: λ* = μ − 1/W*
      - Numérico (bisseção) para M/M/c
    (Útil p/ perguntas de “quando contratar um 2º servidor”.)

Entradas:
  λ (lambda)  — taxa de chegada (clientes por unidade de tempo) [opcional quando usar W alvo]
  μ (mu)      — taxa de serviço de UM servidor
  c           — nº de servidores (apenas para M/M/c)
  K           — capacidade total do sistema (apenas para M/M/1/K)
  t           — limiar para probabilidades P(W>t) e P(Wq>t)
  W alvo      — alvo para o tempo médio no sistema W (para inverter e achar λ*)

Saídas exibidas (dependem do modelo):
  ρ, P0, Pw, P(K), λ_eff, L, Lq, W, Wq, P(W>t), P(Wq>t)
  λ* para W alvo (se W alvo fornecido)
"""

import math
import tkinter as tk
from tkinter import ttk, messagebox

DECIMALS = 6  # casas decimais padrão para resultados


# ---------------------------- Utilidades matemáticas ----------------------------

def factorial(n: int) -> float:
    return math.factorial(n)


def safe_pow(a: float, n: int) -> float:
    return a ** n


# ----------------------- Fórmulas dos modelos de fila ---------------------------
def mm1(lambda_, mu):
    """
    M/M/1 (∞) — exige ρ < 1
    """
    if lambda_ <= 0 or mu <= 0:
        raise ValueError("λ e μ devem ser positivos.")
    rho = lambda_ / mu
    if rho >= 1:
        raise ValueError("M/M/1 requer ρ = λ/μ < 1 (sistema instável caso contrário).")

    P0 = 1 - rho
    L = rho / (1 - rho)
    Lq = (rho**2) / (1 - rho)
    W = 1 / (mu - lambda_)
    Wq = rho / (mu - lambda_)
    pn_examples = {n: P0 * (rho ** n) for n in range(11)}  # n = 0..10

    return {
        "rho": rho, "P0": P0,
        "L": L, "Lq": Lq, "W": W, "Wq": Wq,
        "lambda_eff": lambda_,
        "extras": {"Pn (n=0..10)": pn_examples}
    }


def mmc(lambda_, mu, c):
    """
    M/M/c (∞), c servidores — exige ρ = λ/(c μ) < 1
    """
    if lambda_ <= 0 or mu <= 0 or c <= 0:
        raise ValueError("λ, μ e c devem ser positivos (c inteiro ≥ 1).")
    if not float(c).is_integer():
        raise ValueError("c deve ser inteiro.")
    c = int(c)

    a = lambda_ / mu  # tráfego oferecido
    rho = a / c       # utilização por servidor
    if rho >= 1:
        raise ValueError("M/M/c requer ρ = λ/(c μ) < 1 (sistema instável caso contrário).")

    sum_terms = sum((a**n) / factorial(n) for n in range(c))
    last = (a**c) / factorial(c) * (1 / (1 - rho))
    P0 = 1 / (sum_terms + last)

    Pw = ((a**c) / factorial(c)) * (1 / (1 - rho)) * P0
    Lq = Pw * (rho / (1 - rho))
    Wq = Lq / lambda_
    W = Wq + 1 / mu
    L = lambda_ * W

    pn_examples = {}
    for n in range(11):
        if n < c:
            pn = (a**n) / factorial(n) * P0
        else:
            pn = (a**n) / (factorial(c) * (c ** (n - c))) * P0
        pn_examples[n] = pn

    return {
        "rho": rho, "P0": P0, "Pw": Pw,
        "L": L, "Lq": Lq, "W": W, "Wq": Wq,
        "lambda_eff": lambda_,
        "extras": {"Pn (n=0..10)": pn_examples}
    }


def mm1k(lambda_, mu, K):
    """
    M/M/1/K (capacidade finita, 1 servidor)
    """
    if lambda_ <= 0 or mu <= 0 or K <= 0:
        raise ValueError("λ, μ e K devem ser positivos (K inteiro ≥ 1).")
    if not float(K).is_integer():
        raise ValueError("K deve ser inteiro.")
    K = int(K)

    rho = lambda_ / mu
    if abs(rho - 1.0) < 1e-12:
        P0 = 1.0 / (K + 1)
        Pn = [P0 for _ in range(K + 1)]
    else:
        P0 = (1 - rho) / (1 - rho ** (K + 1))
        Pn = [P0 * (rho ** n) for n in range(K + 1)]

    PK = Pn[K]
    lambda_eff = lambda_ * (1 - PK)

    if abs(rho - 1.0) < 1e-12:
        L = K / 2.0
    else:
        L = (rho * (1 - (K + 1) * (rho ** K) + K * (rho ** (K + 1)))) / ((1 - rho) * (1 - rho ** (K + 1)))

    busy = 1 - P0
    Lq = L - busy
    W = L / lambda_eff if lambda_eff > 0 else float("inf")
    Wq = Lq / lambda_eff if lambda_eff > 0 else float("inf")

    return {
        "rho": rho, "P0": P0, "P(K)": PK,
        "lambda_eff": lambda_eff,
        "L": L, "Lq": Lq, "W": W, "Wq": Wq,
        "extras": {"Pn (0..K)": {n: Pn[n] for n in range(K + 1)}}
    }


def md1(lambda_, mu):
    """
    M/D/1 (∞): serviço determinístico — ρ < 1
    """
    if lambda_ <= 0 or mu <= 0:
        raise ValueError("λ e μ devem ser positivos.")
    rho = lambda_ / mu
    if rho >= 1:
        raise ValueError("M/D/1 requer ρ = λ/μ < 1 (sistema instável caso contrário).")

    Lq = (rho**2) / (2 * (1 - rho))
    Wq = Lq / lambda_
    W = Wq + 1 / mu
    L = lambda_ * W
    P0 = 1 - rho

    return {
        "rho": rho, "P0": P0,
        "L": L, "Lq": Lq, "W": W, "Wq": Wq,
        "lambda_eff": lambda_,
        "extras": {}
    }


# ---------------------- Caudas P(W>t) e P(Wq>t) por modelo ----------------------

def tails_mm1(lambda_, mu, t):
    """Caudas exatas para M/M/1: P(W>t) e P(Wq>t)."""
    if t < 0:
        return 1.0, 1.0
    rate = mu - lambda_
    if rate <= 0:
        raise ValueError("M/M/1 requer μ > λ para estado estacionário.")
    rho = lambda_ / mu
    pw_t = math.exp(-rate * t)
    pwq_t = rho * math.exp(-rate * t)
    return pw_t, pwq_t


def tails_mmc(lambda_, mu, c, Pw, t):
    """Caudas padrão para M/M/c:
       P(Wq>t) = Pw * exp(-(c μ - λ) t)
       P(W>t)  = (1 - Pw) * exp(-μ t) + Pw * P(S+Q>t)  (S~Exp(μ), Q~Exp(c μ - λ))
    """
    if t < 0:
        return 1.0, 1.0
    r_wait = c * mu - lambda_
    if r_wait <= 0:
        raise ValueError("M/M/c requer c μ > λ para estado estacionário.")
    pwq_t = Pw * math.exp(-r_wait * t)
    if abs(r_wait - mu) < 1e-12:
        sum_tail = math.exp(-mu * t) * (1 + mu * t)
    else:
        sum_tail = (r_wait * math.exp(-mu * t) - mu * math.exp(-r_wait * t)) / (r_wait - mu)
    pw_t = (1 - Pw) * math.exp(-mu * t) + Pw * sum_tail
    return pw_t, pwq_t


# ---------------------- Inversão: λ que atinge W alvo ---------------------------

def lambda_for_W_target_mm1(mu, W_target):
    """Para M/M/1: W = 1/(μ − λ)  =>  λ = μ − 1/W"""
    if W_target <= 0:
        return None
    lam = mu - 1.0 / W_target
    if lam <= 0 or lam >= mu:
        return None
    return lam


def lambda_for_W_target_mmc(mu, c, W_target, tol=1e-10, max_iter=200):
    """Para M/M/c: resolver numericamente λ tal que W(λ)=W_target com bisseção."""
    if W_target <= 0:
        return None
    c = int(c)
    # limites: λ_low ~ 0  => W ≈ 1/μ ; λ_high -> cμ-  => W -> ∞
    W_min = 1.0 / mu
    if W_target <= W_min:
        # já atinge com carga quase zero; tecnicamente λ≈0
        return 0.0

    low, high = 1e-12, c * mu * (1 - 1e-9)
    # verifique que W(low) < target
    try:
        W_low = mmc(low, mu, c)["W"]
    except Exception:
        W_low = W_min
    # busca bisseção
    lam = None
    for _ in range(max_iter):
        mid = 0.5 * (low + high)
        try:
            W_mid = mmc(mid, mu, c)["W"]
        except Exception:
            # instável, move limite
            high = mid
            continue
        if abs(W_mid - W_target) <= tol:
            lam = mid
            break
        if W_mid < W_target:
            low = mid
        else:
            high = mid
        lam = mid
    return lam



# ---------------------- Distribuição Pn e cauda P(N>n0) -------------------------

def pn_mmc(n, lambda_, mu, c, P0=None):
    """Probabilidade de N=n para M/M/c."""
    a = lambda_ / mu
    if P0 is None:
        # compute P0
        rho = (lambda_ / (c * mu))
        sum_terms = sum((a**k)/factorial(k) for k in range(c))
        last = (a**c)/factorial(c) * (1/(1 - rho))
        P0 = 1.0 / (sum_terms + last)
    if n < c:
        return (a**n)/factorial(n) * P0
    else:
        return (a**n)/(factorial(c) * (c**(n - c))) * P0


def tail_prob_mmc_gt(n0, lambda_, mu, c, P0=None):
    """P(N > n0) para M/M/c usando Pn exato.
    Fórmulas:
      Pn = (a^n / n!) P0,  n = 0..c-1
           (a^n / (c! c^{n-c})) P0,  n >= c
      com a = λ/μ e P0 padrão de M/M/c.
    """
    a = lambda_ / mu
    c = int(c)
    if P0 is None:
        rho = (lambda_ / (c * mu))
        sum_terms = sum((a**k)/factorial(k) for k in range(c))
        last = (a**c)/factorial(c) * (1/(1 - rho))
        P0 = 1.0 / (sum_terms + last)
    s = 0.0
    for n in range(n0 + 1):
        if n < c:
            pn = (a**n) / factorial(n) * P0
        else:
            pn = (a**n) / (factorial(c) * (c**(n - c))) * P0
        s += pn
    tail = 1.0 - s
    if tail < 0:
        tail = 0.0
    return tail


def tail_prob_mm1_gt(n0, rho):
    """P(N > n0) para M/M/1: cauda geométrica rho^{n0+1}."""
    if rho < 0 or rho >= 1:
        return None
    return rho ** (n0 + 1)


def tail_prob_mm1k_gt(n0, Pn_dict, K):
    """P(N > n0) para M/M/1/K: soma Pn de n=n0+1..K."""
    if n0 >= K:
        return 0.0
    s = 0.0
    for n in range(n0 + 1, K + 1):
        s += Pn_dict.get(n, 0.0)
    return s
# ----------------------------- GUI (Tkinter) ------------------------------------

class QueueGUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Modelos de Fila - Tkinter")
        self.geometry("1020x760")
        self.minsize(980, 720)

        self._build_style()
        self._build_widgets()

    def _build_style(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TFrame", padding=10)
        style.configure("TLabelframe.Label", font=("Segoe UI", 11, "bold"))
        style.configure("TLabel", font=("Segoe UI", 10))
        style.configure("TButton", font=("Segoe UI", 10, "bold"), padding=6)
        style.configure("TEntry", padding=4)
        style.configure("Header.TLabel", font=("Segoe UI", 14, "bold"))
        style.configure("Result.TLabel", font=("Consolas", 10))

    def _build_widgets(self):
        header = ttk.Label(self, text="Calculadora de Modelos de Fila (Teoria das Filas)", style="Header.TLabel")
        header.pack(pady=(10, 6))

        main = ttk.Frame(self)
        main.pack(fill="both", expand=True)

        left = ttk.Labelframe(main, text="Entradas")
        left.pack(side="left", fill="y")

        right = ttk.Labelframe(main, text="Resultados")
        right.pack(side="right", fill="both", expand=True)

        model_frame = ttk.Frame(left)
        model_frame.pack(fill="x", pady=(0, 8))

        ttk.Label(model_frame, text="Modelo:").pack(side="left")
        self.model_var = tk.StringVar(value="M/M/1 (∞)")
        self.model_cb = ttk.Combobox(model_frame, textvariable=self.model_var, state="readonly",
                                     values=["M/M/1 (∞)", "M/M/c (∞)", "M/M/1/K", "M/D/1 (∞)"])
        self.model_cb.pack(side="left", padx=(8, 0))
        self.model_cb.bind("<<ComboboxSelected>>", self._on_model_change)

        # Inputs (λ, μ, c, K, t, W*)
        self.lambda_var = tk.StringVar()
        self.mu_var = tk.StringVar()
        self.c_var = tk.StringVar()
        self.k_var = tk.StringVar()
        self.t_var = tk.StringVar()
        self.wtarget_var = tk.StringVar()
        self.n0_var = tk.StringVar()

        def add_row(parent, label, var):
            row = ttk.Frame(parent)
            row.pack(fill="x", pady=3)
            ttk.Label(row, text=label, width=22).pack(side="left")
            entry = ttk.Entry(row, textvariable=var, width=18)
            entry.pack(side="left")
            return entry

        self.e_lambda = add_row(left, "λ (chegada):", self.lambda_var)
        self.e_mu = add_row(left, "μ (serviço):", self.mu_var)
        self.e_c = add_row(left, "c (servidores):", self.c_var)
        self.e_k = add_row(left, "K (capacidade):", self.k_var)
        self.e_t = add_row(left, "t p/ P(W>t), Wq>t:", self.t_var)
        self.e_wtarget = add_row(left, "W alvo (inverter λ):", self.wtarget_var)
        self.e_n0 = add_row(left, "n0 p/ P(N>n0):", self.n0_var)

        # Defaults
        self.lambda_var.set("10")
        self.mu_var.set("12")
        self.c_var.set("2")
        self.k_var.set("10")
        self.t_var.set("1")
        self.wtarget_var.set("")
        self.n0_var.set("")

        btns = ttk.Frame(left)
        btns.pack(fill="x", pady=(8, 0))

        ttk.Button(btns, text="Calcular", command=self.calculate).pack(side="left")
        ttk.Button(btns, text="Limpar", command=self.clear).pack(side="left", padx=(8, 0))
        ttk.Button(btns, text="Exemplos", command=self.fill_example).pack(side="left", padx=(8, 0))

        note = ttk.Label(
            left,
            text=(
                "Obs.: Use unidades coerentes p/ λ e μ (ex.: por hora). 't' e 'W alvo' usam a MESMA unidade de tempo.\n"
                "• Se quiser só inverter, pode deixar λ vazio e informar μ e o W alvo."
            ),
            wraplength=320, justify="left"
        )
        note.pack(fill="x", pady=(12, 0))

        self.result = tk.Text(right, font=("Consolas", 10), wrap="word")
        self.result.pack(fill="both", expand=True, padx=6, pady=6)

        self._on_model_change()
        self._render_hint()

    def _render_hint(self):
        hint = (
            "Dica rápida:\n"
            "  • M/M/1  e M/M/c exigem ρ < 1.\n"
            "  • M/M/1/K permite ρ ≥ 1 (há bloqueio).\n"
            "  • M/D/1: Lq = ρ²/(2(1−ρ)).\n"
            "  • 't' calcula P(W>t) e P(Wq>t). 'W alvo' inverte λ em M/M/1 e M/M/c.\n"
            "Clique em 'Exemplos' para preencher valores típicos."
        )
        self.result.delete("1.0", "end")
        self.result.insert("end", hint)

    def _on_model_change(self, event=None):
        model = self.model_var.get()
        self.e_c.configure(state="normal" if "M/M/c" in model else "disabled")
        self.e_k.configure(state="normal" if "M/M/1/K" in model else "disabled")

    def clear(self):
        self.lambda_var.set("")
        self.mu_var.set("")
        self.c_var.set("")
        self.k_var.set("")
        self.t_var.set("")
        self.wtarget_var.set("")
        self.n0_var.set("")
        self._render_hint()

    
    def fill_example(self):
        model = self.model_var.get()
        if model == "M/M/1 (∞)":
            self.lambda_var.set("10")
            self.mu_var.set("12")
            self.t_var.set("1")
            self.wtarget_var.set("")
            self.n0_var.set("")
        elif model == "M/M/c (∞)":
            self.lambda_var.set("18")
            self.mu_var.set("10")
            self.c_var.set("2")
            self.t_var.set("1")
            self.wtarget_var.set("")
            self.n0_var.set("5")
        elif model == "M/M/1/K":
            self.lambda_var.set("12")
            self.mu_var.set("10")
            self.k_var.set("8")
            self.t_var.set("1")
            self.wtarget_var.set("")
            self.n0_var.set("")
        elif model == "M/D/1 (∞)":
            self.lambda_var.set("8")
            self.mu_var.set("12")
            self.t_var.set("1")
            self.wtarget_var.set("")
            self.n0_var.set("")


    def _read_float_optional(self, varname, value_str, positive=True, allow_zero=False):
        s = (value_str or "").strip()
        if s == "":
            return None
        try:
            val = float(s.replace(",", "."))
        except Exception:
            raise ValueError(f"'{varname}' deve ser numérico.")
        if not allow_zero and positive and val <= 0:
            raise ValueError(f"'{varname}' deve ser > 0.")
        if allow_zero and val < 0:
            raise ValueError(f"'{varname}' deve ser ≥ 0.")
        return val
    def _read_int_optional(self, varname, value_str, min_value=None):
        s = (value_str or "").strip()
        if s == "":
            return None
        try:
            val = int(float(s.replace(",", ".")))
        except Exception:
            raise ValueError(f"'{varname}' deve ser um inteiro.")
        if min_value is not None and val < min_value:
            raise ValueError(f"'{varname}' deve ser ≥ {min_value}.")
        return val


    def calculate(self):
        model = self.model_var.get()
        try:
            lambda_opt = self._read_float_optional("λ", self.lambda_var.get())
            mu = self._read_float_optional("μ", self.mu_var.get())
            if mu is None:
                raise ValueError("Informe μ (taxa de serviço).")

            t = self._read_float_optional("t", self.t_var.get(), positive=True, allow_zero=True)
            wtarget = self._read_float_optional("W alvo", self.wtarget_var.get(), positive=True, allow_zero=False)
            n0 = self._read_int_optional("n0", self.n0_var.get(), min_value=0)

            res = {}
            # Métricas padrão (se λ fornecido)
            if lambda_opt is not None:
                lam = lambda_opt
                if model == "M/M/c (∞)":
                    c = self._read_float_optional("c", self.c_var.get())
                    if c is None:
                        raise ValueError("Informe c (nº de servidores).")
                    res = mmc(lam, mu, c)
                    if t is not None:
                        try:
                            pw_t, pwq_t = tails_mmc(lam, mu, int(c), res["Pw"], t)
                            res["P(W>t)"] = pw_t
                            res["P(Wq>t)"] = pwq_t
                        except Exception:
                            res["P(W>t)"] = None
                            res["P(Wq>t)"] = None
                elif model == "M/M/1/K":
                    K = self._read_float_optional("K", self.k_var.get())
                    if K is None:
                        raise ValueError("Informe K (capacidade).")
                    res = mm1k(lam, mu, K)
                    res["P(W>t)"] = None if t is not None else None
                    res["P(Wq>t)"] = None if t is not None else None
                    if n0 is not None:
                        pn_all = res.get("extras", {}).get("Pn (0..K)", {})
                        res["P(N>n0)"] = tail_prob_mm1k_gt(n0, pn_all, int(K))
                        res["P(N=n0)"] = pn_all.get(int(n0), None)
                elif model == "M/D/1 (∞)":
                    res = md1(lam, mu)
                    res["P(W>t)"] = None
                    res["P(Wq>t)"] = None
                    if n0 is not None:
                        res["P(N>n0)"] = None
                        res["P(N=n0)"] = None
                else:
                    res = mm1(lam, mu)
                    if t is not None:
                        pw_t, pwq_t = tails_mm1(lam, mu, t)
                        res["P(W>t)"] = pw_t
                        res["P(Wq>t)"] = pwq_t
                res["t"] = t
                if n0 is not None:
                    rho = res.get("rho")
                    res["P(N>n0)"] = tail_prob_mm1_gt(n0, rho)
                    res["P(N=n0)"] = (1 - rho) * (rho ** n0) if rho is not None else None

            # Inversão: λ para W alvo (não depende de λ informado)
            if wtarget is not None:
                if "M/M/1" in model:
                    lam_star = lambda_for_W_target_mm1(mu, wtarget)
                elif "M/M/c" in model:
                    c = self._read_float_optional("c", self.c_var.get())
                    if c is None:
                        raise ValueError("Para inverter em M/M/c, informe c (nº de servidores).")
                    lam_star = lambda_for_W_target_mmc(mu, int(c), wtarget)
                else:
                    lam_star = None  # não implementado p/ M/M/1/K e M/D/1
                res["W_target"] = wtarget
                res["lambda_for_W_target"] = lam_star
                if 'P(N>n0)' not in res and n0 is not None:
                    res['P(N>n0)'] = None

        except Exception as e:
            messagebox.showerror("Erro de entrada", str(e))
            return

        self._render_results(model, res)

    def _fmt(self, x):
        if x is None:
            return "—"
        if isinstance(x, (float, int)):
            if math.isinf(x):
                return "∞"
            return f"{x:.{DECIMALS}f}"
        return str(x)

    def _render_results(self, model, res: dict):
        self.result.delete("1.0", "end")

        # Cabeçalho
        self.result.insert("end", f"Modelo: {model}\n")
        self.result.insert("end", "-" * 60 + "\n")

        # Linha principal de métricas
        keys_order = [
            "rho", "P0", "Pw", "P(K)", "lambda_eff",
            "L", "Lq", "W", "Wq",
            "t", "P(W>t)", "P(Wq>t)",
            "W_target", "lambda_for_W_target", "n0", "P(N=n0)", "P(N>n0)"
        ]
        for k in keys_order:
            if k in res:
                label = k
                if k == "t":
                    label = "t (limiar)"
                if k == "W_target":
                    label = "W alvo"
                if k == "lambda_for_W_target":
                    label = "λ p/ W alvo"
                if k == "n0":
                    label = "n0 (sist.)"
                if k == "P(N=n0)":
                    label = "P(N=n0)"
                self.result.insert("end", f"{label:>16}: {self._fmt(res[k])}\n")

        # Extras (Pn etc.)
        extras = res.get("extras", {})
        if extras:
            self.result.insert("end", "-" * 60 + "\n")
            for name, payload in extras.items():
                self.result.insert("end", f"{name}:\n")
                if isinstance(payload, dict):
                    lines = []
                    for n, p in payload.items():
                        lines.append(f"  P[{n}] = {self._fmt(p)}")
                    self.result.insert("end", "\n".join(lines) + "\n")
                else:
                    self.result.insert("end", f"  {payload}\n")

        # Notas
        self.result.insert("end", "-" * 60 + "\n")
        self.result.insert("end", "Notas:\n")
        if model == "M/M/c (∞)":
            self.result.insert("end", "  • Pw é a prob. de esperar (Erlang C).\n")
            self.result.insert("end", "  • Caudas: P(Wq>t)=Pw·e^{-(cμ−λ)t}; P(W>t) mistura de exponenciais.\n")
            self.result.insert("end", "  • Inversão λ para W alvo: resolução numérica (bisseção).\n")
            self.result.insert("end", "  • Cauda de contagem: P(N>n0) = 1 − ∑_{n=0}^{n0} Pn.\n")
        if model == "M/M/1 (∞)":
            self.result.insert("end", "  • Caudas exatas: P(W>t)=e^{-(μ−λ)t}, P(Wq>t)=ρ·e^{-(μ−λ)t}.\n")
            self.result.insert("end", "  • Inversão λ para W alvo: λ = μ − 1/W.\n")
            self.result.insert("end", "  • Cauda de contagem (geométrica): P(N>n0)=ρ^{n0+1}.\n")
        if model == "M/M/1/K":
            self.result.insert("end", "  • λ_eff = λ · (1 − P[K]) considera bloqueio; W, Wq via Little.\n")
            self.result.insert("end", "  • Caudas e inversão não exibidas por padrão.\n")
            self.result.insert("end", "  • P(N>n0) obtido somando Pn de n>n0 até K.\n")
        if model == "M/D/1 (∞)":
            self.result.insert("end", "  • Caudas e inversão não exibidas por padrão (serviço determinístico).\n")
        self.result.insert("end", "  • Resultados assumem estado estacionário.\n")


if __name__ == "__main__":
    app = QueueGUI()
    app.mainloop()
