# Universal Calculator (DARS) — Compute anything. Anywhere.

[Experimentar](https://daniloatila.github.io/universal-calculator-dars/candidate/) · [Manual](docs/pt-BR/user-guide.md) · [Compilar](docs/pt-BR/build.md) · [English](README.md)

O DARS é uma calculadora de Danilo Átila que prioriza o processamento local. Some frações, trace uma função ou compare o custo de dois empréstimos. Abra o **Registro de cálculo** para conferir as entradas, o método e a precisão do resultado. Salve o registro para verificá-lo mais tarde.

**Candidata 1.0.0 em revisão.** A demonstração é uma compilação de desenvolvimento. A distribuição estável, a assinatura de produção e o canal oficial de atualizações continuam fechados. [Relatório](evidence/objective-08/REPORT.pt-BR.md) · [Evidências por plataforma](evidence/objective-08/compatibility.pt-BR.md)

![Laboratório de gráficos no tema padrão azul-marinho](docs/images/objective-08/pt-BR/graph-lab.png)

## Experimente em um minuto

1. Abra o módulo **Padrão**, escolha a saída exata, digite `1/3+1/6` e pressione Enter. Confira a fração `1/2` e sua prova.
2. Pressione Ctrl+K ou ⌘K e procure pelo módulo de gráficos. Consulte os valores individuais junto ao gráfico.
3. Abra o [exemplo financeiro](https://daniloatila.github.io/universal-calculator-dars/candidate/?demo=finance). Confira o período, a moeda e a convenção da taxa antes de alterar as premissas.

O perfil novo usa azul-marinho escuro e um módulo selecionado. Os motores são carregados sob demanda. A calculadora dispensa conta e IA. Entre os sete idiomas está o árabe, com leitura da direita para a esquerda. A troca do idioma da interface preserva a notação de origem.

## Escolha o ambiente

| Objetivo | Ferramentas | O que conferir |
| --- | --- | --- |
| Avaliar uma expressão ou resolver um sistema | Padrão, Científica, Álgebra, Cálculo, Álgebra Linear, Geometria e Matemática Discreta | Frações exatas, domínios, convergência e indicação de aproximações |
| Comparar valores ao longo do tempo | Financeira, Investimentos, Empréstimos, Tributos, Negócios e Comparador de Cenários | Moeda, capitalização, datas, arredondamento e limites das estimativas brasileiras de 2026 |
| Explorar um modelo | Estatística, Probabilidade, Simulação, Otimização, Física e Engenharia, laboratórios de gráficos e de dados | Amostra e população, unidades, semente aleatória, tolerâncias e dados ausentes |
| Trabalhar com representações | Programador, Conversor e Data e Hora | Largura da palavra, dimensões, fusos e horários locais ambíguos |
| Reutilizar um cálculo | Caderno Matemático, Estúdio de Fórmulas e Estúdio de Automação | Dependências, operações registradas e reprodução por versão |

| Aritmética exata | Premissas financeiras |
| --- | --- |
| ![Padrão](docs/images/objective-08/pt-BR/standard.png) | ![Financeira](docs/images/objective-08/pt-BR/financial.png) |
| **Examinar dados** | **Reutilizar uma fórmula** |
| ![Dados](docs/images/objective-08/pt-BR/data-lab.png) | ![Estúdio de Fórmulas](docs/images/objective-08/pt-BR/formula-studio.png) |

## Executar localmente

Consulte as [instruções por plataforma](docs/pt-BR/distribution.md) para os pacotes temporários de revisão. Verifique a arquitetura, o hash, a procedência e a política do sistema. Para compilar a fonte revisada, consulte os [pré-requisitos](docs/pt-BR/build.md). Com o Rust instalado, comece pela CLI.

```sh
cargo run --locked --release -p dars-cli -- "1/3+1/6"
cargo run --locked --release -p dars-cli -- proof "1/3"
```

A CLI, o SDK Rust e o cliente TypeScript compartilham um catálogo de 191 operações. A interface web também gerencia cadernos, fórmulas e fluxos. Consulte o [guia de integração](docs/pt-BR/cli-sdk.md) para escolher o contrato e tratar erros. Não é preciso instalar pacotes de um registro público do DARS.

## Confiança e limites

- O Rust calcula os resultados. Consulte as [convenções matemáticas](docs/pt-BR/mathematics.md) antes de interpretar aproximações ou estimativas. Os exemplos financeiros têm finalidade educativa.
- Salve o trabalho antes de fechar. A [política de privacidade](docs/pt-BR/privacy.md) explica preferências, recursos offline, exportações e requisições opcionais. A Inteligência é experimental, vem desativada e [aguarda validação com modelo treinado](evidence/objective-08/intelligence/README.pt-BR.md).
- [Arquitetura](docs/pt-BR/architecture.md) · [Desempenho](evidence/objective-08/benchmarks.json) · [Reprodução](evidence/objective-08/reproduction.pt-BR.md) · [Regressões](evidence/objective-08/regression.pt-BR.md) · [Segurança](docs/pt-BR/security-policy.md)
- [Contribuir](docs/pt-BR/contributing.md) · [Código de conduta](docs/pt-BR/code-of-conduct.md) · [Suporte](docs/pt-BR/support.md) · [Manutenção](docs/pt-BR/maintenance.md) · [Roteiro](docs/pt-BR/roadmap.md) · [Histórico](docs/pt-BR/changelog.md) · [Missão original](PROJECT_SPEC.md)

[Apache 2.0](LICENSE) · [Avisos de terceiros](docs/pt-BR/third-party-notices.md) · [SBOM](evidence/objective-08/security-audit/components.cdx.json)
