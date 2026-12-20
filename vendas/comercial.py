from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent

BAIRROS_ATAQUE = [
    # Prioridade 1 — Zona A (ABC Paulista: seu quintal, margem máxima)
    (1, "Zona A", "São Bernardo do Campo", "Rudge Ramos", "Frete base / visita gratuita", "Entregas novas e reformas (base Virtus Mobili)"),
    (1, "Zona A", "São Bernardo do Campo", "Jardim do Mar", "Frete base / visita gratuita", "Alto padrão e novos prédios"),
    (1, "Zona A", "São Bernardo do Campo", "Baeta Neves", "Frete base / visita gratuita", "Verticalização forte e famílias"),
    (1, "Zona A", "São Bernardo do Campo", "Nova Petrópolis", "Frete base / visita gratuita", "Apartamentos recém-entregues"),
    (1, "Zona A", "Santo André", "Bairro Jardim", "Frete base / visita gratuita", "Concentração de arquitetos e alto padrão"),
    (1, "Zona A", "Santo André", "Campestre", "Frete base / visita gratuita", "Ciclo forte de entrega de chaves (53 a 160m²)"),
    (1, "Zona A", "Santo André", "Vila Assunção", "Frete base / visita gratuita", "Reformas e médio/alto padrão"),
    (1, "Zona A", "Santo André", "Vila Gilda", "Frete base / visita gratuita", "Ticket alto e procura por planejados"),
    (1, "Zona A", "São Caetano do Sul", "Cerâmica", "Frete Zona A / ticket alto", "Bairro planejado com entregas recentes"),
    (1, "Zona A", "São Caetano do Sul", "Santa Paula", "Frete Zona A / ticket alto", "Médio/alto padrão consolidado"),
    (1, "Zona A", "São Caetano do Sul", "Barcelona", "Frete Zona A / ticket alto", "Boa densidade de reformas residenciais"),
    # Prioridade 2 — Zona B (SP Capital: volume + ticket alto)
    (2, "Zona B", "São Paulo", "Moema", "Taxa por bairro + agendamento", "Alta em vendas de alto padrão"),
    (2, "Zona B", "São Paulo", "Vila Mariana", "Taxa por bairro + agendamento", "Imóveis novos (cozinha, closet, painel)"),
    (2, "Zona B", "São Paulo", "Vila Clementino", "Taxa por bairro + agendamento", "Perfil semelhante à Vila Mariana"),
    (2, "Zona B", "São Paulo", "Itaim Bibi", "Taxa por bairro + agendamento", "Ticket muito alto / arquitetos"),
    (2, "Zona B", "São Paulo", "Pinheiros", "Taxa por bairro + agendamento", "Entregas recentes e reformas rápidas"),
    (2, "Zona B", "São Paulo", "Jardins", "Taxa por bairro + agendamento", "Alto padrão / projetos completos"),
    (2, "Zona B", "São Paulo", "Brooklin", "Taxa por bairro + agendamento", "Muitos lançamentos entregando chaves"),
    # Prioridade 3 — Zona C (Litoral: mobília completa / veraneio)
    (3, "Zona C", "Santos", "Gonzaga", "Frete litoral + rota fechada", "Apartamentos de veraneio e moradia"),
    (3, "Zona C", "Santos", "Boqueirão", "Frete litoral + rota fechada", "Reformas e troca de mobília"),
    (3, "Zona C", "Santos", "Ponta da Praia", "Frete litoral + rota fechada", "Alto padrão na orla"),
    (3, "Zona C", "Praia Grande", "Canto do Forte", "Frete litoral + rota fechada", "Mobília completa para temporada"),
    (3, "Zona C", "Praia Grande", "Guilhermina", "Frete litoral + rota fechada", "Forte demanda de apartamento inteiro"),
    (3, "Zona C", "Guarujá", "Pitangueiras", "Frete litoral + rota fechada", "Segundo imóvel / reforma rápida"),
    (3, "Zona C", "Guarujá", "Enseada", "Frete litoral + rota fechada", "Casas e apartamentos maiores"),
    # Prioridade 4 — Zona D (Interior: só com ticket mínimo maior)
    (4, "Zona D", "Campinas", "Cambuí", "Frete km + ticket mínimo", "Alto padrão e projetos fechados"),
    (4, "Zona D", "Campinas", "Taquaral", "Frete km + ticket mínimo", "Condomínios e casas completas"),
    (4, "Zona D", "Sorocaba", "Campolim", "Frete km + ticket mínimo", "Polo de alto padrão na região"),
    (4, "Zona D", "Jundiaí", "Bairros Nobres / Condomínios", "Frete km + ticket mínimo", "Casa inteira / cozinha + dormitórios"),
    (4, "Zona D", "São José dos Campos", "Jardim Aquarius / Urbanova", "Frete km + ticket mínimo", "Ticket alto para diluir deslocamento"),
]

def main() -> None:
    linhas = []
    for prio, zona, cidade, bairro, frete, motivo in BAIRROS_ATAQUE:
        for perfil in ("Arquiteto / Designer", "Cliente Final (Chaves/Reforma)"):
            linhas.append({
                "prioridade": prio,
                "zona_frete": zona,
                "municipio": cidade,
                "bairro_ataque": bairro,
                "perfil": perfil,
                "motivo_foco": motivo,
                "regra_frete": frete,
                "nome_contato": "",
                "whatsapp": "",
                "instagram_site": "",
                "status": "Pendente",
            })

    df = pd.DataFrame(linhas)
    out_fila = BASE_DIR / "fila_prospeccao_virtus_mobili.csv"
    df.to_csv(out_fila, index=False, encoding="utf-8-sig")
    print(f"OK! Atualizado: {out_fila.name} ({len(df)} linhas de ataque prontas em {len(BAIRROS_ATAQUE)} bairros).")

if __name__ == "__main__":
    main()
