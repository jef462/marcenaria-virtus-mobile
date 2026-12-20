from pathlib import Path
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

BASE_DIR = Path(__file__).resolve().parent
CSV_FILA = BASE_DIR / "fila_prospeccao_virtus_mobili.csv"
OUT_XLSX = BASE_DIR / "crm_virtus_mobili.xlsx"

COLUNAS_LEADS = [
    "id_lead",
    "prioridade",
    "zona_frete",
    "municipio",
    "bairro_ataque",
    "perfil",
    "nome_contato",
    "whatsapp",
    "instagram_site",
    "regra_frete",
    "status",
    "data_ultimo_contato",
    "valor_estimado_brl",
    "observacao",
]

ZONAS_PADRAO = [
    ("Zona A", "São Bernardo do Campo (Rudge Ramos)", "Frete base / visita técnica gratuita", 1.00, 12000),
    ("Zona B", "São Paulo (Capital)", "Taxa por bairro/CEP + agendamento", 0.90, 18000),
    ("Zona C", "Litoral (Santos / Praia Grande / Guarujá)", "Frete litoral + rota agendada", 0.78, 22000),
    ("Zona D", "Interior (Campinas / Sorocaba / Jundiaí)", "Frete km + ticket mínimo maior", 0.72, 30000),
]


def carregar_leads_iniciais() -> pd.DataFrame:
  if CSV_FILA.exists():
    df = pd.read_csv(CSV_FILA, encoding="utf-8-sig")
  else:
    df = pd.DataFrame(
        columns=[
            "prioridade",
            "zona_frete",
            "municipio",
            "bairro_ataque",
            "perfil",
            "nome_contato",
            "whatsapp",
            "instagram_site",
            "regra_frete",
            "status",
        ]
    )

  for col in COLUNAS_LEADS:
    if col not in df.columns:
      df[col] = ""

  df["prioridade"] = pd.to_numeric(df["prioridade"], errors="coerce").fillna(1).astype(int)
  df["status"] = df["status"].replace("", "Pendente").fillna("Pendente")
  df["id_lead"] = [f"VM-{i+1:04d}" for i in range(len(df))]
  return df[COLUNAS_LEADS]


def estilizar_cabecalho(ws, num_cols: int) -> None:
  fill = PatternFill("solid", fgColor="1F2937")
  font = Font(color="FFFFFF", bold=True, size=10)
  for col_idx in range(1, num_cols + 1):
    cell = ws.cell(row=1, column=col_idx)
    cell.fill = fill
    cell.font = font
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
  ws.row_dimensions[1].height = 26


def main() -> None:
  df_leads = carregar_leads_iniciais()

  wb = Workbook()

  # 1) Aba Leads (operacional diário)
  ws_leads = wb.active
  ws_leads.title = "Leads"
  ws_leads.append(COLUNAS_LEADS)
  for row in df_leads.itertuples(index=False):
    ws_leads.append(list(row))
  estilizar_cabecalho(ws_leads, len(COLUNAS_LEADS))
  ws_leads.freeze_panes = "A2"
  ws_leads.auto_filter.ref = f"A1:{get_column_letter(len(COLUNAS_LEADS))}{max(len(df_leads)+1, 2)}"

  max_row = max(len(df_leads) + 200, 300)
  dv_zona = DataValidation(type="list", formula1='"Zona A,Zona B,Zona C,Zona D"', allow_blank=True)
  dv_perfil = DataValidation(
      type="list",
      formula1='"Arquiteto / Designer,Cliente Final (Chaves/Reforma),Construtora/Corretor"',
      allow_blank=True,
  )
  dv_status = DataValidation(
      type="list",
      formula1='"Pendente,Enviado,Respondeu,Visita,Orçamento,Fechou,Perdido"',
      allow_blank=True,
  )
  ws_leads.add_data_validation(dv_zona)
  ws_leads.add_data_validation(dv_perfil)
  ws_leads.add_data_validation(dv_status)
  dv_zona.add(f"C2:C{max_row}")
  dv_perfil.add(f"F2:F{max_row}")
  dv_status.add(f"K2:K{max_row}")

  larguras = {
      1: 11, 2: 11, 3: 12, 4: 26, 5: 22, 6: 28, 7: 26,
      8: 18, 9: 26, 10: 32, 11: 14, 12: 16, 13: 18, 14: 34,
  }
  for idx, w in larguras.items():
    ws_leads.column_dimensions[get_column_letter(idx)].width = w

  # 2) Aba Resumo (fórmulas dinâmicas para o dia a dia)
  ws_res = wb.create_sheet("Resumo")
  ws_res.append([
      "zona_frete",
      "total_leads",
      "pendentes",
      "enviados",
      "responderam",
      "visitas",
      "orcamentos",
      "fechados",
      "pipeline_brl",
  ])
  for i, (zona, _, _, _, _) in enumerate(ZONAS_PADRAO, start=2):
    ws_res.append([
        zona,
        f'=COUNTIF(Leads!$C$2:$C${max_row},A{i})',
        f'=COUNTIFS(Leads!$C$2:$C${max_row},A{i},Leads!$K$2:$K${max_row},"Pendente")',
        f'=COUNTIFS(Leads!$C$2:$C${max_row},A{i},Leads!$K$2:$K${max_row},"Enviado")',
        f'=COUNTIFS(Leads!$C$2:$C${max_row},A{i},Leads!$K$2:$K${max_row},"Respondeu")',
        f'=COUNTIFS(Leads!$C$2:$C${max_row},A{i},Leads!$K$2:$K${max_row},"Visita")',
        f'=COUNTIFS(Leads!$C$2:$C${max_row},A{i},Leads!$K$2:$K${max_row},"Orçamento")',
        f'=COUNTIFS(Leads!$C$2:$C${max_row},A{i},Leads!$K$2:$K${max_row},"Fechou")',
        f'=SUMIF(Leads!$C$2:$C${max_row},A{i},Leads!$M$2:$M${max_row})',
    ])
  estilizar_cabecalho(ws_res, 9)
  for col_idx in range(1, 10):
    ws_res.column_dimensions[get_column_letter(col_idx)].width = 16

  # 3) Aba Regras_Frete
  ws_frete = wb.create_sheet("Regras_Frete")
  ws_frete.append(["zona_frete", "referencia_base", "regra_frete", "peso_score", "ticket_minimo_brl"])
  for linha in ZONAS_PADRAO:
    ws_frete.append(list(linha))
  estilizar_cabecalho(ws_frete, 5)
  for idx, w in enumerate([12, 38, 36, 12, 18], start=1):
    ws_frete.column_dimensions[get_column_letter(idx)].width = w

  wb.save(OUT_XLSX)
  print(f"OK! Base criada: {OUT_XLSX} ({len(df_leads)} leads importados).")


if __name__ == "__main__":
  main()
  