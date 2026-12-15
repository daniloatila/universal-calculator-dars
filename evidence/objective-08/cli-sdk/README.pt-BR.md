# Auditoria do CLI e dos SDKs empacotados

[English](README.md) · [API e exemplos](../../../docs/pt-BR/cli-sdk.md) · [Primeira execução](first-round.json) · [Identidade das fontes](identity.json)

**As 191 operações do catálogo, em 22 motores**, foram executadas no CLI de produção para Windows, em um cliente Rust independente e no SDK empacotado para navegador. Uma requisição válida por operação verifica a integração. A [auditoria matemática](../mathematical-audit/README.pt-BR.md) confere cálculos de referência separadamente.

| Verificação | Evidência |
| --- | --- |
| Catálogo | Os [191 identificadores](catalog.json) coincidem com o esquema do CLI e o catálogo web. Inicialmente, o SDK rejeitava nove expressões de otimização com `invalid_input`. O catálogo corrigido permite expressões nesses métodos e mantém JSON codificado na programação linear. |
| CLI | O [contrato de comandos](cli/verification.json) cobre argumentos, entrada padrão UTF-8 limitada, erros de uso, frações exatas em texto, reprodução, provas alteradas e versões históricas. O teste de sinal POSIX não se aplica ao Windows. |
| Rust | O [cliente externo](sdk/rust.json) descompactou os crates locais, verificou a revisão Git e a licença Apache, conferiu as 82 dependências do registro com o lock do projeto e reproduziu as 191 provas do CLI. A compilação dos pacotes pelo cliente ocorreu offline. |
| JavaScript | A [verificação do pacote](sdk/verification.json) instalou o arquivo local offline com scripts de instalação desativados. Exercitou workers de mesma origem, cancelamento e recuperação, um hospedeiro independente sem chamadas ao atualizador e Vite em desenvolvimento e produção. Os hashes dos 45 arquivos emitidos coincidiram. O controle de integridade rejeitou um arquivo modificado intencionalmente na instalação temporária. |
| TypeScript | O [cliente estrito](sdk/browser.json) compilou o exemplo distribuído e um segundo cliente com TypeScript 5.9.3. Executou ambos em Chromium, carregou 22 módulos WASM, serializou e leu 191 provas e registrou zero requisições externas. O exemplo devolveu `27021597764222980/3`. |

A comparação no navegador verifica resultados e metadados selecionados da prova, incluindo unidades, domínio, versão e campos de erro. O SDK pode complementar os metadados de transferência. Valores numéricos em resultados JSON aproximados admitem erro relativo de 10⁻¹⁰ sem piso absoluto. Houve diferenças em 30 campos numéricos, com discrepância relativa máxima inferior a 1,38 × 10⁻¹⁵. O recibo registra todos os campos diferentes. Resultados exatos precisam coincidir.

A [primeira execução](first-round.json) em `f2cbb57` e a [segunda](prior-22526c6/identity.json) em `22526c6` produziram os mesmos hashes para o CLI, o pacote npm e os vetores de requisição. A árvore de fontes Rust permaneceu idêntica. Cada crate inclui a própria revisão, o que alterou o hash de cada pacote. A correção em `11c8cfc` alterou as fontes Rust, o CLI, o pacote npm e os vetores de provas. A [comparação](identity.json) registra os dois conjuntos de entradas. As descrições das 191 operações permaneceram iguais. Não houve publicação em registros.

**A primeira execução do cliente Rust durante as correções decimais falhou.** Na normal padrão em [−1, 1], o cliente devolveu 0,6826894921098856 e o CLI recompilado devolveu 0,6826894921370861. O diretório compartilhado de compilação ainda listava as fontes antigas e omitia o novo módulo de consultas decimais. O [teste do cliente](../../../scripts/objective-08/cli-sdk/rust.py) agora compara os 85 arquivos Rust empacotados sob `src/` com as fontes locais e compila cada execução em um diretório temporário novo. Ao repetir a bateria completa, todas as provas do CLI coincidiram sob a mesma exigência de igualdade exata.

## Reprodução

Use PowerShell 7.4 ou superior em uma cópia com fontes commitadas, ferramentas do projeto, dependências, Chromium local e módulos WASM gerados. O script compila o CLI em modo release, confere o catálogo, compila o SDK, empacota os dois crates, gera a documentação Rust e executa os clientes. Grava os dados gerados em `artifacts/objective-08/` e `target/`, além de atualizar os recibos do CLI e dos SDKs nesta pasta.

```powershell
pwsh -NoProfile -File scripts/objective-08/cli-sdk/verify.ps1
```

Com os [recibos matemáticos](../mathematical-audit/README.pt-BR.md) disponíveis, `python -B scripts/objective-08/cli-sdk/identity.py` confere os objetos Git e os hashes dos pacotes e vetores de provas das compilações em revisão. O histórico local precisa conter as revisões registradas. O navegador usado foi Chromium no Windows. Outras combinações de plataforma exigem evidência própria.
