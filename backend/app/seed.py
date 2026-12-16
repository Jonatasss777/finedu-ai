"""Dados iniciais: categorias padrão para todo novo usuário e dados de exemplo da conta demo."""
from datetime import date, timedelta
from sqlalchemy.orm import Session

from . import models

CATEGORIAS_PADRAO = [
    ("Salário", "receita", "💼"), ("Trabalho extra", "receita", "🧑‍💻"),
    ("Moradia", "despesa", "🏠"), ("Alimentação", "despesa", "🛒"), ("Transporte", "despesa", "🚌"),
    ("Lazer", "despesa", "🎬"), ("Apostas", "despesa", "🎲"),
    ("Renda fixa", "investimento", "🏦"), ("Ações", "investimento", "📈"),
]


def criar_categorias_padrao(db: Session, usuario: models.Usuario) -> dict[str, models.Categoria]:
    cats = {}
    for nome, tipo, icone in CATEGORIAS_PADRAO:
        c = models.Categoria(nome=nome, tipo=tipo, icone=icone, usuario_id=usuario.id)
        db.add(c)
        cats[nome] = c
    db.flush()
    return cats


def _mes_atras(hoje: date, n: int, dia: int) -> date:
    m, a = hoje.month - n, hoje.year
    while m < 1:
        m, a = m + 12, a - 1
    return date(a, m, min(dia, 28))


def popular_conta_demo(db: Session, usuario: models.Usuario) -> None:
    """Gera 6 meses de transações, metas com aportes e uma simulação para apresentar o sistema."""
    cats = criar_categorias_padrao(db, usuario)
    hoje = date.today()
    for n in range(5, -1, -1):
        lanc = [
            ("Salário", "Salário", 3200 + 50 * (5 - n), 5),
            ("Freelance", "Trabalho extra", 400 + 60 * (n % 3), 14),
            ("Aluguel", "Moradia", 1200, 6),
            ("Mercado", "Alimentação", 480 + 30 * (n % 4), 10),
            ("Ônibus e app", "Transporte", 210 + 15 * (n % 2), 12),
            ("Streaming e cinema", "Lazer", 140 + 25 * (n % 3), 18),
            ("Aposta esportiva", "Apostas", max(0, 150 - 30 * (5 - n)), 20),
            ("Tesouro Selic", "Renda fixa", 300, 7),
            ("ETF BOVA11", "Ações", 150, 7),
        ]
        for desc, cat, valor, dia in lanc:
            d = _mes_atras(hoje, n, dia)
            if valor <= 0 or d > hoje:
                continue
            c = cats[cat]
            db.add(models.Transacao(descricao=desc, valor=valor, data=d, tipo=c.tipo, categoria_id=c.id,
                                    usuario_id=usuario.id))

    metas = [("🛡️", "Reserva de emergência", 6000, [800, 700, 600]), ("💻", "Notebook novo", 5000, [1500, 1200, 900]),
             ("✈️", "Viagem de intercâmbio", 12000, [1000, 800])]
    for icone, titulo, alvo, aportes in metas:
        m = models.Meta(titulo=titulo, icone=icone, valor_alvo=alvo, prazo=hoje + timedelta(days=365),
                        usuario_id=usuario.id)
        db.add(m)
        db.flush()
        for i, v in enumerate(aportes):
            db.add(models.AporteMeta(valor=v, data=_mes_atras(hoje, len(aportes) - i, 8), meta_id=m.id))

    db.add(models.SimulacaoInvestimento(tipo_investimento="Tesouro Selic / CDB (~10% a.a.)", valor_mensal=300,
                                        anos=5, taxa_mensal=0.008, total_investido=18000,
                                        total_final=round(sum(300 * 1.008 ** k for k in range(60)), 2),
                                        usuario_id=usuario.id))

    # Sprint VI: orçamentos de exemplo. A partir do dia 12 do mês, Alimentação aparece estourado e Transporte em atenção
    for cat, limite in (("Alimentação", 450), ("Transporte", 250), ("Lazer", 300), ("Moradia", 1600)):
        db.add(models.Orcamento(categoria_id=cats[cat].id, valor_limite=limite, usuario_id=usuario.id))
