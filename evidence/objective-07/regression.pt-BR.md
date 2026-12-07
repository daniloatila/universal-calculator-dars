# Regressão da candidata de desenvolvimento 0.9.0

[English](regression.md) · [Registro dos testes em JSON](tests.json)

O Chrome instalado 158.0.8127.108 passou nos 272 testes de `50deaef`. Os pares de arquivo e título coincidem com os 272 da suíte anterior. A execução registrou zero falhas, testes ignorados ou resultados instáveis. O Node passou nos 123 testes. [Relatório local](integrated-audit/browser.json) · [Suíte anterior](../objective-06/revision-02/browser.json)

Os ensaios locais do navegador e de formatos usaram a candidata `50deaef`. A CLI e os três pacotes do SDK foram construídos em `b7dcb5d`. A única diferença entre essas duas revisões no Git é o ensaio de distribuição `smoke.py`. O Chrome instalou offline o tarball npm com prefixo SHA-256 `a31c2b18de92`, conferiu os 45 arquivos e carregou os motores sob demanda. Os dois arquivos Rust contêm serde_json 1.0.157. [SDK](sdk/verification.json) · [CLI](cli/verification.json) · [RustSec](supply-chain/audit.json)

## Verificações herdadas

A versão aprovada 0.2.2 registrou 602 verificações em dez suítes. O registro de 0.9.0 identifica o comando ou a execução correspondente de cada suíte. Os casos de Chrome no Windows e de Node nesta tabela também integram as respectivas suítes ampliadas. [Registro original](../objective-02/revision-02/tests.json) · [Definições das suítes](../objective-03/regression.pt-BR.md) · [Correspondência atual](tests.json)

| Suíte de origem | Casos | Evidência na candidata |
| --- | ---: | --- |
| Rust Padrão e valores estruturados | 16 | 10 testes do Padrão e 6 de valores estruturados |
| Oráculo da CLI Padrão | 157 | Referência Python com Fraction e Decimal |
| Oráculo do WASM estruturado | 291 | Referência Python independente, com precisão de 180 dígitos |
| Paridade da CLI com o WASM | 20 | Resultados nativos e WASM correspondentes |
| Node | 57 | Incluídos nos 123 testes aprovados do Node |
| Chrome no Windows | 27 | Incluídos nos 272 testes aprovados do navegador |
| Web offline e idiomas sob demanda | 10 | Ensaio offline da compilação de produção |
| WebView2 do aplicativo Windows | 17 | 17 aprovados no executável hospedado executado localmente no WebView2 |
| Credenciais no Windows | 2 | Limites de entrada e gravação, leitura e remoção de uma credencial de teste |
| Recursos nativos do Windows | 5 | Sensores, contadores indisponíveis, ociosidade, bateria e origem local |

As 602 verificações da base têm resultados registrados por fonte no JSON, e 602 posições foram verificadas em `50deaef`. Os 17 casos WebView2 passaram no executável hospedado `5cdb3289824b` da revisão `50deaef`. O aplicativo exibiu 25 módulos e executou cinco exemplos financeiros e sete científicos offline. O ensaio de atualização verificou seis documentos, a preferência OLED e uma credencial sintética. [WebView2](windows/physical-regression.json) · [NSIS](updater/physical-upgrade.json) · [c1685da](tests-c1685da.json)

## Matemática, finanças e dados

| Suíte aprovada | Verificações esperadas |
| --- | ---: |
| Matemática avançada, independentes / CLI e WASM | 2.355 / 305 |
| Finanças, casos independentes | 577 |
| Comparação de cenários financeiros, independentes / CLI e WASM / reprodução das provas | 84 / 84 / 79 |
| Reprodução de simulação em blocos | 36 |
| Grupos corretivos do Data Lab / comparações CLI e WASM | 23 / 31 |
| Chromium hospedado / testes herdados de Node | 272 / 122 |

O verificador Ubuntu em `50deaef` reproduziu todas as contagens numéricas da tabela, passou nos 272 testes de Chromium e nos 123 testes de Node. A CLI verificou SIGINT e o SDK passou após a instalação offline do tarball. O recibo de CI informa a conclusão individual de cada job. Os resultados da rodada anterior permanecem no arquivo de `c1685da`. [Ubuntu](integrated-audit/regression.json) · [CI](integrated-audit/source-ci.json) · [c1685da](integrated-audit/regression-c1685da.json)

Na candidata local, 108 receitas financeiras válidas reproduziram 306 projeções de campos. O oráculo dimensional, ajustado apenas para a versão esperada do motor, validou 17 planos e rejeitou os 13 inválidos. Os testes de importação preservaram a prova original armazenada em 0.6.1 e o resultado histórico anterior à correção dimensional. O Data Lab migrou explicitamente um registro v1 e conferiu os hashes do original e da reprodução. A CLI devolveu `historical_record` para uma prova de motor antigo e `proof_mismatch` para uma prova atual alterada. [Oráculos financeiros e dimensionais](integrated-audit/current-formats.json) · [Casos do navegador](tests.json) · [CLI](cli/verification.json)

## Idiomas, modo offline e recuperação

Os 25 módulos cobriram as 42 transições direcionadas entre sete idiomas. As 1.050 comparações se distribuem em 420 de matemática, 210 de finanças, 294 de ciência e 126 de produtividade. O painel de IA verificou separadamente as mesmas 42 transições. As entradas e os resultados canônicos dos 420 casos matemáticos corresponderam à referência histórica. Os ensaios atuais de finanças e ciência comparam provas entre idiomas. Em produtividade, os testes validam o registro da fórmula, do fluxo ou do caderno e conferem a presença dos módulos na matriz anterior. [Recibo do navegador](integrated-audit/browser.json) · [Método de comparação](../objective-06/revision-01/collect-browser.py)

Os cinco exemplos financeiros e os sete científicos funcionaram offline. Os fluxos de finanças, negócios, estatística e ciência terminaram e reproduziram seus históricos. Um worker de produção travado atingiu o prazo, foi encerrado e permitiu novo cálculo na mesma aba. [Navegador e automação](integrated-audit/browser.json) · [Hashes das provas científicas offline](tests.json) · [Regressão do worker](../../apps/web/tests/worker.spec.ts)

## Cobertura e distribuição

A carga LLVM no Ubuntu em `50deaef` cobriu 6.823/7.107 (96,00%) linhas científicas e 6.068/6.239 (97,26%) linhas financeiras. A referência científica aprovada cobriu 6.823/7.107 (96,00%), incluindo Otimização em 906/967 (93,69%). A suíte financeira de 0.4.1 cobriu 6.038/6.208 (97,26%). O ensaio financeiro ampliado compara, abaixo, as linhas instrumentadas e os casos que efetivamente as exercitam. [Cobertura atual](integrated-audit/regression.json) · [0.6.2](../objective-06/revision-02/coverage.json) · [0.4.1](../objective-04/revision-01/coverage.json)

Dois ensaios no Windows reproduziram os totais por arquivo do Ubuntu. As duas revisões compartilharam 6.128 posições únicas de código instrumentadas, e todas as 5.972 posições anteriormente cobertas continuaram cobertas. A contagem do LLVM por arquivo inclui registros de funções que se sobrepõem, o que explica a diferença para o total de posições únicas. As 31 novas linhas instrumentadas estão em `finance/mod.rs`. A carga original cobriu duas. Ao acrescentar o teste existente de transferência (110 solicitações, 108 válidas e 306 projeções escalares), o ensaio local cobriu mais 28 e chegou a 6.068/6.239 (97,2592%). O Ubuntu repetiu a carga ampliada em `107939e` e também cobriu 6.068/6.239 (97,26%), com contagens idênticas nos 12 arquivos financeiros. A linha nova que ficou sem cobertura devolve `ResourceBudget` na linha 163. [Comparação por posição e cargas de teste](integrated-audit/finance-coverage-comparison.json)

Os quatro navegadores locais passaram pelo ensaio de atualização entre versões, falha de arquivo, exportação e cálculo financeiro offline. O Chrome também instalou e abriu a PWA. Nove verificações adicionais no Chrome usaram os mesmos bytes que o CI Linux forneceu ao Pages e uma geração anterior compilada no Windows. Na origem pública, o fluxo de demonstração terminou, 21 × 2 retornou 42 e o SHA-256 do service worker correspondeu ao da distribuição. O relatório do atualizador identifica o método e os limites de cada um dos 34 cenários. O recibo do SDK cobre instalação npm offline, integridade dos arquivos, aplicativo hospedeiro independente e uso em desenvolvimento e produção. [Web/PWA](web-pwa/README.pt-BR.md) · [Publicação](web-pwa/public-publish.json) · [Navegador na origem pública](web-pwa/public-demo.json) · [Atualizador](updater/tests.json) · [SDK](sdk/verification.json) · [Segurança](security.pt-BR.md)
