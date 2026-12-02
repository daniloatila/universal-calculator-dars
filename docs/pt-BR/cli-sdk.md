# Linha de comando e SDKs

[English](../cli-sdk.md) · [Exemplo JavaScript](../../sdk/javascript/README.pt-BR.md)

Compile com `cargo build --locked --release -p dars-cli`. Consulte `dars --help`, `dars --version` e `dars capabilities`. O catálogo no esquema 1 lista módulos e operações disponíveis. Os cálculos funcionam localmente.

| Comando | Entrada e saída |
| --- | --- |
| `dars eval -` | Expressão Standard em UTF-8 pela entrada padrão, limitada a 4 KiB. Frações exatas permanecem em texto. |
| `dars proof "1/3"` | Registro com a entrada original e a Calculation Proof. Redirecione a saída para um arquivo. |
| `dars tool -` ou `dars tool-record -` | Pedido do módulo no esquema 1, até 24 KiB. O segundo comando guarda a entrada para reprodução. |
| `dars replay -` | Recalcula um registro de até 256 KiB e compara a prova. Registros divergentes ou de outra versão retornam erro explícito. O arquivo original permanece sob controle de quem chama. |
| `dars dataset SETTINGS_JSON` ou `dataset-replay DESCRIPTOR_JSON` | Fonte selecionada pela entrada padrão, com paginação opcional `--page OFFSET LENGTH`. O Rust controla o orçamento de recursos. |
| `dars standard-record EXPRESSÃO BINDINGS_JSON` | Formato existente do motor Standard com vínculos de valores explícitos. |

```powershell
dars proof "9007199254740993+1/3" > fracao.json
Get-Content -Raw -Encoding utf8 fracao.json | dars replay -
```

Os resultados e erros matemáticos saem como JSON em stdout. Erros de uso vão para stderr. Códigos de saída 0, 1 e 2 correspondem a sucesso, rejeição da entrada ou do cálculo e uso incorreto. Ctrl+C interrompe o processo em primeiro plano. Os fluxos gráficos, o microfone, a IA e as credenciais do sistema pertencem ao aplicativo.

## Rust e Python

Use os crates locais como dependências por caminho. `dars_core::evaluate` retorna `Evaluation` com textos exatos, aproximação certificada ou erro tipado. `evaluate_value_record_json` recebe expressão e vínculos. `dars_universal::evaluate_tool_json` recebe um pedido JSON no esquema 1 e gera prova ou erro estável. Consulte exatidão, precisão, tolerância e arredondamento na prova. Gere a documentação da API com `cargo doc --locked -p dars-core -p dars-universal --no-deps`.

Em Python, `subprocess.run` e `json.loads` permitem usar o CLI sem instalar um módulo nativo. Preserve os valores exatos como texto ou use `fractions.Fraction`. Bindings nativos aumentariam a matriz de plataformas e versões do interpretador. Nesta candidata, Python é opcional e o contrato é o subprocesso.

Execute o exemplo Rust com `cargo run --locked -p dars-core --example exact-proof`. O pacote do navegador inclui um exemplo interativo em `example.html` e um exemplo tipado em `example.ts`.
