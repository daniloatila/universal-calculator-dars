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

## Contrato de integração da versão 1.0.0

Use o executável, os dois crates Rust, o pacote do navegador e os recursos dos workers da mesma compilação. O [catálogo do esquema 1](../../schemas/cli-capabilities-v1.json) lista 191 operações em 22 motores. Math Notebook, Formula Studio e Automation Studio combinam esses motores no aplicativo. Use o par `module` e `operation` para identificar a operação. Consulte o catálogo antes de usar uma operação nova. Verifique `schema`, `engine_version` e `algorithm_version` ao importar um registro. Alterações no algoritmo ou na entrada podem invalidar a reprodução. Guarde a entrada e a prova originais para consulta histórica. A compatibilidade entre versões do motor não é garantida.

| Entrada | Contrato |
| --- | --- |
| Standard | `eval` devolve `exact` em texto quando disponível. `proof` inclui metadados de reprodução. Preserve frações e inteiros grandes como texto, evitando a conversão para Number do JavaScript. |
| Universal | `input` sempre contém texto. Operações com objetos exigem JSON codificado nesse texto. Nove métodos de Optimization recebem uma expressão e `linear_program` recebe JSON codificado. As opções aceitam texto, booleanos ou inteiros seguros. |
| Arquivo | Use `dataset` com os bytes da fonte. Os limites de admissão são 16 MiB, 200.000 linhas, 64 colunas e 1.200.000 células. O orçamento de memória pode impedir a importação de um arquivo menor. |
| Sessão do SDK | No navegador cada sessão aceita uma solicitação ativa. Outra solicitação simultânea pode causar `queue_full`. AbortSignal cancela o trabalho. Chame `close()` em um bloco finally. `listCapabilities()` informa os limites de entrada e execução. |

O limite habitual de entrada dos módulos é de 4 KiB. A comparação de cenários financeiros aceita 18 KiB dentro do limite total de 24 KiB da requisição do CLI. Os erros em JSON trazem um `code` estável. Uma codificação inválida pode gerar `invalid_encoding`, um operando fora do domínio pode gerar `domain` e uma probabilidade sem representação adequada pode gerar `limit`. Um método numérico inconclusivo pode devolver uma prova. Confira o estado do resultado antes de usar o valor. Aproximações podem divergir nos últimos dígitos entre plataformas. Resíduo, precisão de trabalho ou tolerância isolados não certificam um intervalo de erro. Use um limite explícito ou os extremos racionais do intervalo quando disponíveis.

### Clientes independentes

Em um aplicativo Rust, defina dependências por caminho para `crates/dars-core` e `crates/dars-universal` desta cópia do repositório ou para os dois crates locais descompactados. Os resultados deste exemplo são `27021597764222980/3` e `1000/3` mm.

```rust
fn main() {
    let value = dars_core::evaluate_json("9007199254740993+1/3");
    println!("{value}");
    let request = r#"{"schema":1,"module":"converter","operation":"convert","input":"1/3","options":{"from":"m","to":"mm"}}"#;
    println!("{}", dars_universal::evaluate_tool_json(request));
}
```

O [guia do pacote para navegador](../../sdk/javascript/README.pt-BR.md) descreve o arquivo local e o plugin do Vite. Este exemplo tipado é executado no navegador com os recursos dos workers disponíveis. Em JavaScript puro, remova a importação e a anotação de tipo.

```ts
import { openSession, type CalculationProof } from '@dars-calculator/sdk';

const session = openSession();
try {
  const proof: CalculationProof = await session.execute({
    schema: 1, module: 'optimization', operation: 'bisection',
    input: 'x^2-2', options: { lower: '0', upper: '2' },
  });
  const solution = JSON.parse(proof.result);
  if (solution.status === 'converged') console.log(solution.point, solution.residual);
} finally {
  session.close();
}
```

Para Python, disponibilize o executável no PATH ou informe o caminho completo.

```python
import json, subprocess
from fractions import Fraction

process = subprocess.run(["dars", "eval", "-"], input=b"1/3+2/7", capture_output=True, timeout=5)
process.check_returncode()
assert Fraction(json.loads(process.stdout)["exact"]) == Fraction(13, 21)
```

Os [testes dos consumidores independentes](../../scripts/objective-08/cli-sdk/) exercitam as 191 operações pelo CLI, pelos crates Rust empacotados e pelo SDK para navegador.
