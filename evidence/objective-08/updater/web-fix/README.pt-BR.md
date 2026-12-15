# Correção da web após a revisão dos pacotes

[English](README.md) · [Alteração](https://github.com/daniloatila/universal-calculator-dars/commit/a2722b8a5c0390441436f0a4c7748c14be114ad3) · [CI](https://github.com/daniloatila/universal-calculator-dars/actions/runs/49416428515) · [Demonstração de desenvolvimento](https://daniloatila.github.io/universal-calculator-dars/candidate/)

## Dois problemas reproduzidos

1. **Aviso indevido na primeira instalação.** Em um contexto novo do WebKit, o primeiro worker podia aparecer como controlador no estado `installed`, sem antecessor ativo. O código usava a presença de um controlador como sinal de atualização. Em cinco de seis [telas pequenas no WebKit](../../accessibility/short-screen.pt-BR.md) o painel apareceu sem substituto em espera. A página corrigida verifica se existe uma geração ativa e outro worker instalado. As mensagens acionam a conferência do estado. O código observa os workers em instalação e em espera sem duplicar observadores.
2. **Escolha tardia do modo offline.** O substituto lia a política durante a instalação. O controlador anterior podia receber a opção offline depois dessa leitura. O Chrome retornou `offline: false` na nova geração apesar da confirmação anterior. O [controle e as repetições](comparison.json) registram a falha com os arquivos exatos da versão anterior. O substituto agora relê a preferência antes da ativação. A política também é conferida nas solicitações de recursos adiados. Uma política ilegível impede novas buscas. O navegador ainda controla as próprias verificações de atualização do worker. O teste não enviou entradas pessoais.

As correções atingem o registro no navegador e seu worker. A versão empacotada pula o registro web. As [evidências dos pacotes](../../compatibility.pt-BR.md), os testes no Windows físico e as medições prolongadas permanecem ligados a `11c8cfc`. A correção web é `a2722b8`. A diferença no produto envolve os dois arquivos do navegador e seu teste de distribuição. Os 22 arquivos WASM eram idênticos nas duas árvores web hospedadas. Uma futura versão estável ainda requer nova compilação, assinaturas e conferência dos arquivos efetivamente distribuídos.

## Validação e limites

[Chrome](chrome.json), [Edge](msedge.json), [Firefox](firefox.json) e [WebKit](webkit.json) exercitaram a migração da 0.9.1 com geração incompleta, outra aba ativa, exportação de prova, escolha do modo offline após a instalação do substituto, releitura da política pelo novo controlador, uso offline de uma operação financeira visitada e primeira abertura em perfil limpo. O Chrome também passou pela [transição entre compilações 1.0.0](cache-transition.json) partindo da demonstração anterior. Há sobreposição nas verificações. O [transporte assinado de teste](ci-frontend/binding.json) repetiu a [consulta automática](ci-frontend/after.json) e a [nova tentativa durante bloqueio](ci-frontend/periodic.json) com os arquivos exatos dessa interface.

A [revisão da interface](ux/README.pt-BR.md) usou os arquivos descompactados da publicação. A [pré-validação](pages-preflight.json) e a [conferência pública](public-publish.json) coincidiram nos 114 arquivos. Há [confirmação pelo navegador](public-demo.json) e [captura real](public-demo.png). A [publicação anterior](../web-pwa/public-publish.json) continua identificável. O endereço é de desenvolvimento.

A [repetição na Apple](apple/README.pt-BR.md) confirmou as quatro sequências do XCTest nos simuladores de iPhone 16e e iPad Air, incluindo Safari. Também registra os tempos esgotados no toque pelo WebDriver e uma sessão indisponível nesse protocolo. Os métodos têm coberturas distintas. Nenhum confirma suporte em aparelho físico.

## Repetir sem publicar

Use as dependências dos testes assinados do [guia de reprodução](../../reproduction.pt-BR.md), as árvores históricas do Pages no Git e uma cópia descompactada de `cf873b8224921ead42032a205f4af5ec05d19c5e:candidate` no diretório de referência. Use uma cópia limpa da branch de evidências. O teste que baixa a compilação original exige um artefato ainda disponível no Actions. A comparação dos hashes usa as árvores do Git. Recompilar muda a identidade do pacote.

```powershell
$web = 'a2722b8a5c0390441436f0a4c7748c14be114ad3'
$baseline = 'artifacts/objective-08/pages-091'
$env:DARS_BROWSER_CHANNEL = 'chrome'
python -B evidence/objective-08/updater/web-pwa/test-exact.py $web 49416426242 $baseline --web-fix
python -B evidence/objective-08/updater/web-pwa/verify-cache-transition.py --web-fix
node scripts/objective-08/ux/short-screen.mjs --original
node scripts/objective-08/ux/short-screen.mjs
python -B scripts/objective-08/web-comparison.py $baseline
```

Para conferir a versão online, use a [sonda do navegador](../../../../scripts/distribution/probe-demo.mjs) com o SHA da fonte, o digest do arquivo com prefixo e uma pasta de saída separada. O [verificador dos arquivos](../web-pwa/record-live.py) recebe o registro de publicação e `--web-fix`. A conferência exige que o Pages ainda aponte para a publicação registrada.
