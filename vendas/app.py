from datetime import datetime
from pathlib import Path
import matplotlib.patches as patches
import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

try:
    import plotly.express as px
    HAS_PLOTLY = True
except ImportError:
    HAS_PLOTLY = False

APP_NOME = "Marcenaria Virtus Mobile"

st.set_page_config(
    page_title=f"{APP_NOME} — Gestão, Plano de Corte & Orçamento",
    page_icon="🪵",
    layout="wide",
)

BASE_DIR = Path(__file__).resolve().parent
VENDAS_DIR = BASE_DIR if BASE_DIR.name == "vendas" else BASE_DIR / "vendas"
VENDAS_DIR.mkdir(exist_ok=True)

CSV_CLIENTES = VENDAS_DIR / "clientes_marcenaria_virtus_mobile.csv"
CSV_PRECOS = VENDAS_DIR / "tabela_precos_materiais.csv"
CSV_ORCAMENTOS = VENDAS_DIR / "orcamentos_mvm.csv"
CSV_FECHAMENTO = VENDAS_DIR / "fechamento_mensal_mvm.csv"

ZONAS_FRETE = {
    "Zona A — ABC / Rudge Ramos": {"frete_base": 180.0, "margem_min": 0.30},
    "Zona B — São Paulo (Capital)": {"frete_base": 420.0, "margem_min": 0.32},
    "Zona C — Litoral": {"frete_base": 850.0, "margem_min": 0.35},
    "Zona D — Interior (até 2h)": {"frete_base": 1200.0, "margem_min": 0.38},
}


def obter_credenciais():
    try:
        usuario = st.secrets["MVM_USUARIO"]
        senha = st.secrets["MVM_SENHA"]
        return str(usuario), str(senha)
    except Exception:
        return None, None


def tela_login() -> bool:
    if st.session_state.get("autenticado_mvm", False):
        return True

    login_usuario, login_senha = obter_credenciais()

    _, col_centro, _ = st.columns([1, 1.3, 1])
    with col_centro:
        st.title(f"🔒 {APP_NOME}")
        st.caption("Acesso restrito — faça login para abrir o sistema.")

        if not login_usuario or not login_senha:
            st.error("Credenciais não configuradas. Adicione MVM_USUARIO e MVM_SENHA em Settings → Secrets no Streamlit Cloud (ou em .streamlit/secrets.toml local).")
            return False

        with st.form("form_login_mvm"):
            usuario = st.text_input("Usuário", placeholder="Seu usuário")
            senha = st.text_input("Senha", type="password")
            entrar = st.form_submit_button("Entrar", type="primary", use_container_width=True)
            if entrar:
                if usuario.strip() == login_usuario and senha == login_senha:
                    st.session_state["autenticado_mvm"] = True
                    st.session_state["usuario_logado"] = login_usuario
                    st.rerun()
                else:
                    st.error("Usuário ou senha inválidos.")
    return False


if not tela_login():
    st.stop()


def carregar_clientes() -> pd.DataFrame:
    colunas = [
        "id_cliente", "data_cadastro", "nome", "whatsapp", "email",
        "perfil", "zona_frete", "municipio", "bairro", "interesse",
        "status", "observacao",
    ]
    if CSV_CLIENTES.exists():
        return pd.read_csv(CSV_CLIENTES, encoding="utf-8-sig")
    df = pd.DataFrame(columns=colunas)
    df.to_csv(CSV_CLIENTES, index=False, encoding="utf-8-sig")
    return df


def salvar_cliente(novo: dict) -> None:
    df = carregar_clientes()
    novo["id_cliente"] = f"MVM-{len(df) + 1:04d}"
    df = pd.concat([df, pd.DataFrame([novo])], ignore_index=True)
    df.to_csv(CSV_CLIENTES, index=False, encoding="utf-8-sig")


def carregar_precos() -> pd.DataFrame:
    if CSV_PRECOS.exists():
        return pd.read_csv(CSV_PRECOS, encoding="utf-8-sig")

    padrao = pd.DataFrame([
        {"categoria": "Chapa MDF", "item": "MDF Branco TX 6mm (1 Face - Fundo)", "espessura_mm": 6, "acabamento": "1 Face", "unidade": "Chapa", "preco_unitario": 129.90},
        {"categoria": "Chapa MDF", "item": "MDF Branco TX 6mm (2 Faces)", "espessura_mm": 6, "acabamento": "2 Faces", "unidade": "Chapa", "preco_unitario": 149.90},
        {"categoria": "Chapa MDF", "item": "MDF Branco TX 15mm (1 Face)", "espessura_mm": 15, "acabamento": "1 Face", "unidade": "Chapa", "preco_unitario": 179.90},
        {"categoria": "Chapa MDF", "item": "MDF Branco TX 15mm (2 Faces)", "espessura_mm": 15, "acabamento": "2 Faces", "unidade": "Chapa", "preco_unitario": 199.90},
        {"categoria": "Chapa MDF", "item": "MDF Ultra Resistente à Umidade 15mm (2 Faces)", "espessura_mm": 15, "acabamento": "2 Faces", "unidade": "Chapa", "preco_unitario": 289.90},
        {"categoria": "Chapa MDF", "item": "MDF Cinza / Grafite 15mm (2 Faces)", "espessura_mm": 15, "acabamento": "2 Faces", "unidade": "Chapa", "preco_unitario": 269.90},
        {"categoria": "Chapa MDF", "item": "MDF Preto TX 15mm (2 Faces)", "espessura_mm": 15, "acabamento": "2 Faces", "unidade": "Chapa", "preco_unitario": 299.90},
        {"categoria": "Chapa MDF", "item": "MDF Madeirado Carvalho / Freijó 15mm (2 Faces)", "espessura_mm": 15, "acabamento": "2 Faces", "unidade": "Chapa", "preco_unitario": 349.90},
        {"categoria": "Chapa MDF", "item": "MDF Branco TX 18mm (1 Face)", "espessura_mm": 18, "acabamento": "1 Face", "unidade": "Chapa", "preco_unitario": 219.90},
        {"categoria": "Chapa MDF", "item": "MDF Branco TX 18mm (2 Faces)", "espessura_mm": 18, "acabamento": "2 Faces", "unidade": "Chapa", "preco_unitario": 249.90},
        {"categoria": "Chapa MDF", "item": "MDF Preto TX 18mm (2 Faces)", "espessura_mm": 18, "acabamento": "2 Faces", "unidade": "Chapa", "preco_unitario": 349.90},
        {"categoria": "Chapa MDF", "item": "MDF Madeirado Carvalho / Freijó 18mm (2 Faces)", "espessura_mm": 18, "acabamento": "2 Faces", "unidade": "Chapa", "preco_unitario": 399.90},
        {"categoria": "Chapa MDF", "item": "MDF Branco TX 25mm (1 Face)", "espessura_mm": 25, "acabamento": "1 Face", "unidade": "Chapa", "preco_unitario": 349.90},
        {"categoria": "Chapa MDF", "item": "MDF Branco TX 25mm (2 Faces)", "espessura_mm": 25, "acabamento": "2 Faces", "unidade": "Chapa", "preco_unitario": 389.90},
        {"categoria": "Chapa MDF", "item": "MDF Madeirado / Unicolor 25mm (2 Faces)", "espessura_mm": 25, "acabamento": "2 Faces", "unidade": "Chapa", "preco_unitario": 469.90},
        {"categoria": "Cola & Químicos", "item": "Cola Granulada Hotmelt Coladeira Leo Branca (2,5kg)", "espessura_mm": 0, "acabamento": "-", "unidade": "Pacote 2,5kg", "preco_unitario": 74.90},
        {"categoria": "Cola & Químicos", "item": "Cola Granulada Hotmelt Coladeira Incolor (2,5kg)", "espessura_mm": 0, "acabamento": "-", "unidade": "Pacote 2,5kg", "preco_unitario": 79.90},
        {"categoria": "Cola & Químicos", "item": "Cola Branca PVA Extra Leo (750g)", "espessura_mm": 0, "acabamento": "-", "unidade": "Frasco 750g", "preco_unitario": 35.90},
        {"categoria": "Cola & Químicos", "item": "Cola de Contato Leo (2,8kg)", "espessura_mm": 0, "acabamento": "-", "unidade": "Galão 2,8kg", "preco_unitario": 99.90},
        {"categoria": "Cola & Químicos", "item": "Cola Instantânea + Ativador (Kit)", "espessura_mm": 0, "acabamento": "-", "unidade": "Kit", "preco_unitario": 34.90},
        {"categoria": "Cola & Químicos", "item": "Thinner / Solvente Limpeza Borda (Lata 900ml)", "espessura_mm": 0, "acabamento": "-", "unidade": "Lata 900ml", "preco_unitario": 24.90},
        {"categoria": "Cola & Químicos", "item": "Silicone Acético / PU Vedação (Tubete)", "espessura_mm": 0, "acabamento": "-", "unidade": "Unidade", "preco_unitario": 22.90},
        {"categoria": "Fita de Borda", "item": "Fita de Borda PVC Branco TX 22mm (Rolo 20m)", "espessura_mm": 0, "acabamento": "-", "unidade": "Rolo 20m", "preco_unitario": 22.90},
        {"categoria": "Fita de Borda", "item": "Fita de Borda PVC Branco TX 35mm (Rolo 20m)", "espessura_mm": 0, "acabamento": "-", "unidade": "Rolo 20m", "preco_unitario": 36.90},
        {"categoria": "Fita de Borda", "item": "Fita de Borda PVC Madeirada 22mm (Rolo 20m)", "espessura_mm": 0, "acabamento": "-", "unidade": "Rolo 20m", "preco_unitario": 32.90},
        {"categoria": "Ferragem", "item": "Dobradiça 35mm Reta c/ Amortecedor TN (Pct 10 un.)", "espessura_mm": 0, "acabamento": "-", "unidade": "Pacote 10 un.", "preco_unitario": 41.90},
        {"categoria": "Ferragem", "item": "Dobradiça 35mm Curva c/ Amortecedor TN (Pct 10 un.)", "espessura_mm": 0, "acabamento": "-", "unidade": "Pacote 10 un.", "preco_unitario": 41.90},
        {"categoria": "Ferragem", "item": "Corrediça Telescópica Larga 450mm 35kg Leo (Par)", "espessura_mm": 0, "acabamento": "-", "unidade": "Par", "preco_unitario": 16.90},
        {"categoria": "Ferragem", "item": "Corrediça Telescópica 450mm c/ Amortecedor TN (Par)", "espessura_mm": 0, "acabamento": "-", "unidade": "Par", "preco_unitario": 28.90},
        {"categoria": "Ferragem", "item": "Pistão a Gás 80N / 100N Força Normal", "espessura_mm": 0, "acabamento": "-", "unidade": "Unidade", "preco_unitario": 14.90},
        {"categoria": "Parafusos & Fixação", "item": "Parafuso Chipboard 3,5x14mm (Caixa 500 un.)", "espessura_mm": 0, "acabamento": "-", "unidade": "Caixa 500 un.", "preco_unitario": 14.90},
        {"categoria": "Parafusos & Fixação", "item": "Parafuso Chipboard 3,5x25mm Jomarca (Caixa 500 un.)", "espessura_mm": 0, "acabamento": "-", "unidade": "Caixa 500 un.", "preco_unitario": 16.90},
        {"categoria": "Parafusos & Fixação", "item": "Parafuso Chipboard 4,0x40mm Montagem (Caixa 500 un.)", "espessura_mm": 0, "acabamento": "-", "unidade": "Caixa 500 un.", "preco_unitario": 32.90},
        {"categoria": "Parafusos & Fixação", "item": "Chapinha / Cantoneira L Reforçada 2 Furos (Caixa 100 un.)", "espessura_mm": 0, "acabamento": "-", "unidade": "Caixa 100 un.", "preco_unitario": 24.90},
        {"categoria": "Parafusos & Fixação", "item": "Dispositivo Girofix / Minifix Tambor + Pino (Pct 50 conj.)", "espessura_mm": 0, "acabamento": "-", "unidade": "Pacote 50 conj.", "preco_unitario": 34.90},
        {"categoria": "Parafusos & Fixação", "item": "Cavilha Madeira 8x30mm (Pacote 200 un.)", "espessura_mm": 0, "acabamento": "-", "unidade": "Pacote 200 un.", "preco_unitario": 12.90},
        {"categoria": "Parafusos & Fixação", "item": "Tapa Furo Adesivo 13mm Branco TX (Cartela)", "espessura_mm": 0, "acabamento": "-", "unidade": "Cartela", "preco_unitario": 4.90},
        {"categoria": "Acessórios", "item": "Tubo Cabideiro Oblongo Cromado (Barra 3m)", "espessura_mm": 0, "acabamento": "-", "unidade": "Barra 3m", "preco_unitario": 29.90},
        {"categoria": "Acessórios", "item": "Pé Nivelador Regulável 100mm (Jogo 4 un.)", "espessura_mm": 0, "acabamento": "-", "unidade": "Jogo 4 un.", "preco_unitario": 14.90},
        {"categoria": "Acessórios", "item": "Perfil Puxador Alumínio Anodizado (Barra 3m)", "espessura_mm": 0, "acabamento": "-", "unidade": "Barra 3m", "preco_unitario": 54.90},
    ])
    padrao.to_csv(CSV_PRECOS, index=False, encoding="utf-8-sig")
    return padrao


def atualizar_preco_item(nome_item: str, novo_preco: float) -> None:
    df = carregar_precos()
    mask = df["item"] == nome_item
    if mask.any():
        df.loc[mask, "preco_unitario"] = float(novo_preco)
        df.to_csv(CSV_PRECOS, index=False, encoding="utf-8-sig")


def salvar_orcamento_csv(registro: dict) -> pd.DataFrame:
    df = pd.read_csv(CSV_ORCAMENTOS, encoding="utf-8-sig") if CSV_ORCAMENTOS.exists() else pd.DataFrame()
    df = pd.concat([df, pd.DataFrame([registro])], ignore_index=True)
    df.to_csv(CSV_ORCAMENTOS, index=False, encoding="utf-8-sig")
    return df


def formatar_orcamento_txt(registro: dict, itens: list[dict]) -> str:
    linhas = [
        f"=== {APP_NOME} — ORÇAMENTO ===",
        f"Data: {registro['data']}",
        f"Cliente/Projeto: {registro['cliente']}",
        f"Zona / Logística: {registro['zona_frete']}",
        "",
        "--- ITENS (MATERIAIS & FERRAGENS) ---",
    ]
    for it in itens:
        sub = float(it.get("qtd", 0)) * float(it.get("valor_unitario", 0))
        linhas.append(f"- {it.get('item', '')} | Qtd: {it.get('qtd', 0)} | Unit: R$ {float(it.get('valor_unitario', 0)):.2f} | Sub: R$ {sub:.2f}")
    linhas.extend([
        "",
        "--- RESUMO FINANCEIRO ---",
        f"Materiais + Ferragens: R$ {registro['custo_materiais_ferragens']:.2f}",
        f"Mão de Obra / Montagem: R$ {registro['mao_de_obra']:.2f}",
        f"Frete / Logística: R$ {registro['frete']:.2f}",
        f"Custo Total: R$ {registro['custo_total']:.2f}",
        f"Preço Final Cliente: R$ {registro['preco_venda']:.2f}",
        f"Lucro Estimado: R$ {registro['lucro_estimado']:.2f}",
    ])
    return "\n".join(linhas)


def otimizar_plano_corte(pecas: list[dict], chapa_l: int, chapa_w: int, serra: int, permitir_giro: bool):
    expandidas = []
    for p in pecas:
        for i in range(int(p["qtd"])):
            l, w = int(p["comprimento_mm"]), int(p["largura_mm"])
            if permitir_giro and w > l:
                l, w = w, l
            expandidas.append({"nome": f"{p['nome']} #{i+1}", "l": l, "w": w})
    expandidas.sort(key=lambda x: (x["w"], x["l"]), reverse=True)
    chapas = []
    for item in expandidas:
        colocado = False
        for chapa in chapas:
            for shelf in chapa["shelves"]:
                opcoes = [(item["l"], item["w"])] + ([(item["w"], item["l"])] if permitir_giro and item["l"] != item["w"] else [])
                for pl, pw in opcoes:
                    if shelf["x_cursor"] + pl <= chapa_l and pw <= shelf["altura"]:
                        chapa["pecas"].append({"nome": item["nome"], "x": shelf["x_cursor"], "y": shelf["y"], "l": pl, "w": pw})
                        shelf["x_cursor"] += pl + serra
                        colocado = True
                        break
                if colocado:
                    break
            if colocado:
                break
            y_novo = chapa["y_cursor"]
            opcoes = [(item["l"], item["w"])] + ([(item["w"], item["l"])] if permitir_giro and item["l"] != item["w"] else [])
            for pl, pw in opcoes:
                if pl <= chapa_l and y_novo + pw <= chapa_w:
                    chapa["shelves"].append({"y": y_novo, "altura": pw, "x_cursor": pl + serra})
                    chapa["pecas"].append({"nome": item["nome"], "x": 0, "y": y_novo, "l": pl, "w": pw})
                    chapa["y_cursor"] = y_novo + pw + serra
                    colocado = True
                    break
            if colocado:
                break
        if not colocado:
            pl, pw = item["l"], item["w"]
            if permitir_giro and (pl > chapa_l or pw > chapa_w) and pw <= chapa_l and pl <= chapa_w:
                pl, pw = pw, pl
            chapas.append({
                "shelves": [{"y": 0, "altura": pw, "x_cursor": pl + serra}],
                "y_cursor": pw + serra,
                "pecas": [{"nome": item["nome"], "x": 0, "y": 0, "l": pl, "w": pw}],
            })
    return chapas


def desenhar_chapa(chapa: dict, idx: int, chapa_l: int, chapa_w: int):
    fig, ax = plt.subplots(figsize=(9, 5.5))
    ax.add_patch(patches.Rectangle((0, 0), chapa_l, chapa_w, linewidth=2, edgecolor="#1F2937", facecolor="#F3F4F6"))
    cores = ["#3B82F6", "#10B981", "#F59E0B", "#8B5CF6", "#EC4899", "#06B6D4"]
    area_usada = 0
    for i, p in enumerate(chapa["pecas"]):
        cor = cores[i % len(cores)]
        ax.add_patch(patches.Rectangle((p["x"], p["y"]), p["l"], p["w"], linewidth=1, edgecolor="#FFFFFF", facecolor=cor, alpha=0.85))
        ax.text(p["x"] + p["l"] / 2, p["y"] + p["w"] / 2, f"{p['nome']}\n{p['l']}×{p['w']}", ha="center", va="center", color="white", fontsize=8, weight="bold")
        area_usada += p["l"] * p["w"]
    aprov = (area_usada / (chapa_l * chapa_w)) * 100
    ax.set_xlim(0, chapa_l)
    ax.set_ylim(0, chapa_w)
    ax.set_title(f"Chapa #{idx+1} — {chapa_l}×{chapa_w} mm | Aproveitamento: {aprov:.1f}%", fontsize=11, weight="bold")
    ax.set_xlabel("Comprimento (mm)")
    ax.set_ylabel("Largura (mm)")
    ax.set_aspect("equal")
    plt.tight_layout()
    return fig, aprov


def montar_dashboard_html(receitas: float, despesas: float, lucro: float, margem_real: float, df_mes: pd.DataFrame) -> str:
    tabela_html = df_mes.to_html(index=False, border=1)
    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<title>{APP_NOME} — Fechamento Mensal</title>
<style>
  body {{ font-family: Arial, sans-serif; margin: 24px; color: #111827; }}
  .grid {{ display: flex; gap: 16px; flex-wrap: wrap; margin-bottom: 20px; }}
  .card {{ border: 1px solid #D1D5DB; border-radius: 8px; padding: 14px 18px; min-width: 180px; }}
  .label {{ font-size: 12px; color: #4B5563; }}
  .val {{ font-size: 24px; font-weight: 700; margin-top: 4px; }}
  table {{ border-collapse: collapse; width: 100%; font-size: 13px; }}
  th, td {{ padding: 6px 10px; border: 1px solid #E5E7EB; text-align: left; }}
  th {{ background: #1F2937; color: #FFFFFF; }}
</style>
</head>
<body>
  <h1>{APP_NOME} — Fechamento Mensal</h1>
  <p>Gerado em {datetime.now().strftime("%d/%m/%Y %H:%M")}</p>
  <div class="grid">
    <div class="card"><div class="label">Receitas</div><div class="val">R$ {receitas:,.2f}</div></div>
    <div class="card"><div class="label">Despesas</div><div class="val">R$ {despesas:,.2f}</div></div>
    <div class="card"><div class="label">Lucro / Prejuízo</div><div class="val">R$ {lucro:,.2f}</div></div>
    <div class="card"><div class="label">Margem Líquida</div><div class="val">{margem_real:.1f}%</div></div>
  </div>
  {tabela_html}
</body>
</html>"""


with st.sidebar:
    st.markdown(f"**Usuário:** `{st.session_state.get('usuario_logado', '')}`")
    st.caption(f"Pasta local: `{VENDAS_DIR}`")
    if st.button("🔒 Sair / Bloquear", use_container_width=True):
        st.session_state["autenticado_mvm"] = False
        st.rerun()

st.title(f"🪵 {APP_NOME} — Gestão, Plano de Corte & Orçamento")
st.caption("Base Rudge Ramos (SBC) • Catálogo Leo Madeiras • CSV local + Exportação pro PC")

aba_cad, aba_corte, aba_mat, aba_lucro, aba_mes = st.tabs([
    "1. Clientes (CSV)",
    "2. Plano de Corte",
    "3. Materiais & Ferragens (Leo)",
    "4. Orçamento Final",
    "5. Fechamento Mensal & Dashboard",
])

with aba_cad:
    st.subheader(f"Cadastro de Cliente → `{CSV_CLIENTES.name}`")
    with st.form("form_cliente", clear_on_submit=True):
        c1, c2, c3 = st.columns(3)
        nome = c1.text_input("Nome completo *")
        whatsapp = c2.text_input("WhatsApp (com DDD) *")
        email = c3.text_input("E-mail")
        c4, c5, c6 = st.columns(3)
        perfil = c4.selectbox("Perfil", ["Cliente Final (Chaves/Reforma)", "Arquiteto / Designer", "Construtora / Corretor"])
        zona = c5.selectbox("Zona de Frete", list(ZONAS_FRETE.keys()))
        municipio = c6.text_input("Município", value="São Bernardo do Campo")
        c7, c8, c9 = st.columns(3)
        bairro = c7.text_input("Bairro", value="Rudge Ramos")
        interesse = c8.selectbox("Interesse", ["Cozinha Planejada", "Guarda-roupa / Closet", "Banheiro / Gabinete", "Apartamento Completo", "Móvel Pronto"])
        status = c9.selectbox("Status", ["Pendente", "Orçamento Enviado", "Visita Agendada", "Fechou", "Perdido"])
        observacao = st.text_area("Observações")
        if st.form_submit_button("💾 Salvar Cliente no CSV", type="primary"):
            if not nome.strip() or not whatsapp.strip():
                st.error("Preencha Nome e WhatsApp.")
            else:
                salvar_cliente({
                    "data_cadastro": datetime.now().strftime("%Y-%m-%d %H:%M"),
                    "nome": nome.strip(), "whatsapp": whatsapp.strip(), "email": email.strip(),
                    "perfil": perfil, "zona_frete": zona, "municipio": municipio.strip(),
                    "bairro": bairro.strip(), "interesse": interesse, "status": status,
                    "observacao": observacao.strip(),
                })
                st.success(f"Cliente **{nome}** salvo no disco local e pronto para baixar!")
    df_cli = carregar_clientes()
    st.metric("Total de Clientes", len(df_cli))
    st.dataframe(df_cli, use_container_width=True, hide_index=True)

    d1, d2 = st.columns(2)
    d1.download_button(
        "⬇️ Baixar Clientes (.csv) para o PC",
        data=df_cli.to_csv(index=False, encoding="utf-8-sig"),
        file_name=CSV_CLIENTES.name,
        mime="text/csv",
        use_container_width=True,
    )
    d2.download_button(
        "📄 Baixar Clientes Bloco de Notas (.txt)",
        data=df_cli.to_csv(index=False, sep=";", encoding="utf-8-sig"),
        file_name="clientes_marcenaria_virtus_mobile.txt",
        mime="text/plain",
        use_container_width=True,
    )

with aba_corte:
    st.subheader("Plano de Corte — Escolha a Chapa (6, 15, 18, 25 mm • 1 ou 2 Faces)")
    df_precos = carregar_precos()
    chapas_cat = df_precos[df_precos["categoria"] == "Chapa MDF"].copy()

    c1, c2, c3, c4 = st.columns(4)
    chapa_l = int(c1.number_input("Comprimento da Placa (mm)", min_value=500, max_value=4000, value=2750, step=10))
    chapa_w = int(c2.number_input("Largura da Placa (mm)", min_value=500, max_value=3000, value=1840, step=10))
    espessura = c3.selectbox("Espessura (mm)", [6, 15, 18, 25], index=1)
    serra = int(c4.number_input("Perda de Serra (mm)", min_value=0, max_value=10, value=3))

    opcoes_esp = chapas_cat[chapas_cat["espessura_mm"] == espessura]
    if opcoes_esp.empty:
        opcoes_esp = chapas_cat

    acab_opcoes = ["Todas"] + sorted(opcoes_esp["acabamento"].dropna().unique().tolist())
    c_a, c_b, c_c, c_d = st.columns([1, 2.5, 1.3, 1.2])
    acab_sel = c_a.selectbox("Faces", acab_opcoes)
    opcoes_filtradas = opcoes_esp if acab_sel == "Todas" else opcoes_esp[opcoes_esp["acabamento"] == acab_sel]
    if opcoes_filtradas.empty:
        opcoes_filtradas = opcoes_esp

    chapa_escolhida = c_b.selectbox("Chapa / Cor (Leo Madeiras)", opcoes_filtradas["item"].tolist())
    preco_base_chapa = float(opcoes_filtradas[opcoes_filtradas["item"] == chapa_escolhida].iloc[0]["preco_unitario"])
    preco_chapa = float(c_c.number_input("Editar Preço da Chapa (R$)", min_value=0.0, value=preco_base_chapa, step=5.0, key=f"preco_{chapa_escolhida}"))
    if c_d.button("💾 Salvar Preço", use_container_width=True):
        atualizar_preco_item(chapa_escolhida, preco_chapa)
        st.success("Preço da chapa atualizado no CSV!")
        st.rerun()

    permitir_giro = st.checkbox("Permitir girar peça 90° (desmarque se houver veio direcional)", value=True)

    if "pecas_corte" not in st.session_state:
        st.session_state.pecas_corte = [
            {"nome": "Lateral Armário", "comprimento_mm": 700, "largura_mm": 550, "qtd": 4},
            {"nome": "Base / Topo", "comprimento_mm": 800, "largura_mm": 550, "qtd": 2},
            {"nome": "Porta", "comprimento_mm": 695, "largura_mm": 395, "qtd": 4},
        ]
    df_pecas = st.data_editor(pd.DataFrame(st.session_state.pecas_corte), num_rows="dynamic", use_container_width=True, key="editor_pecas")

    if st.button("🚀 Calcular Placas & Puxar para o Orçamento", type="primary"):
        pecas_validas = [r for r in df_pecas.to_dict("records") if r.get("comprimento_mm") and r.get("largura_mm") and r.get("qtd")]
        chapas = otimizar_plano_corte(pecas_validas, chapa_l, chapa_w, serra, permitir_giro)
        qtd_chapas = len(chapas)
        custo_chapas = qtd_chapas * preco_chapa

        st.session_state["ultimo_plano_corte"] = {
            "categoria": "Chapa MDF",
            "item": f"{chapa_escolhida} ({chapa_l}×{chapa_w}mm)",
            "unidade": "Chapa",
            "qtd": qtd_chapas,
            "valor_unitario": preco_chapa,
            "origem": "plano_corte",
        }

        if "itens_orcamento" not in st.session_state:
            st.session_state.itens_orcamento = []
        st.session_state.itens_orcamento = [
            it for it in st.session_state.itens_orcamento if it.get("origem") != "plano_corte"
        ]
        st.session_state.itens_orcamento.insert(0, st.session_state["ultimo_plano_corte"])

        m1, m2, m3 = st.columns(3)
        m1.metric("Placas Necessárias", f"{qtd_chapas}")
        m2.metric("Valor Unitário Usado", f"R$ {preco_chapa:,.2f}")
        m3.metric("Subtotal Chapas (No Orçamento)", f"R$ {custo_chapas:,.2f}")
        st.success("Plano de corte puxado para o orçamento! Agora vá na aba **3. Materiais & Ferragens** para incluir só as ferragens.")

        for idx, ch in enumerate(chapas):
            fig, _ = desenhar_chapa(ch, idx, chapa_l, chapa_w)
            st.pyplot(fig)
            plt.close(fig)

with aba_mat:
    st.subheader("Materiais & Ferragens do Orçamento")
    df_p = carregar_precos()

    if "itens_orcamento" not in st.session_state:
        st.session_state.itens_orcamento = []

    if "ultimo_plano_corte" in st.session_state:
        pc = st.session_state["ultimo_plano_corte"]
        st.info(f"Plano de corte ativo: **{pc['item']}** — **{pc['qtd']} chapa(s)** (R$ {pc['qtd'] * pc['valor_unitario']:,.2f})")

    col_f1, col_f2, col_f3, col_f4 = st.columns([2, 3, 1, 1])
    cats = ["Todas"] + sorted(df_p["categoria"].dropna().unique().tolist())
    cat_sel = col_f1.selectbox("Categoria", cats)
    df_filtrado = df_p if cat_sel == "Todas" else df_p[df_p["categoria"] == cat_sel]

    item_sel = col_f2.selectbox("Selecionar Material / Ferragem (Leo Madeiras)", df_filtrado["item"].tolist())
    row_sel = df_filtrado[df_filtrado["item"] == item_sel].iloc[0]
    qtd_add = col_f3.number_input("Qtd", min_value=1, value=1, step=1)
    col_f4.metric("Preço Catálogo", f"R$ {float(row_sel['preco_unitario']):,.2f}")

    b1, b2 = st.columns(2)
    if b1.button("➕ Adicionar ao Orçamento", type="primary", use_container_width=True):
        st.session_state.itens_orcamento.append({
            "categoria": row_sel["categoria"],
            "item": row_sel["item"],
            "unidade": row_sel["unidade"],
            "qtd": int(qtd_add),
            "valor_unitario": float(row_sel["preco_unitario"]),
            "origem": "manual",
        })
        st.rerun()
    if b2.button("🧹 Limpar Lista do Orçamento", use_container_width=True):
        st.session_state.itens_orcamento = []
        st.rerun()

    if st.session_state.itens_orcamento:
        df_itens = st.data_editor(
            pd.DataFrame(st.session_state.itens_orcamento),
            num_rows="dynamic",
            use_container_width=True,
            key="editor_itens_orc",
        )
        df_itens["subtotal"] = (
            pd.to_numeric(df_itens["qtd"], errors="coerce").fillna(0)
            * pd.to_numeric(df_itens["valor_unitario"], errors="coerce").fillna(0)
        )
        total_materiais = float(df_itens["subtotal"].sum())
        st.session_state["total_materiais_orc"] = total_materiais
        st.metric("💰 Total de Materiais + Ferragens (Enviado p/ Orçamento Final)", f"R$ {total_materiais:,.2f}")
    else:
        st.session_state["total_materiais_orc"] = 0.0
        st.info("Puxe as chapas do Plano de Corte ou adicione ferragens acima.")

    with st.expander("📋 Tabela Completa Leo Madeiras (Edite preços de chapas e ferragens)"):
        edit_cat = st.data_editor(df_p, num_rows="dynamic", use_container_width=True, key="editor_catalogo_leo")
        if st.button("💾 Salvar Tabela de Preços"):
            edit_cat.to_csv(CSV_PRECOS, index=False, encoding="utf-8-sig")
            st.success("Tabela salva!")

with aba_lucro:
    st.subheader("Orçamento Final — Material do Plano + Ferragens + Montagem & Frete")
    cliente_orc = st.text_input("Nome do Cliente / Projeto", value="Orçamento Cliente")
    zona_sel = st.selectbox("Zona de Frete / Logística (saindo de Rudge Ramos)", list(ZONAS_FRETE.keys()))
    info_zona = ZONAS_FRETE[zona_sel]

    custo_mat_auto = float(st.session_state.get("total_materiais_orc", 0.0))

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Material + Ferragem (Auto)", f"R$ {custo_mat_auto:,.2f}")
    mao_obra = col2.number_input("Mão de Obra / Montagem (R$)", min_value=0.0, value=900.0, step=50.0)
    frete = col3.number_input("Frete / Logística (R$)", min_value=0.0, value=float(info_zona["frete_base"]), step=20.0)
    preco_venda_manual = col4.number_input("Preço Cobrado ao Cliente (R$) (0 = sugerido)", min_value=0.0, value=0.0, step=100.0)

    margem = st.slider("Margem Alvo (%)", 0, 60, int(info_zona["margem_min"] * 100))
    custo_total = custo_mat_auto + mao_obra + frete
    preco_sugerido = custo_total / (1 - margem / 100) if (custo_total > 0 and margem < 100) else custo_total
    preco_final = preco_venda_manual if preco_venda_manual > 0 else preco_sugerido
    lucro_liq = preco_final - custo_total
    margem_real = (lucro_liq / preco_final * 100) if preco_final > 0 else 0.0

    st.divider()
    r1, r2 = st.columns(2)
    r1.metric("Custo Total (Mat. + Montagem + Frete)", f"R$ {custo_total:,.2f}")
    r2.metric("Preço Sugerido (Margem Alvo)", f"R$ {preco_sugerido:,.2f}")

    if lucro_liq > 0:
        cor_bg, cor_borda, cor_txt, tag = "#DCFCE7", "#16A34A", "#14532D", "LUCRO ESTIMADO (SAUDÁVEL)"
    elif lucro_liq < 0:
        cor_bg, cor_borda, cor_txt, tag = "#FEE2E2", "#DC2626", "#7F1D1D", "PREJUÍZO / PERDENDO DINHEIRO"
    else:
        cor_bg, cor_borda, cor_txt, tag = "#FEF9C3", "#CA8A04", "#713F12", "EMPATE (ZERO A ZERO)"

    st.markdown(
        f"""
        <div style="background:{cor_bg};border-left:6px solid {cor_borda};padding:16px 20px;border-radius:8px;color:{cor_txt};">
            <div style="font-size:13px;font-weight:700;letter-spacing:0.5px;">{tag}</div>
            <div style="font-size:32px;font-weight:800;margin-top:4px;">R$ {lucro_liq:,.2f}</div>
            <div style="font-size:14px;margin-top:2px;">Preço Final: R$ {preco_final:,.2f} • Margem Real: {margem_real:.1f}%</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.button("💾 Salvar Orçamento", type="primary"):
        registro_orc = {
            "data": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "cliente": cliente_orc,
            "zona_frete": zona_sel,
            "custo_materiais_ferragens": round(custo_mat_auto, 2),
            "mao_de_obra": round(mao_obra, 2),
            "frete": round(frete, 2),
            "custo_total": round(custo_total, 2),
            "margem_alvo_pct": margem,
            "preco_venda": round(preco_final, 2),
            "lucro_estimado": round(lucro_liq, 2),
        }
        df_orc = salvar_orcamento_csv(registro_orc)
        st.session_state["ultimo_orcamento_reg"] = registro_orc
        st.session_state["ultimo_orcamento_itens"] = list(st.session_state.get("itens_orcamento", []))
        st.success(f"Orçamento salvo em `{CSV_ORCAMENTOS.name}`! Baixe abaixo para guardar no PC.")
        st.dataframe(df_orc.tail(5), use_container_width=True, hide_index=True)

    if "ultimo_orcamento_reg" in st.session_state:
        reg_salvo = st.session_state["ultimo_orcamento_reg"]
        itens_salvos = st.session_state.get("ultimo_orcamento_itens", [])
        slug = "".join(ch if ch.isalnum() else "_" for ch in str(reg_salvo["cliente"])).strip("_").lower() or "cliente"
        ts = datetime.now().strftime("%Y%m%d_%H%M")
        df_unico = pd.DataFrame([reg_salvo])

        o1, o2 = st.columns(2)
        o1.download_button(
            "⬇️ Baixar Orçamento (.csv) p/ Fechamento",
            data=df_unico.to_csv(index=False, encoding="utf-8-sig"),
            file_name=f"orcamento_{slug}_{ts}.csv",
            mime="text/csv",
            use_container_width=True,
        )
        o2.download_button(
            "📄 Baixar Orçamento Bloco de Notas (.txt)",
            data=formatar_orcamento_txt(reg_salvo, itens_salvos),
            file_name=f"orcamento_{slug}_{ts}.txt",
            mime="text/plain",
            use_container_width=True,
        )

with aba_mes:
    st.subheader(f"Fechamento Mensal & Dashboard → `{CSV_FECHAMENTO.name}`")
    st.caption("Importe todos os CSVs do mês para liberar o dashboard. Depois de analisar, clique em Limpar lote.")

    if "lote_csv_key" not in st.session_state:
        st.session_state.lote_csv_key = 0

    c_up, c_clr = st.columns([4, 1])
    arquivos_mes = c_up.file_uploader(
        "Importar CSVs do mês",
        type=["csv"],
        accept_multiple_files=True,
        key=f"upload_fechamento_{st.session_state.lote_csv_key}",
    )
    if c_clr.button("🗑️ Limpar lote", use_container_width=True):
        st.session_state.lote_csv_key += 1
        st.rerun()

    if not arquivos_mes:
        st.info("Dashboard bloqueado: importe todos os arquivos CSV do mês acima para gerar o fechamento.")
    else:
        frames = []
        for arq in arquivos_mes:
            try:
                df_tmp = pd.read_csv(arq, encoding="utf-8-sig")
            except Exception:
                arq.seek(0)
                df_tmp = pd.read_csv(arq, sep=";", encoding="utf-8-sig")
            df_tmp["arquivo_origem"] = arq.name

            if "tipo" not in df_tmp.columns and "preco_venda" in df_tmp.columns:
                mes_col = pd.to_datetime(df_tmp.get("data", ""), errors="coerce").dt.strftime("%Y-%m").fillna(datetime.now().strftime("%Y-%m"))
                frames.append(pd.DataFrame({
                    "mes_ref": mes_col, "tipo": "Receita (Venda)", "categoria": "Projeto Sob Medida",
                    "valor_brl": pd.to_numeric(df_tmp["preco_venda"], errors="coerce").fillna(0.0),
                    "arquivo_origem": arq.name,
                }))
                frames.append(pd.DataFrame({
                    "mes_ref": mes_col, "tipo": "Despesa (Material/Ferragem)", "categoria": "Custo Projeto",
                    "valor_brl": pd.to_numeric(df_tmp.get("custo_total", 0), errors="coerce").fillna(0.0),
                    "arquivo_origem": arq.name,
                }))
            else:
                if "valor_brl" not in df_tmp.columns:
                    for cand in ("valor", "total", "subtotal", "preco_venda"):
                        if cand in df_tmp.columns:
                            df_tmp["valor_brl"] = df_tmp[cand]
                            break
                if "tipo" not in df_tmp.columns:
                    val_num = pd.to_numeric(df_tmp.get("valor_brl", 0), errors="coerce").fillna(0.0)
                    df_tmp["tipo"] = val_num.apply(lambda v: "Receita (Venda)" if v >= 0 else "Despesa")
                    df_tmp["valor_brl"] = val_num.abs()
                if "categoria" not in df_tmp.columns:
                    df_tmp["categoria"] = "Geral"
                if "mes_ref" not in df_tmp.columns:
                    df_tmp["mes_ref"] = datetime.now().strftime("%Y-%m")
                frames.append(df_tmp)

        df_mes = pd.concat(frames, ignore_index=True)
        df_mes["valor_brl"] = pd.to_numeric(df_mes["valor_brl"], errors="coerce").fillna(0.0)
        df_mes["tipo_str"] = df_mes["tipo"].astype(str)

        receitas = df_mes[df_mes["tipo_str"].str.startswith("Receita", na=False)]["valor_brl"].sum()
        despesas = df_mes[df_mes["tipo_str"].str.startswith("Despesa", na=False)]["valor_brl"].sum()
        lucro = receitas - despesas
        margem_real = (lucro / receitas * 100) if receitas > 0 else 0.0

        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Receitas do Mês", f"R$ {receitas:,.2f}")
        k2.metric("Despesas do Mês", f"R$ {despesas:,.2f}")
        k3.metric("Lucro / Prejuízo", f"R$ {lucro:,.2f}")
        k4.metric("Margem Líquida", f"{margem_real:.1f}%")

        if HAS_PLOTLY:
            g1, g2 = st.columns(2)
            df_cat = df_mes.groupby(["categoria", "tipo_str"], as_index=False)["valor_brl"].sum().sort_values("valor_brl", ascending=False)
            g1.plotly_chart(px.bar(df_cat, x="categoria", y="valor_brl", color="tipo_str", barmode="group", title="Receitas vs. Despesas por Categoria"), use_container_width=True)
            df_arq = df_mes.groupby("arquivo_origem", as_index=False)["valor_brl"].sum()
            g2.plotly_chart(px.pie(df_arq, names="arquivo_origem", values="valor_brl", title="Participação por CSV Importado"), use_container_width=True)
        else:
            st.bar_chart(df_mes.groupby("categoria")["valor_brl"].sum())

        st.dataframe(df_mes, use_container_width=True, hide_index=True)

        ts_mes = datetime.now().strftime("%Y%m%d_%H%M")
        col_dl, col_html, col_save = st.columns(3)
        col_dl.download_button(
            "⬇️ Baixar Consolidado (.csv)",
            data=df_mes.to_csv(index=False, encoding="utf-8-sig"),
            file_name=f"fechamento_consolidado_{ts_mes}.csv",
            mime="text/csv",
            use_container_width=True,
        )
        col_html.download_button(
            "🌐 Salvar Dashboard (.html) no PC",
            data=montar_dashboard_html(receitas, despesas, lucro, margem_real, df_mes),
            file_name=f"dashboard_fechamento_{ts_mes}.html",
            mime="text/html",
            use_container_width=True,
        )
        if col_save.button("💾 Gravar em fechamento_mensal_mvm.csv", use_container_width=True):
            base_cols = ["mes_ref", "tipo", "categoria", "valor_brl", "arquivo_origem"]
            df_save = df_mes[[c for c in base_cols if c in df_mes.columns]].copy()
            df_save.to_csv(CSV_FECHAMENTO, index=False, encoding="utf-8-sig")
            st.success(f"Salvo em `{CSV_FECHAMENTO.name}`.")
