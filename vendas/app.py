import base64
import zipfile
from datetime import datetime
from io import BytesIO
import html
from pathlib import Path
from urllib.parse import quote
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
MARCA_EXIBICAO = "Virtus Mobili"
TELEFONE_PADRAO = "(11) 95638-8015"
SITE_PADRAO = "virtusmobili.com.br"
INSTAGRAM_PADRAO = "@virtusmobili"
CNPJ_PADRAO = "34.330.505/0001-36"
ENDERECO_PADRAO = "Rua Carlos da Silva, 215 — Rudge Ramos, São Bernardo do Campo/SP (CEP 09632-090)"

AMBIENTES_OPCOES = [
    "Cozinha",
    "Quarto",
    "Banheiro",
    "Home",
    "Cama",
    "Cômoda",
    "Escritório",
]

st.set_page_config(
    page_title=f"{APP_NOME} — Gestão, Plano de Corte & Orçamento",
    page_icon="🪵",
    layout="wide",
)

BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent if BASE_DIR.name == "vendas" else BASE_DIR
VENDAS_DIR = BASE_DIR if BASE_DIR.name == "vendas" else BASE_DIR / "vendas"
LOGO_DIR = ROOT_DIR / "logo"
VENDAS_DIR.mkdir(exist_ok=True)

CSV_CLIENTES = VENDAS_DIR / "clientes_marcenaria_virtus_mobile.csv"
CSV_PRECOS = VENDAS_DIR / "tabela_precos_materiais.csv"
CSV_CUSTOS_FIXOS = VENDAS_DIR / "custos_fixos_mvm.csv"
CSV_ORCAMENTOS = VENDAS_DIR / "orcamentos_mvm.csv"
CSV_FECHAMENTO = VENDAS_DIR / "fechamento_mensal_mvm.csv"

ZONAS_FRETE = {
    "Zona A — ABC / Rudge Ramos": {"frete_base": 180.0, "margem_min": 0.25},
    "Zona B — São Paulo (Capital)": {"frete_base": 420.0, "margem_min": 0.28},
    "Zona C — Litoral": {"frete_base": 850.0, "margem_min": 0.30},
    "Zona D — Interior (até 2h)": {"frete_base": 1200.0, "margem_min": 0.32},
}


def localizar_logo() -> Path | None:
    extensoes = (".png", ".jpg", ".jpeg", ".webp", ".gif")
    pastas = [LOGO_DIR, VENDAS_DIR / "logo", ROOT_DIR]
    for pasta in pastas:
        if not pasta.exists():
            continue
        arquivos = sorted(
            [p for p in pasta.iterdir() if p.is_file() and p.suffix.lower() in extensoes],
            key=lambda p: (0 if "logo" in p.stem.lower() else 1, p.name.lower()),
        )
        if arquivos:
            return arquivos[0]
    return None


def logo_para_data_uri(caminho_logo: Path | None) -> str:
    if not caminho_logo or not caminho_logo.exists():
        return ""
    ext = caminho_logo.suffix.lower().lstrip(".")
    mime = "jpeg" if ext == "jpg" else ("svg+xml" if ext == "svg" else ext)
    b64 = base64.b64encode(caminho_logo.read_bytes()).decode("ascii")
    return f"data:image/{mime};base64,{b64}"


def obter_credenciais():
    try:
        usuario = st.secrets["MVM_USUARIO"]
        senha = st.secrets["MVM_SENHA"]
        return str(usuario), str(senha)
    except Exception:
        return None, None


def obter_secret_opcional(chave: str, padrao: str = "") -> str:
    try:
        return str(st.secrets[chave])
    except Exception:
        return padrao


def tela_login() -> bool:
    if st.session_state.get("autenticado_mvm", False):
        return True

    login_usuario, login_senha = obter_credenciais()

    _, col_centro, _ = st.columns([1, 1.3, 1])
    with col_centro:
        logo_path = localizar_logo()
        if logo_path:
            st.image(str(logo_path), width=180)
        st.title(f"🪵 {APP_NOME}")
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


def carregar_custos_fixos() -> pd.DataFrame:
    if CSV_CUSTOS_FIXOS.exists():
        return pd.read_csv(CSV_CUSTOS_FIXOS, encoding="utf-8-sig")
    padrao = pd.DataFrame([
        {"item": "Aluguel da Marcenaria", "tipo": "Mensal", "valor_brl": 2500.00, "observacao": "Fixo mensal"},
        {"item": "Energia Elétrica", "tipo": "Mensal", "valor_brl": 650.00, "observacao": "Média mensal"},
        {"item": "Água", "tipo": "Mensal", "valor_brl": 120.00, "observacao": "Média mensal"},
        {"item": "Contador", "tipo": "Mensal", "valor_brl": 350.00, "observacao": "Mensalidade"},
        {"item": "Internet / Telefone", "tipo": "Mensal", "valor_brl": 150.00, "observacao": "Fixo mensal"},
        {"item": "Reserva Manutenção Máquinas/Oficina", "tipo": "Anual (÷12)", "valor_brl": 2400.00, "observacao": "Guardado p/ uso anual"},
        {"item": "Reserva Reposição de Ferramentas", "tipo": "Anual (÷12)", "valor_brl": 1800.00, "observacao": "Discos, brocas, lixas etc."},
    ])
    padrao.to_csv(CSV_CUSTOS_FIXOS, index=False, encoding="utf-8-sig")
    return padrao


def calcular_resumo_oficina(df_cf: pd.DataFrame, dias_uteis: int) -> tuple[float, float, pd.DataFrame]:
    df = df_cf.copy()
    df["valor_brl"] = pd.to_numeric(df["valor_brl"], errors="coerce").fillna(0.0)
    df["custo_mensal_equiv"] = df.apply(
        lambda r: r["valor_brl"] / 12.0 if "Anual" in str(r["tipo"]) else r["valor_brl"],
        axis=1,
    )
    total_mensal = float(df["custo_mensal_equiv"].sum())
    custo_dia = (total_mensal / dias_uteis) if dias_uteis > 0 else 0.0
    return total_mensal, custo_dia, df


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


def importar_pecas_csv(arquivo) -> list[dict]:
    df = None
    for sep in (";", ",", "\t"):
        for enc in ("utf-8-sig", "latin-1"):
            try:
                arquivo.seek(0)
                tmp = pd.read_csv(arquivo, sep=sep, encoding=enc)
                if len(tmp.columns) >= 3:
                    df = tmp
                    break
            except Exception:
                continue
        if df is not None:
            break

    if df is None or df.empty:
        return []

    def achar_coluna(candidatos):
        for col in df.columns:
            norm = str(col).strip().lower()
            for c in candidatos:
                if c in norm:
                    return col
        return None

    col_nome = achar_coluna(["nome", "descr", "peca", "peça", "item", "modulo", "módulo"])
    col_comp = achar_coluna(["comprimento", "comp", "altura", "length", "height"])
    col_larg = achar_coluna(["largura", "larg", "profund", "width", "depth"])
    col_qtd = achar_coluna(["qtd", "qtde", "quant", "qty"])

    pecas = []
    for idx, row in df.iterrows():
        nome = str(row[col_nome]).strip() if col_nome and pd.notna(row[col_nome]) else f"Peça {idx + 1}"
        try:
            comp = int(round(float(str(row[col_comp]).replace(",", ".").strip()))) if col_comp else 0
            larg = int(round(float(str(row[col_larg]).replace(",", ".").strip()))) if col_larg else 0
            qtd = max(1, int(round(float(str(row[col_qtd]).replace(",", ".").strip())))) if col_qtd else 1
        except Exception:
            continue
        if comp > 0 and larg > 0:
            pecas.append({"nome": nome, "comprimento_mm": comp, "largura_mm": larg, "qtd": qtd})
    return pecas


def mapear_ambientes_interesse(interesse: str) -> list[str]:
    texto = str(interesse or "").lower()
    mapa = {
        "cozinha": "Cozinha",
        "guarda-roupa": "Quarto",
        "closet": "Quarto",
        "quarto": "Quarto",
        "banheiro": "Banheiro",
        "gabinete": "Banheiro",
        "home": "Home",
        "cama": "Cama",
        "c?moda": "C?moda",
        "comoda": "C?moda",
        "escrit?rio": "Escrit?rio",
        "escritorio": "Escrit?rio",
    }
    encontrados = [v for k, v in mapa.items() if k in texto]
    if "apartamento completo" in texto:
        return ["Cozinha", "Quarto", "Banheiro", "Home"]
    return encontrados or ["Cozinha"]


def normalizar_doc_cliente(tipo_doc: str, valor: str) -> str:
    digitos = re.sub(r"\D", "", str(valor or ""))
    if tipo_doc == "CPF" and len(digitos) == 11:
        return f"{digitos[:3]}.{digitos[3:6]}.{digitos[6:9]}-{digitos[9:]}"
    if tipo_doc == "CNPJ" and len(digitos) == 14:
        return f"{digitos[:2]}.{digitos[2:5]}.{digitos[5:8]}/{digitos[8:12]}-{digitos[12:]}"
    return str(valor or "").strip()


def formatar_cep(valor: str) -> str:
    digitos = re.sub(r"\D", "", str(valor or ""))
    if len(digitos) == 8:
        return f"{digitos[:5]}-{digitos[5:]}"
    return str(valor or "").strip()


def montar_endereco_completo(row_ou_dict) -> str:
    get = row_ou_dict.get if hasattr(row_ou_dict, "get") else lambda k, d="": ""
    rua = str(get("logradouro", "") or "").strip()
    num = str(get("numero", "") or "").strip()
    comp = str(get("complemento", "") or "").strip()
    bairro = str(get("bairro", "") or "").strip()
    cidade = str(get("cidade", "") or get("municipio", "") or "").strip()
    uf = str(get("uf", "") or "SP").strip().upper()
    cep = formatar_cep(get("cep", ""))

    linha1 = ", ".join([p for p in [rua, num] if p])
    if comp:
        linha1 = f"{linha1} - {comp}" if linha1 else comp
    cidade_uf = "/".join([p for p in [cidade, uf] if p])
    linha2 = ", ".join([p for p in [bairro, cidade_uf] if p])
    if cep:
        linha2 = f"{linha2} - CEP {cep}" if linha2 else f"CEP {cep}"
    return " | ".join([p for p in [linha1, linha2] if p])



def montar_bloco_cliente_proposta(df_cli=None, nome_cli: str = "") -> dict:
    import pandas as pd
    row = {}
    if df_cli is not None and not getattr(df_cli, "empty", True) and nome_cli:
        col_nome = "nome" if "nome" in df_cli.columns else ("cliente" if "cliente" in df_cli.columns else None)
        if col_nome:
            match = df_cli[df_cli[col_nome].astype(str).str.strip() == str(nome_cli).strip()]
            if not match.empty:
                row = match.iloc[-1].to_dict()

    def pick(*keys):
        for k in keys:
            v = st.session_state.get(k, "")
            if v not in (None, ""):
                return str(v).strip()
            if k in row and pd.notna(row[k]) and str(row[k]).strip() != "":
                return str(row[k]).strip()
        return ""

    doc = pick("orc_cliente_cpf_cnpj", "orc_cliente_doc", "cli_doc_num", "cpf_cnpj", "cnpj_cpf", "documento")
    whatsapp = pick("orc_cliente_whatsapp", "cli_whatsapp", "whatsapp", "telefone")
    email = pick("orc_cliente_email", "cli_email", "email")
    rua = pick("cli_logradouro", "logradouro", "rua", "endereco")
    numero = pick("cli_numero", "numero", "num")
    compl = pick("cli_complemento", "complemento")
    bairro = pick("cli_bairro", "bairro")
    cidade = pick("cli_cidade", "municipio", "cidade")
    uf = pick("cli_uf", "uf") or "SP"
    cep = pick("cli_cep", "cep")

    linha_rua = ", ".join([x for x in [rua, numero] if x])
    if compl:
        linha_rua = f"{linha_rua} - {compl}" if linha_rua else compl
    cidade_uf = "/".join([x for x in [cidade, uf] if x])
    endereco_full = " | ".join([x for x in [linha_rua, bairro, cidade_uf, (f"CEP {cep}" if cep else "")] if x])
    if not endereco_full:
        endereco_full = pick("orc_cliente_endereco", "endereco_completo")

    return {
        "doc": doc or "N?o informado",
        "whatsapp": whatsapp or "N?o informado",
        "email": email or "N?o informado",
        "endereco": endereco_full or "N?o informado",
    }

def gerar_backup_zip() -> bytes:
    buf = BytesIO()
    arquivos = [
        CSV_CLIENTES,
        CSV_PRECOS,
        CSV_CUSTOS_FIXOS,
        CSV_ORCAMENTOS,
        CSV_FECHAMENTO,
        VENDAS_DIR / "prospeccao_condominios_construtoras.csv",
    ]
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for arq in arquivos:
            if arq.exists():
                zf.write(arq, arcname=arq.name)
    return buf.getvalue()


def restaurar_backup_zip(arquivo_zip) -> list[str]:
    restaurados = []
    with zipfile.ZipFile(BytesIO(arquivo_zip.getvalue()), "r") as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            nome = Path(info.filename).name
            if not nome.endswith(".csv"):
                continue
            destino = VENDAS_DIR / nome
            destino.write_bytes(zf.read(info.filename))
            restaurados.append(nome)
    return restaurados


def salvar_orcamento_csv(registro: dict) -> pd.DataFrame:
    df = pd.read_csv(CSV_ORCAMENTOS, encoding="utf-8-sig") if CSV_ORCAMENTOS.exists() else pd.DataFrame()
    df = pd.concat([df, pd.DataFrame([registro])], ignore_index=True)
    df.to_csv(CSV_ORCAMENTOS, index=False, encoding="utf-8-sig")
    return df


def montar_proposta_cliente_texto(dados: dict) -> str:
    ambientes_txt = ", ".join(dados["ambientes"]) if dados["ambientes"] else "Projeto sob medida"
    nf_linha = (
        "Fiscal: Com emissão de Nota Fiscal (NFS-e) inclusa na proposta."
        if dados["com_nf"]
        else "Fiscal: Orçamento sem emissão de Nota Fiscal (se precisar de NF, consultar ajuste)."
    )
    cnpj_linha = f"CNPJ: {dados['cnpj'].strip()}" if dados["cnpj"].strip() else ""
    local_linha = f"Unidade: {dados['endereco'].strip()}" if dados["endereco"].strip() else ""
    cabecalho_extra = " | ".join([x for x in (local_linha, cnpj_linha) if x])
    linhas = [
        f"*{MARCA_EXIBICAO} — PROPOSTA DE ORÇAMENTO*",
    ]
    if cabecalho_extra:
        linhas.append(cabecalho_extra)
    linhas.extend([
        f"Instagram: {INSTAGRAM_PADRAO} | Site: {SITE_PADRAO}",
        f"CPF/CNPJ: {dados.get('cpf_cnpj') or 'N?o informado'}",
        f"Contato/WhatsApp: {dados.get('whatsapp_cliente') or dados['telefone'].strip() or TELEFONE_PADRAO}",
        f"E-mail: {dados.get('email_cliente') or dados.get('email') or 'N?o informado'}",
        f"Endere?o: {dados.get('endereco_cliente') or 'N?o informado'}",
        "",
        f"Cliente: *{dados['cliente'].strip() or 'Cliente'}*",
        f"Data: {dados['data']}",
        f"Ambientes / Interesses: *{ambientes_txt}*",
        f"Entrega / Logística: {dados['zona_frete']}",
        nf_linha,
        f"Prazo estimado de execução/montagem: {dados['prazo_dias']}",
        f"Validade da proposta: {dados['validade_dias']} dias",
        "",
        f"*Valor Total Estimado: R$ {dados['preco_venda']:,.2f}*",
        f"Condições de pagamento: {dados['pagamento'].strip() or 'A combinar'}",
    ])
    if dados["observacoes_cliente"].strip():
        linhas.extend(["", f"Observações: {dados['observacoes_cliente'].strip()}"])
    linhas.extend(["", "Aguardamos seu retorno para agendar medição fina e fechamento."])
    return "\n".join(linhas)


def montar_proposta_cliente_html(dados: dict) -> str:
    ambientes_txt = html.escape(", ".join(dados["ambientes"]) if dados["ambientes"] else "Projeto sob medida")
    cliente_esc = html.escape(dados["cliente"].strip() or "Cliente")
    zona_esc = html.escape(dados["zona_frete"])
    cnpj_esc = html.escape(dados["cnpj"].strip() or CNPJ_PADRAO)
    end_esc = html.escape(dados["endereco"].strip() or ENDERECO_PADRAO)
    tel_esc = html.escape(dados["telefone"].strip() or TELEFONE_PADRAO)
    prazo_esc = html.escape(dados["prazo_dias"])
    pag_esc = html.escape(dados["pagamento"].strip() or "A combinar")
    obs_esc = html.escape(dados["observacoes_cliente"].strip())
    nf_badge = "Com Nota Fiscal (NFS-e)" if dados["com_nf"] else "Sem Nota Fiscal"
    obs_bloco = f"<p><strong>Observações:</strong> {obs_esc}</p>" if obs_esc else ""
    logo_uri = dados.get("logo_data_uri", "")
    logo_html = (
        f'<img src="{logo_uri}" alt="{html.escape(MARCA_EXIBICAO)}" style="max-height:64px;max-width:160px;object-fit:contain;margin-bottom:8px;display:block;">'
        if logo_uri
        else ""
    )

    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<title>Proposta {html.escape(MARCA_EXIBICAO)} — {cliente_esc}</title>
<style>
  body {{ font-family: Arial, sans-serif; margin: 32px; color: #111827; max-width: 780px; }}
  .topo {{ display: flex; justify-content: space-between; border-bottom: 2px solid #1F2937; padding-bottom: 14px; margin-bottom: 22px; gap: 16px; }}
  .marca {{ font-size: 22px; font-weight: 800; }}
  .meta {{ font-size: 12px; color: #4B5563; line-height: 1.5; }}
  .badge {{ display: inline-block; background: #F3F4F6; border: 1px solid #D1D5DB; padding: 4px 10px; border-radius: 6px; font-size: 12px; font-weight: 700; }}
  table {{ width: 100%; border-collapse: collapse; margin: 16px 0; }}
  td {{ padding: 9px 12px; border-bottom: 1px solid #E5E7EB; font-size: 14px; }}
  .total {{ background: #111827; color: #FFFFFF; padding: 16px 20px; border-radius: 8px; display: flex; justify-content: space-between; align-items: center; margin-top: 18px; }}
  .total .val {{ font-size: 24px; font-weight: 800; }}
  .rodape {{ margin-top: 28px; font-size: 12px; color: #6B7280; }}
  @media print {{ .no-print {{ display: none; }} body {{ margin: 12px; }} }}
</style>
</head>
<body>
  <div class="topo">
    <div>
      {logo_html}
      <div class="marca">{html.escape(MARCA_EXIBICAO)}</div>
      <div class="meta">{end_esc}<br>CNPJ: {cnpj_esc}<br>Instagram: {INSTAGRAM_PADRAO} • Site: {SITE_PADRAO} • WhatsApp: {tel_esc}</div>
    </div>
    <div style="text-align:right;">
      <div class="badge">{html.escape(nf_badge)}</div>
      <div class="meta" style="margin-top:8px;">Emitido em {html.escape(dados["data"])}<br>Validade: {int(dados["validade_dias"])} dias</div>
    </div>
  </div>
  <p><strong>Cliente:</strong> {cliente_esc}</p>
  <table>
    <tr><td><strong>Ambientes / Interesses</strong></td><td>{ambientes_txt}</td></tr>
    <tr><td><strong>Entrega / Logística</strong></td><td>{zona_esc}</td></tr>
    <tr><td><strong>Prazo estimado</strong></td><td>{prazo_esc}</td></tr>
    <tr><td><strong>Condições de pagamento</strong></td><td>{pag_esc}</td></tr>
  </table>
  {obs_bloco}
  <div class="total">
    <span>Valor Total Estimado</span>
    <span class="val">R$ {dados["preco_venda"]:,.2f}</span>
  </div>
  <div class="rodape">Proposta comercial sujeita a conferência final de medidas in loco. Para imprimir ou salvar em PDF, use Ctrl+P.</div>
</body>
</html>"""


def formatar_orcamento_txt(registro: dict, itens: list[dict]) -> str:
    linhas = [
        f"=== {APP_NOME} — ORÇAMENTO INTERNO ===",
        f"Data: {registro['data']}",
        f"Cliente/Projeto: {registro['cliente']}",
        f"Ambientes: {registro.get('ambientes', '')}",
        f"Zona / Logística: {registro['zona_frete']}",
        f"Nota Fiscal (NFS-e): {'Sim' if registro.get('com_nf', True) else 'Não'}",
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
        f"Dias de Marcenaria ({registro.get('dias_projeto', 0)} dia(s) x R$ {registro.get('custo_dia_oficina', 0):.2f}): R$ {registro.get('custo_oficina_projeto', 0):.2f}",
        f"Mão de Obra / Montagem: R$ {registro['mao_de_obra']:.2f}",
        f"Frete / Logística: R$ {registro['frete']:.2f}",
        f"Custo Total Direto: R$ {registro['custo_total']:.2f}",
        f"Imposto Nota ({registro.get('imposto_pct', 0):.1f}%): R$ {registro.get('imposto_brl', 0):.2f}",
        f"Comissão Vendedor ({registro.get('comissao_vendedor_pct', 0):.1f}%): R$ {registro.get('comissao_vendedor_brl', 0):.2f}",
        f"Preço Final Cliente: R$ {registro['preco_venda']:.2f}",
        f"Lucro Líquido Marcenaria: R$ {registro['lucro_estimado']:.2f}",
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


logo_path = localizar_logo()
logo_data_uri = logo_para_data_uri(logo_path)

df_cf_init = carregar_custos_fixos()
if "dias_uteis_mes" not in st.session_state:
    st.session_state["dias_uteis_mes"] = 22
if "imposto_padrao_pct" not in st.session_state:
    st.session_state["imposto_padrao_pct"] = 6.0

total_cf_init, custo_dia_init, _ = calcular_resumo_oficina(df_cf_init, st.session_state["dias_uteis_mes"])
st.session_state["custo_fixo_mensal"] = total_cf_init
st.session_state["custo_dia_oficina"] = custo_dia_init

with st.sidebar:
    if logo_path:
        st.image(str(logo_path), use_container_width=True)
    st.markdown(f"**Usuário:** `{st.session_state.get('usuario_logado', '')}`")
    st.metric("Dia de Marcenaria", f"R$ {custo_dia_init:,.2f}")
    st.caption(f"Base mensal: R$ {total_cf_init:,.2f} / {st.session_state['dias_uteis_mes']} dias")
    if st.button("🔒 Sair / Bloquear", use_container_width=True):
        st.session_state["autenticado_mvm"] = False
        st.rerun()

col_logo_top, col_title_top = st.columns([1.2, 8.8], vertical_alignment="center")
with col_logo_top:
    if logo_path:
        st.image(str(logo_path), use_container_width=True)
with col_title_top:
    st.title(f"🪵 {APP_NOME} — Gestão, Plano de Corte & Orçamento")
    st.caption(f"{MARCA_EXIBICAO} • {ENDERECO_PADRAO} • CNPJ {CNPJ_PADRAO}")

aba_cad, aba_corte, aba_mat, aba_gastos, aba_lucro, aba_mes = st.tabs([
    "1. Clientes (CSV)",
    "2. Plano de Corte",
    "3. Materiais & Ferragens (Leo)",
    "4. Gastos da Marcenaria (Dia/Mês)",
    "5. Orçamento & Proposta Cliente",
    "6. Fechamento Mensal & Dashboard",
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
        doc_c1, doc_c2, cep_c3 = st.columns([1.0, 2.2, 1.1])
        tipo_doc_cli = doc_c1.selectbox("Tipo de Doc.", ["CPF", "CNPJ"], key="cli_tipo_doc")
        doc_cli_raw = doc_c2.text_input("CPF ou CNPJ", placeholder="000.000.000-00 ou 00.000.000/0001-00", key="cli_doc_num")
        cep_cli = cep_c3.text_input("CEP", placeholder="09600-000", key="cli_cep")
        end_c1, end_c2, end_c3, end_c4 = st.columns([2.5, 0.9, 1.5, 0.7])
        logradouro_cli = end_c1.text_input("Rua / Avenida", placeholder="Ex.: Av. Senador Vergueiro", key="cli_logradouro")
        numero_cli = end_c2.text_input("N?mero", placeholder="1200", key="cli_numero")
        complemento_cli = end_c3.text_input("Complemento", placeholder="Apto, Bloco, Sala", key="cli_complemento")
        uf_cli = end_c4.text_input("UF", value="SP", max_chars=2, key="cli_uf")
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

    with st.expander("?? Importar / Restaurar CSV de clientes do PC"):
        arq_cli = st.file_uploader("Enviar clientes_marcenaria_virtus_mobile.csv", type=["csv"], key="upload_cli_csv")
        if st.button("?? Restaurar / Substituir lista pelo CSV enviado"):
            if arq_cli:
                df_imp = pd.read_csv(arq_cli, encoding="utf-8-sig")
                df_imp.to_csv(CSV_CLIENTES, index=False, encoding="utf-8-sig")
                st.success(f"{len(df_imp)} cliente(s) restaurado(s)!")
                st.rerun()
            else:
                st.warning("Selecione um arquivo CSV primeiro.")

    st.metric("Total de Clientes", len(df_cli))
    st.caption("Mude o Status direto na tabela ou selecione uma linha e aperte Delete para remover. Depois clique em Salvar altera??es.")

    df_cli_edit = st.data_editor(
        df_cli,
        num_rows="dynamic",
        use_container_width=True,
        hide_index=True,
        column_config={
            "status": st.column_config.SelectboxColumn(
                "Status",
                options=[
                    "Pendente",
                    "Visita Agendada",
                    "Or?amento Enviado",
                    "Pedido Aceito",
                    "Come?ando a Obra",
                    "Obra Terminada",
                    "Perdido",
                ],
                required=True,
            )
        },
        key="editor_clientes_mvm",
    )

    if st.button("?? Salvar altera??es / exclus?es dos clientes", type="primary"):
        df_cli_edit.to_csv(CSV_CLIENTES, index=False, encoding="utf-8-sig")
        st.success("Lista de clientes atualizada!")
        st.rerun()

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

    if "pecas_corte" not in st.session_state:
        st.session_state.pecas_corte = [
            {"nome": "Lateral Armário", "comprimento_mm": 700, "largura_mm": 550, "qtd": 4},
            {"nome": "Base / Topo", "comprimento_mm": 800, "largura_mm": 550, "qtd": 2},
            {"nome": "Porta", "comprimento_mm": 695, "largura_mm": 395, "qtd": 4},
        ]

    with st.expander("📥 Importar CSV de peças do Promob (somente medidas, sem material)"):
        st.caption("Aceita CSV com `;` ou `,` contendo colunas de nome/descrição, comprimento/altura, largura/profundidade e quantidade.")
        arq_promob = st.file_uploader("Enviar CSV do Promob", type=["csv"], key="upload_promob_csv")
        ci1, ci2 = st.columns(2)
        if ci1.button("📲 Carregar peças do CSV na tabela", use_container_width=True):
            if not arq_promob:
                st.warning("Envie um arquivo CSV primeiro.")
            else:
                novas_pecas = importar_pecas_csv(arq_promob)
                if novas_pecas:
                    st.session_state.pecas_corte = novas_pecas
                    st.success(f"{len(novas_pecas)} peça(s) importada(s) do CSV!")
                    st.rerun()
                else:
                    st.error("Não consegui identificar colunas de comprimento/largura válidas no CSV.")
        modelo_csv = pd.DataFrame([
            {"nome": "Lateral Armário", "comprimento_mm": 700, "largura_mm": 550, "qtd": 4},
            {"nome": "Base / Topo", "comprimento_mm": 800, "largura_mm": 550, "qtd": 2},
        ]).to_csv(index=False, sep=";", encoding="utf-8-sig")
        ci2.download_button(
            "⬇️ Baixar modelo CSV",
            data=modelo_csv,
            file_name="modelo_pecas_promob.csv",
            mime="text/csv",
            use_container_width=True,
        )

    permitir_giro = st.checkbox("Permitir girar peça 90° (desmarque se houver veio direcional)", value=True)
    df_pecas = st.data_editor(pd.DataFrame(st.session_state.pecas_corte), num_rows="dynamic", use_container_width=True, key="editor_pecas")

    ce1, ce2 = st.columns(2)
    calcular_corte = ce1.button("🚀 Calcular Placas & Puxar para o Orçamento", type="primary", use_container_width=True)
    ce2.download_button(
        "⬇️ Exportar lista de peças (.csv)",
        data=df_pecas.to_csv(index=False, sep=";", encoding="utf-8-sig"),
        file_name=f"plano_corte_pecas_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
        mime="text/csv",
        use_container_width=True,
    )

    if calcular_corte:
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
        st.success("Plano de corte puxado para o orçamento! Agora vá na aba **3. Materiais & Ferragens**.")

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

with aba_gastos:
    st.subheader(f"Gastos da Marcenaria → Custo do Dia (`{CSV_CUSTOS_FIXOS.name}`)")
    st.caption("Edite seus custos fixos mensais e reservas anuais (manutenção e ferramentas são divididas por 12 automaticamente). O valor do dia vai direto pro Orçamento Final.")

    cg1, cg2 = st.columns(2)
    dias_uteis = int(cg1.number_input("Dias úteis trabalhados por mês", min_value=1, max_value=31, value=int(st.session_state["dias_uteis_mes"]), step=1))
    imposto_padrao = float(cg2.number_input("Imposto padrão da nota de venda (%)", min_value=0.0, max_value=35.0, value=float(st.session_state["imposto_padrao_pct"]), step=0.5))
    st.session_state["dias_uteis_mes"] = dias_uteis
    st.session_state["imposto_padrao_pct"] = imposto_padrao

    df_cf_edit = st.data_editor(
        carregar_custos_fixos(),
        num_rows="dynamic",
        use_container_width=True,
        column_config={
            "tipo": st.column_config.SelectboxColumn("Frequência", options=["Mensal", "Anual (÷12)"], required=True),
            "valor_brl": st.column_config.NumberColumn("Valor (R$)", min_value=0.0, step=50.0, format="R$ %.2f"),
        },
        key="editor_custos_fixos",
    )

    total_mensal_cf, custo_dia_cf, df_cf_calc = calcular_resumo_oficina(df_cf_edit, dias_uteis)
    st.session_state["custo_fixo_mensal"] = total_mensal_cf
    st.session_state["custo_dia_oficina"] = custo_dia_cf

    cm1, cm2, cm3 = st.columns(3)
    cm1.metric("Custo Fixo Mensal (Equivalente)", f"R$ {total_mensal_cf:,.2f}")
    cm2.metric("Custo de 1 Dia de Marcenaria", f"R$ {custo_dia_cf:,.2f}")
    cm3.metric("Imposto Padrão da Nota", f"{imposto_padrao:.1f}%")

    bc1, bc2 = st.columns(2)
    if bc1.button("💾 Salvar Gastos da Marcenaria", type="primary", use_container_width=True):
        df_cf_edit.to_csv(CSV_CUSTOS_FIXOS, index=False, encoding="utf-8-sig")
        st.success(f"Salvo em `{CSV_CUSTOS_FIXOS.name}`! Novo custo/dia: **R$ {custo_dia_cf:,.2f}**.")
        st.rerun()
    bc2.download_button(
        "⬇️ Baixar Gastos da Marcenaria (.csv)",
        data=df_cf_calc.to_csv(index=False, encoding="utf-8-sig"),
        file_name=CSV_CUSTOS_FIXOS.name,
        mime="text/csv",
        use_container_width=True,
    )

with aba_lucro:
    st.subheader("Parte 1 — Cálculo Interno (Não mostrar ao cliente)")
    # --- Puxar cliente salvo da Aba 1 direto para o or?amento e proposta ---
    df_clientes_disp = carregar_clientes()
    if not df_clientes_disp.empty:
        opcoes_cli = {
            f"{row.get('id_cliente', '')} ? {row.get('nome', '')} ({row.get('bairro', '')})": idx
            for idx, row in df_clientes_disp.iterrows()
        }
        ci_sel, ci_btn = st.columns([3.5, 1.2])
        chave_cli = ci_sel.selectbox("Puxar cliente salvo (Aba 1)", list(opcoes_cli.keys()), key="sel_cliente_orc_aba5")
        if ci_btn.button("?? Puxar para or?amento", use_container_width=True, key="btn_puxar_cli_aba5"):
            row_cli = df_clientes_disp.iloc[opcoes_cli[chave_cli]]
            st.session_state["orc_cliente_nome"] = str(row_cli.get("nome", "Or?amento Cliente"))

            st.session_state["orc_cliente_cpf_cnpj"] = str(row_cli.get("cpf_cnpj", row_cli.get("documento", "")) or "")
            st.session_state["orc_cliente_whatsapp"] = str(row_cli.get("whatsapp", row_cli.get("telefone", "")) or "")
            partes_end = [
                str(row_cli.get(col, "") or "").strip()
                for col in ("logradouro", "numero", "complemento", "bairro", "cidade", "uf", "cep")
            ]
            end_montado = ", ".join([x for x in partes_end if x])
            st.session_state["orc_cliente_endereco"] = end_montado or str(row_cli.get("endereco", "") or "")

            email_val = row_cli.get("email", "")
            st.session_state["orc_cliente_email"] = "" if pd.isna(email_val) else str(email_val)
            zona_val = str(row_cli.get("zona_frete", ""))
            if zona_val in ZONAS_FRETE:
                st.session_state["orc_zona_frete"] = zona_val
            st.session_state["orc_ambientes"] = mapear_ambientes_interesse(str(row_cli.get("interesse", "")))
            st.rerun()

    st.session_state.setdefault("orc_cliente_nome", "Or?amento Cliente")
    st.session_state.setdefault("orc_cliente_email", "")
    st.session_state.setdefault("orc_zona_frete", list(ZONAS_FRETE.keys())[0])
    st.session_state.setdefault("orc_ambientes", ["Cozinha"])
    c_cli, c_email_cli = st.columns([2, 1.5])
    cliente_orc = c_cli.text_input("Nome do Cliente / Projeto", key="orc_cliente_nome")
    email_cli = c_email_cli.text_input("E-mail do Cliente (opcional)", key="orc_cliente_email")
    ambientes_sel = st.multiselect("Ambientes / Interesses do Projeto", AMBIENTES_OPCOES, key="orc_ambientes")
    zona_sel = st.selectbox("Zona de Frete / Log?stica (saindo de Rudge Ramos)", list(ZONAS_FRETE.keys()), key="orc_zona_frete")
    info_zona = ZONAS_FRETE[zona_sel]

    custo_mat_auto = float(st.session_state.get("total_materiais_orc", 0.0))
    custo_dia_atual = float(st.session_state.get("custo_dia_oficina", 0.0))

    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("Material + Ferragem (Auto)", f"R$ {custo_mat_auto:,.2f}")
    dias_projeto = float(col2.number_input("Dias de Marcenaria no Projeto", min_value=0.0, value=3.0, step=0.5))
    mao_obra = col3.number_input("Mão de Obra / Montagem (R$)", min_value=0.0, value=900.0, step=50.0)
    frete = col4.number_input("Frete / Logística (R$)", min_value=0.0, value=float(info_zona["frete_base"]), step=20.0)
    preco_venda_manual = col5.number_input("Preço Cobrado (R$) (0 = sugerido)", min_value=0.0, value=0.0, step=100.0)

    custo_oficina_projeto = dias_projeto * custo_dia_atual

    ci_nf, ci_imp, cv1, cv2 = st.columns([1.2, 1.1, 1.7, 1])
    com_nf = ci_nf.checkbox("Incluir Nota Fiscal (NFS-e)?", value=True)
    imposto_pct = ci_imp.number_input(
        "Imposto da nota (%)",
        min_value=0.0,
        max_value=35.0,
        value=float(st.session_state.get("imposto_padrao_pct", 6.0)) if com_nf else 0.0,
        step=0.5,
        disabled=not com_nf,
    )
    imposto_aplicado = imposto_pct if com_nf else 0.0
    incluir_vendedor = cv1.checkbox("Incluir comissão do vendedor?", value=True)
    comissao_pct = cv2.number_input(
        "Comissão (%)",
        min_value=0.0,
        max_value=30.0,
        value=8.0,
        step=0.5,
        disabled=not incluir_vendedor,
    )
    comissao_aplicada = comissao_pct if incluir_vendedor else 0.0

    margem = st.slider("Margem Líquida Alvo da Marcenaria (%)", 0, 60, int(info_zona["margem_min"] * 100))
    custo_total = custo_mat_auto + custo_oficina_projeto + mao_obra + frete

    divisor = 1.0 - (margem + comissao_aplicada + imposto_aplicado) / 100.0
    preco_sugerido = (custo_total / divisor) if (custo_total > 0 and divisor > 0) else custo_total

    preco_final = preco_venda_manual if preco_venda_manual > 0 else preco_sugerido
    imposto_brl = preco_final * (imposto_aplicado / 100.0)
    comissao_brl = preco_final * (comissao_aplicada / 100.0)
    lucro_liq = preco_final - custo_total - imposto_brl - comissao_brl
    margem_real = (lucro_liq / preco_final * 100) if preco_final > 0 else 0.0

    r1, r2, r3, r4 = st.columns(4)
    r1.metric(f"Custo Oficina ({dias_projeto:g}d)", f"R$ {custo_oficina_projeto:,.2f}")
    r2.metric("Custo Total Direto", f"R$ {custo_total:,.2f}")
    r3.metric("Imposto + Comissão", f"R$ {(imposto_brl + comissao_brl):,.2f}")
    r4.metric("Preço Sugerido", f"R$ {preco_sugerido:,.2f}")

    if lucro_liq > 0:
        cor_bg, cor_borda, cor_txt, tag = "#DCFCE7", "#16A34A", "#14532D", "LUCRO LÍQUIDO REAL (INTERNO)"
    elif lucro_liq < 0:
        cor_bg, cor_borda, cor_txt, tag = "#FEE2E2", "#DC2626", "#7F1D1D", "PREJUÍZO / PERDENDO DINHEIRO (INTERNO)"
    else:
        cor_bg, cor_borda, cor_txt, tag = "#FEF9C3", "#CA8A04", "#713F12", "EMPATE (INTERNO)"

    st.info("Resumo interno atualizado abaixo.")
    _custo_mat = float(locals().get("custo_materiais_ferragens", locals().get("custo_material", 0.0)) or 0.0)
    _custo_of = float(locals().get("custo_oficina_projeto", locals().get("custo_oficina", 0.0)) or 0.0)
    _mao_obra = float(locals().get("mao_obra_montagem", locals().get("mao_obra", 0.0)) or 0.0)
    _frete = float(locals().get("frete_valor", locals().get("frete", 0.0)) or 0.0)
    _custo_dir = float(locals().get("custo_total_direto", _custo_mat + _custo_of + _mao_obra + _frete) or 0.0)
    _nf_pct = float(locals().get("nf_pct", 6.0) if locals().get("com_nf", False) else 0.0)
    _com_pct = float(locals().get("comissao_pct", 8.0) if locals().get("com_comissao", False) else 0.0)
    _ded_pct = min(0.95, (_nf_pct + _com_pct) / 100.0)
    _margem_alvo_pct = float(locals().get("margem_alvo", 20.0) or 20.0)
    _preco_sug = (_custo_dir / max(0.05, 1.0 - _ded_pct - (_margem_alvo_pct / 100.0))) if _custo_dir > 0 else 0.0
    _preco_manual = st.number_input("Pre?o Cobrado Manual (R$) ? 0 usa o Sugerido", min_value=0.0, step=50.0, value=0.0, key="preco_manual_interno")
    _preco_final = _preco_manual if _preco_manual > 0 else _preco_sug
    _nf_brl = _preco_final * (_nf_pct / 100.0)
    _com_brl = _preco_final * (_com_pct / 100.0)
    _lucro_liq = _preco_final - _custo_dir - _nf_brl - _com_brl
    _margem_real = (_lucro_liq / _preco_final * 100.0) if _preco_final > 0 else 0.0
    _m1, _m2, _m3, _m4 = st.columns(4)
    _m1.metric("Lucro L?quido Real (R$)", f"R$ {_lucro_liq:,.2f}")
    _m2.metric("Margem Real (%)", f"{_margem_real:.1f}%")
    _m3.metric("NF + Comiss?o (R$)", f"R$ {(_nf_brl + _com_brl):,.2f}")
    _m4.metric("Pre?o Final / Sugerido", f"R$ {_preco_final:,.2f}")
    _d1, _d2, _d3 = st.columns(3)
    _com_pct_efetivo = _com_pct if _com_pct > 0 else float(st.session_state.get("comissao_padrao_pct", 8.0) or 8.0)
    _nf_pct_efetivo = _nf_pct if _nf_pct > 0 else float(st.session_state.get("imposto_padrao_pct", 6.0) or 6.0)
    _com_brl_efetivo = _preco_final * (_com_pct_efetivo / 100.0)
    _nf_brl_efetivo = _preco_final * (_nf_pct_efetivo / 100.0)
    _lucro_liq_efetivo = _preco_final - _custo_dir - _com_brl_efetivo - _nf_brl_efetivo
    _margem_efetiva = (_lucro_liq_efetivo / _preco_final * 100.0) if _preco_final > 0 else 0.0
    _m1.metric("Lucro L?quido Real (R$)", f"R$ {_lucro_liq_efetivo:,.2f}")
    _m2.metric("Margem Real (%)", f"{_margem_efetiva:.1f}%")
    _m3.metric("NF + Comiss?o (R$)", f"R$ {(_nf_brl_efetivo + _com_brl_efetivo):,.2f}")
    _d1.metric(f"Comiss?o Vendedor ({_com_pct_efetivo:.1f}%)", f"R$ {_com_brl_efetivo:,.2f}")
    _d2.metric(f"Nota Fiscal / Imposto ({_nf_pct_efetivo:.1f}%)", f"R$ {_nf_brl_efetivo:,.2f}")
    _d3.metric("Total NF + Comiss?o", f"R$ {(_nf_brl_efetivo + _com_brl_efetivo):,.2f}")
    _d2.metric(f"Nota Fiscal / Imposto ({_nf_pct:.1f}%)", f"R$ {_nf_brl:,.2f}")
    _d3.metric("Total NF + Comiss?o", f"R$ {(_nf_brl + _com_brl):,.2f}")
    if _margem_real >= _margem_alvo_pct:
        st.success(f"VERDE ? Lucro dentro/acima da meta de {_margem_alvo_pct:.0f}% (Sugerido: R$ {_preco_sug:,.2f}).")
    elif _margem_real >= _margem_alvo_pct * 0.75:
        st.warning(f"ATEN??O ? Margem abaixo do alvo de {_margem_alvo_pct:.0f}% (Sugerido: R$ {_preco_sug:,.2f}).")
    else:
        st.error(f"VERMELHO ? Subir pre?o/lucro! Alvo {_margem_alvo_pct:.0f}% pede R$ {_preco_sug:,.2f}.")

    if st.button("💾 Salvar Orçamento Interno", type="primary"):
        registro_orc = {
            "data": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "cliente": cliente_orc,
            "ambientes": ", ".join(ambientes_sel),
            "com_nf": bool(com_nf),
            "zona_frete": zona_sel,
            "custo_materiais_ferragens": round(custo_mat_auto, 2),
            "dias_projeto": round(dias_projeto, 2),
            "custo_dia_oficina": round(custo_dia_atual, 2),
            "custo_oficina_projeto": round(custo_oficina_projeto, 2),
            "mao_de_obra": round(mao_obra, 2),
            "frete": round(frete, 2),
            "custo_total": round(custo_total, 2),
            "imposto_pct": round(imposto_aplicado, 2),
            "imposto_brl": round(imposto_brl, 2),
            "comissao_vendedor_pct": round(comissao_aplicada, 2),
            "comissao_vendedor_brl": round(comissao_brl, 2),
            "margem_alvo_pct": margem,
            "preco_venda": round(preco_final, 2),
            "lucro_estimado": round(lucro_liq, 2),
        }
        df_orc = salvar_orcamento_csv(registro_orc)
        st.session_state["ultimo_orcamento_reg"] = registro_orc
        st.session_state["ultimo_orcamento_itens"] = list(st.session_state.get("itens_orcamento", []))
        st.success(f"Orçamento salvo em `{CSV_ORCAMENTOS.name}`!")
        st.dataframe(df_orc.tail(5), use_container_width=True, hide_index=True)

    if "ultimo_orcamento_reg" in st.session_state:
        reg_salvo = st.session_state["ultimo_orcamento_reg"]
        itens_salvos = st.session_state.get("ultimo_orcamento_itens", [])
        slug = "".join(ch if ch.isalnum() else "_" for ch in str(reg_salvo["cliente"])).strip("_").lower() or "cliente"
        ts = datetime.now().strftime("%Y%m%d_%H%M")
        df_unico = pd.DataFrame([reg_salvo])

        o1, o2 = st.columns(2)
        o1.download_button(
            "⬇️ Baixar Orçamento Interno (.csv)",
            data=df_unico.to_csv(index=False, encoding="utf-8-sig"),
            file_name=f"orcamento_{slug}_{ts}.csv",
            mime="text/csv",
            use_container_width=True,
        )
        o2.download_button(
            "📄 Baixar Orçamento Interno (.txt)",
            data=formatar_orcamento_txt(reg_salvo, itens_salvos),
            file_name=f"orcamento_{slug}_{ts}.txt",
            mime="text/plain",
            use_container_width=True,
        )

    st.divider()
    col_logo_prop, col_prop_hdr = st.columns([1, 7], vertical_alignment="center")
    with col_logo_prop:
        if logo_path:
            st.image(str(logo_path), use_container_width=True)
    with col_prop_hdr:
        st.subheader(f"Parte 2 — Gerar Orçamento para Cliente ({MARCA_EXIBICAO})")
        st.caption("Sem custos internos, sem dias de marcenaria, sem comissão e sem margem.")

    pe1, pe2, pe3 = st.columns(3)
    cnpj_empresa = pe1.text_input("CNPJ", value=obter_secret_opcional("MVM_CNPJ", CNPJ_PADRAO))
    end_empresa = pe2.text_input("Endereço / Unidade", value=obter_secret_opcional("MVM_ENDERECO", ENDERECO_PADRAO))
    tel_empresa = pe3.text_input("Telefone / WhatsApp", value=obter_secret_opcional("MVM_TELEFONE", TELEFONE_PADRAO))

    pp1, pp2, pp3 = st.columns(3)
    prazo_dias = pp1.text_input("Prazo estimado", value=f"{max(1, int(round(dias_projeto)))} a {max(2, int(round(dias_projeto)) + 5)} dias úteis")
    validade_dias = pp2.number_input("Validade (dias)", min_value=1, max_value=90, value=15, step=1)
    pagamento_cond = pp3.text_input("Condições de pagamento", value="Entrada + parcelas a combinar")
    obs_cliente = st.text_area("Observações para o cliente (acabamentos, puxadores, etc.)", value="")

    dados_proposta = {
        "data": datetime.now().strftime("%d/%m/%Y"),
        "cliente": cliente_orc,
        "ambientes": ambientes_sel,
        "com_nf": com_nf,
        "zona_frete": zona_sel,
        "cnpj": cnpj_empresa,
        "endereco": end_empresa,
        "telefone": tel_empresa,
        "prazo_dias": prazo_dias,
        "validade_dias": int(validade_dias),
        "pagamento": pagamento_cond,
        "observacoes_cliente": obs_cliente,
        "preco_venda": preco_final,
        "logo_data_uri": logo_data_uri,
    }

    _doc_prop = st.session_state.get("orc_cliente_cpf_cnpj", "") or st.session_state.get("orc_cliente_doc", "")
    _zap_prop = st.session_state.get("orc_cliente_whatsapp", "")
    _end_prop = st.session_state.get("orc_cliente_endereco", "")
    if any([_doc_prop, _zap_prop, _end_prop]):
        st.markdown(
            f"**Dados do Cliente:** "
            f"{f'CPF/CNPJ: `{_doc_prop}` | ' if _doc_prop else ''}"
            f"{f'WhatsApp: `{_zap_prop}` | ' if _zap_prop else ''}"
            f"{f'Endere?o: {_end_prop}' if _end_prop else ''}"
        )
    texto_proposta = montar_proposta_cliente_texto(dados_proposta)
    html_proposta = montar_proposta_cliente_html(dados_proposta)

    st.text_area("Texto pronto para WhatsApp / E-mail (copie ou baixe)", value=texto_proposta, height=230)

    slug_p = "".join(ch if ch.isalnum() else "_" for ch in str(cliente_orc)).strip("_").lower() or "cliente"
    ts_p = datetime.now().strftime("%Y%m%d_%H%M")
    pa1, pa2, pa3 = st.columns(3)
    pa1.download_button(
        "📄 Baixar Proposta Cliente (.txt)",
        data=texto_proposta,
        file_name=f"proposta_{slug_p}_{ts_p}.txt",
        mime="text/plain",
        use_container_width=True,
    )
    pa2.download_button(
        "🖨️ Baixar Proposta p/ Imprimir / PDF (.html)",
        data=html_proposta,
        file_name=f"proposta_{slug_p}_{ts_p}.html",
        mime="text/html",
        use_container_width=True,
    )
    assunto_mail = quote(f"Orçamento {MARCA_EXIBICAO} — {cliente_orc}")
    corpo_mail = quote(texto_proposta)
    mailto_url = f"mailto:{quote(email_cli.strip())}?subject={assunto_mail}&body={corpo_mail}"
    pa3.link_button("✉️ Abrir no E-mail", url=mailto_url, use_container_width=True)

with aba_mes:
    st.subheader(f"Fechamento Mensal & Dashboard ? `{CSV_FECHAMENTO.name}`")
    st.caption("Importe os CSVs de or?amentos/fechamento do m?s para liberar os 4 pain?is.")

    if "lote_csv_key" not in st.session_state:
        st.session_state.lote_csv_key = 0

    c_up, c_clr = st.columns([4, 1])
    arquivos_mes = c_up.file_uploader(
        "Importar CSVs do m?s",
        type=["csv"],
        accept_multiple_files=True,
        key=f"upload_fechamento_{st.session_state.lote_csv_key}",
    )
    if c_clr.button("??? Limpar lote", use_container_width=True):
        st.session_state.lote_csv_key += 1
        st.rerun()

    if not arquivos_mes:
        st.info("Pain?is bloqueados: importe os CSVs do m?s acima para gerar o fechamento.")
    else:
        raw_frames = []
        for arq in arquivos_mes:
            try:
                df_tmp = pd.read_csv(arq, encoding="utf-8-sig")
            except Exception:
                arq.seek(0)
                df_tmp = pd.read_csv(arq, sep=";", encoding="utf-8-sig")
            df_tmp["arquivo_origem"] = arq.name
            raw_frames.append(df_tmp)

        df_raw = pd.concat(raw_frames, ignore_index=True)

        # Normaliza colunas de or?amento quando vierem do export da Aba 5
        if "preco_venda" in df_raw.columns:
            df_base = df_raw.copy()
            df_base["mes_ref"] = pd.to_datetime(df_base.get("data", ""), errors="coerce").dt.strftime("%Y-%m").fillna(datetime.now().strftime("%Y-%m"))
            for col_num in [
                "preco_venda", "custo_materiais_ferragens", "custo_oficina_projeto",
                "mao_de_obra", "frete", "custo_total", "imposto_brl",
                "comissao_vendedor_brl", "lucro_estimado",
            ]:
                df_base[col_num] = pd.to_numeric(df_base.get(col_num, 0.0), errors="coerce").fillna(0.0)

            if "com_nf" in df_base.columns:
                df_base["nf_status"] = df_base["com_nf"].astype(str).str.lower().isin(["true", "1", "sim", "yes"]).map({True: "Com NF", False: "Sem NF"})
            else:
                df_base["nf_status"] = df_base["imposto_brl"].apply(lambda v: "Com NF" if v > 0 else "Sem NF")

            meses_disp = sorted(df_base["mes_ref"].dropna().unique().tolist())
            mes_sel = st.selectbox("Filtrar m?s de refer?ncia", ["Todos"] + meses_disp)
            df_f = df_base if mes_sel == "Todos" else df_base[df_base["mes_ref"] == mes_sel]

            receita_total = float(df_f["preco_venda"].sum())
            mat_total = float(df_f["custo_materiais_ferragens"].sum())
            mo_total = float(df_f["mao_de_obra"].sum())
            frete_total = float(df_f["frete"].sum())
            oficina_total = float(df_f["custo_oficina_projeto"].sum())
            com_total = float(df_f["comissao_vendedor_brl"].sum())
            imp_total = float(df_f["imposto_brl"].sum())
            lucro_total = float(df_f["lucro_estimado"].sum())
            margem_media = (lucro_total / receita_total * 100.0) if receita_total > 0 else 0.0
            qtd_clientes_mes = int(df_f["cliente"].astype(str).str.strip().nunique()) if "cliente" in df_f.columns else len(df_f)

            sub1, sub2, sub3, sub4 = st.tabs([
                "1. Resumo & Clientes",
                "2. Custos (Mat / M.O. / Frete)",
                "3. Fiscal (Com NF vs Sem NF)",
                "4. Tabela & Exportar",
            ])

            with sub1:
                k1, k2, k3, k4 = st.columns(4)
                k1.metric("Receita do M?s", f"R$ {receita_total:,.2f}")
                k2.metric("Lucro L?quido", f"R$ {lucro_total:,.2f}")
                k3.metric("Margem Real", f"{margem_media:.1f}%")
                k4.metric("Clientes no M?s", f"{qtd_clientes_mes}")

                df_res = pd.DataFrame({
                    "Bloco": ["Receita", "Material+Ferragem", "M?o de Obra", "Frete", "Oficina", "Comiss?o", "Imposto", "Lucro L?quido"],
                    "Valor (R$)": [receita_total, mat_total, mo_total, frete_total, oficina_total, com_total, imp_total, lucro_total],
                })
                if HAS_PLOTLY:
                    st.plotly_chart(px.bar(df_res, x="Bloco", y="Valor (R$)", title="Vis?o Geral do Fechamento"), use_container_width=True)
                else:
                    st.bar_chart(df_res.set_index("Bloco"))

            with sub2:
                c1, c2, c3, c4 = st.columns(4)
                c1.metric("Material + Ferragens", f"R$ {mat_total:,.2f}")
                c2.metric("M?o de Obra", f"R$ {mo_total:,.2f}")
                c3.metric("Frete", f"R$ {frete_total:,.2f}")
                c4.metric("Oficina + Comiss?o", f"R$ {(oficina_total + com_total):,.2f}")

                df_custos = pd.DataFrame({
                    "Componente": ["Material + Ferragens", "M?o de Obra", "Frete", "Oficina (Dias)", "Comiss?o Vendedor"],
                    "Valor (R$)": [mat_total, mo_total, frete_total, oficina_total, com_total],
                })
                if HAS_PLOTLY:
                    st.plotly_chart(px.pie(df_custos, names="Componente", values="Valor (R$)", title="Composi??o dos Custos do M?s"), use_container_width=True)
                else:
                    st.dataframe(df_custos, use_container_width=True, hide_index=True)

            with sub3:
                df_nf = df_f.groupby("nf_status", as_index=False).agg(
                    qtd_orcamentos=("preco_venda", "count"),
                    receita=("preco_venda", "sum"),
                    imposto=("imposto_brl", "sum"),
                    lucro=("lucro_estimado", "sum"),
                )
                com_row = df_nf[df_nf["nf_status"] == "Com NF"]
                sem_row = df_nf[df_nf["nf_status"] == "Sem NF"]
                f1, f2, f3 = st.columns(3)
                f1.metric("Com NF (Qtd / Receita)", f"{int(com_row['qtd_orcamentos'].sum())} ? R$ {float(com_row['receita'].sum()):,.2f}")
                f2.metric("Sem NF (Qtd / Receita)", f"{int(sem_row['qtd_orcamentos'].sum())} ? R$ {float(sem_row['receita'].sum()):,.2f}")
                f3.metric("Impostos Provisionados", f"R$ {imp_total:,.2f}")
                st.dataframe(df_nf, use_container_width=True, hide_index=True)

            with sub4:
                st.dataframe(df_f, use_container_width=True, hide_index=True)
                ts_mes = datetime.now().strftime("%Y%m%d_%H%M")
                col_dl, col_html, col_save = st.columns(3)
                col_dl.download_button(
                    "?? Baixar Fechamento (.csv)",
                    data=df_f.to_csv(index=False, encoding="utf-8-sig"),
                    file_name=f"fechamento_mensal_{ts_mes}.csv",
                    mime="text/csv",
                    use_container_width=True,
                )
                col_html.download_button(
                    "?? Salvar Relat?rio (.html)",
                    data=montar_dashboard_html(receita_total, receita_total - lucro_total, lucro_total, margem_media, df_f),
                    file_name=f"relatorio_fechamento_{ts_mes}.html",
                    mime="text/html",
                    use_container_width=True,
                )
                if col_save.button("?? Gravar em fechamento_mensal_mvm.csv", use_container_width=True):
                    df_f.to_csv(CSV_FECHAMENTO, index=False, encoding="utf-8-sig")
                    st.success(f"Salvo em `{CSV_FECHAMENTO.name}`.")
        else:
            st.warning("O CSV importado n?o tem colunas de or?amento (como `preco_venda`). Exporte um or?amento na Aba 5 para usar os 4 pain?is.")



def render_semaforo_margem(preco_praticado: float, preco_sugerido: float, margem_pct: float, margem_alvo_pct: float):
    import streamlit as st
    if preco_sugerido <= 0:
        return
    diff = preco_praticado - preco_sugerido
    if margem_pct >= margem_alvo_pct and diff >= -1.0:
        cor_bg, cor_bd, cor_tx = "#ecfdf5", "#16a34a", "#065f46"
        msg = f"VERDE ? Margem saud?vel ({margem_pct:.1f}% vs alvo {margem_alvo_pct:.1f}%). Pre?o sugerido: R$ {preco_sugerido:,.2f}."
    elif margem_pct >= margem_alvo_pct * 0.75:
        cor_bg, cor_bd, cor_tx = "#fffbeb", "#d97706", "#92400e"
        msg = f"ATEN??O ? Margem abaixo do ideal ({margem_pct:.1f}% vs alvo {margem_alvo_pct:.1f}%). Sugerido: R$ {preco_sugerido:,.2f} (dif. R$ {diff:+,.2f})."
    else:
        cor_bg, cor_bd, cor_tx = "#fef2f2", "#dc2626", "#991b1b"
        msg = f"VERMELHO ? Subir pre?o/lucro! Margem {margem_pct:.1f}% abaixo do alvo {margem_alvo_pct:.1f}%. Sugerido: R$ {preco_sugerido:,.2f}."
    st.markdown(
        f'<div style="background:{cor_bg};border-left:5px solid {cor_bd};color:{cor_tx};padding:10px 14px;border-radius:8px;font-weight:600;margin:8px 0;">{msg}</div>',
        unsafe_allow_html=True,
    )
