"""Coleta dados do Portal da Transparência de Alagoas (transparencia.al.gov.br)
referentes ao município de Coité do Nóia (IBGE 2702009) e gera CSVs.

Uso:  python coletar.py [ano_inicial] [ano_final]     (padrão: 2015 até o ano atual)

Só usa a biblioteca padrão. Os valores vêm do portal no formato "1.234,56"
e são gravados como número com ponto decimal (1234.56).
"""
import csv
import datetime
import json
import os
import sys
import time
import urllib.parse
import urllib.request

BASE = "https://transparencia.al.gov.br"
CNPJ_PREFEITURA = "12198719000168"
FILTRO_NOME = "COITE DO NOIA"  # identifica os órgãos municipais entre os favorecidos
SAIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dados")
PAGINA = 500


def get(path, **params):
    url = f"{BASE}{path}?{urllib.parse.urlencode(params, doseq=True)}"
    req = urllib.request.Request(url, headers={
        "X-Requested-With": "XMLHttpRequest",
        "User-Agent": "Mozilla/5.0 (dataset-coite-do-noia)",
    })
    for tentativa in range(4):
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:  # rede instável / timeout do portal
            if tentativa == 3:
                raise RuntimeError(f"Falhou: {url}") from e
            time.sleep(3 * (tentativa + 1))


def get_all(path, **params):
    rows, offset = [], 0
    while True:
        d = get(path, limit=PAGINA, offset=offset, **params)
        rows += d.get("rows", [])
        offset += PAGINA
        if offset >= d.get("total", 0):
            return rows


def num(v):
    if v in (None, ""):
        return None
    return float(str(v).replace(".", "").replace(",", "."))


def periodo(ano, campo):
    return {f"{campo}_dti_": f"01/01/{ano}", f"{campo}_dtf_": f"31/12/{ano}"}


def salvar(nome, linhas, colunas):
    caminho = os.path.join(SAIDA, nome)
    with open(caminho, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=colunas, delimiter=";")
        w.writeheader()
        w.writerows(linhas)
    print(f"  -> {nome}: {len(linhas)} linhas")


def repasses(anos):
    """Repasses constitucionais do Estado (ICMS, IPVA, IPI, FUNDEB...) por mês."""
    out = []
    for ano in anos:
        rows = get_all("/repasse/json-repasse-avancada-filtro/",
                       cod_favorecido__in=CNPJ_PREFEITURA, valor="total",
                       visualizar=["ano", "mes", "descricao_tipo_imposto", "cod_tipo_imposto"],
                       **periodo(ano, "data_registro"))
        for r in rows:
            out.append({"ano": r["ano"], "mes": r["mes"],
                        "cod_tipo_imposto": r["cod_tipo_imposto"],
                        "tipo_imposto": r["descricao_tipo_imposto"],
                        "valor": num(r["valor_total"])})
        print(f"  repasses {ano}: {len(rows)}")
    out.sort(key=lambda r: (r["ano"], r["mes"], r["cod_tipo_imposto"]))
    salvar("repasses_constitucionais_mensais.csv", out,
           ["ano", "mes", "cod_tipo_imposto", "tipo_imposto", "valor"])


def favorecidos_municipais(anos):
    """Órgãos municipais de Coité do Nóia que receberam pagamentos do Estado."""
    achados = {}
    for termo in ("COITE", "NOIA"):
        rows = get_all("/despesa/json-despesa-favorecido/", nome_favorecido=termo,
                       data_registro_dti_=f"01/01/{anos[0]}", data_registro_dtf_=f"31/12/{anos[-1]}")
        for r in rows:
            if FILTRO_NOME in r["nome_favorecido"].upper().replace("Ó", "O"):
                achados[r["codigo_favorecido"]] = r["nome_favorecido"].strip()
    achados.setdefault(CNPJ_PREFEITURA, "PREF MUNI COITE DO NOIA")
    return achados


def despesas(anos, favorecidos):
    """Despesas do Estado pagas a órgãos municipais, por ano, órgão estadual e natureza."""
    out = []
    for cnpj, nome in favorecidos.items():
        for ano in anos:
            p = periodo(ano, "data_registro")
            for ug in get_all(f"/despesa/json-despesa-favorecido-ug/{cnpj}/", **p):
                for d in get_all(f"/despesa/json-despesa-favorecido-detalhes/{cnpj}/{ug['ug']}/", **p):
                    out.append({"ano": ano, "cnpj_favorecido": cnpj, "favorecido": nome,
                                "ug": ug["ug"], "orgao_estadual": ug["descricao_ug"],
                                "natureza": d.get("natureza"),
                                "descricao_natureza": d.get("descricao_natureza"),
                                "categoria": d.get("descricao_natureza6"),
                                "subtitulo": d.get("descricao_subtitulo"),
                                "empenhado": num(d.get("total_empenhado")),
                                "liquidado": num(d.get("total_liquidado")),
                                "pago": num(d.get("total_pago"))})
            print(f"  despesas {nome} {ano}: ok")
    salvar("despesas_estado_para_municipio.csv", out,
           ["ano", "cnpj_favorecido", "favorecido", "ug", "orgao_estadual", "natureza",
            "descricao_natureza", "categoria", "subtitulo", "empenhado", "liquidado", "pago"])


def convenios(anos, favorecidos):
    """Convênios do Estado com órgãos municipais, por ano de início e convênio."""
    out = []
    for ano in anos:
        p = periodo(ano, "data_inicio")
        benef = {r["beneficiado"] for r in get_all("/convenio/json-convenios-beneficiados/", **p)}
        for cnpj in sorted(benef & set(favorecidos)):
            for c in get_all(f"/convenio/json-convenios-beneficiados-concedentes/{cnpj}/", **p):
                for d in get_all(f"/convenio/json-convenios-beneficiados-detalhes/{cnpj}/{c['concedente']}/", **p):
                    linha = {"ano_inicio": ano, "cnpj_beneficiado": cnpj,
                             "beneficiado": favorecidos[cnpj],
                             "concedente": c["concedente"],
                             "orgao_concedente": c["descricao_concedente"]}
                    for k, v in d.items():
                        if k in ("data_inicial", "data_final"):
                            continue
                        linha[k] = num(v) if k.startswith(("total", "valor")) else v
                    out.append(linha)
        print(f"  convenios {ano}: ok")
    colunas = ["ano_inicio", "cnpj_beneficiado", "beneficiado", "concedente", "orgao_concedente"]
    for linha in out:
        colunas += [k for k in linha if k not in colunas]
    salvar("convenios.csv", out, colunas)


def main():
    hoje = datetime.date.today().year
    ini = int(sys.argv[1]) if len(sys.argv) > 1 else 2015
    fim = int(sys.argv[2]) if len(sys.argv) > 2 else hoje
    anos = list(range(ini, fim + 1))
    os.makedirs(SAIDA, exist_ok=True)

    print("Repasses constitucionais...")
    repasses(anos)
    print("Órgãos municipais favorecidos...")
    fav = favorecidos_municipais(anos)
    salvar("orgaos_municipais.csv", [{"cnpj": k, "nome": v} for k, v in fav.items()], ["cnpj", "nome"])
    print("Despesas do Estado...")
    despesas(anos, fav)
    print("Convênios...")
    convenios(anos, fav)
    print(f"Pronto. Arquivos em {SAIDA}")


if __name__ == "__main__":
    main()
