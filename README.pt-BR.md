# HabitFlow — Português

Rastreador de hábitos local-first em Python puro (zero dependências), versão 1.0.0.

## Instalação

```bash
pip install -e .
```

## Uso

```bash
export HABITFLOW_TODAY=2026-12-30   # opcional: fixa o "hoje" (testes/demos)
habitflow --file meus-habitos.json add "Ler" --target 5 --category estudo
habitflow --file meus-habitos.json checkin "Ler"
habitflow --file meus-habitos.json list
habitflow --file meus-habitos.json stats
habitflow --file meus-habitos.json export --format html --output relatorio.html
```

Comandos: `add`, `list`, `show`, `checkin`, `uncheck`, `archive`, `unarchive`,
`delete --yes`, `stats`, `export`, `import`. Códigos de saída: 0 sucesso,
1 erro de domínio, 2 erro de uso. Check-in em data futura é rejeitado;
datas inexistentes (ex.: 2026-02-29) são rejeitadas. Arquivo corrompido nunca
é sobrescrito — o HabitFlow avisa e preserva o arquivo. Detalhes completos,
arquitetura e formato de dados: ver `README.md` (inglês).
