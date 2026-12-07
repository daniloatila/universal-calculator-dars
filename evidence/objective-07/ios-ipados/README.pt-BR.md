# iPhone e iPad

Os pacotes de dispositivo e de simulador usam o identificador `io.github.daniloatila.dars` e têm iOS 17 como versão mínima. O simulador e o dispositivo usam binários de plataforma diferentes. [Compilação](../../../scripts/distribution/ios.sh) · [Inspeção dos pacotes](signing-structure.py)

## Aplicativo nativo e Safari

O reensaio de 7 de dezembro instalou o pacote ARM64 original de simulador do commit `c1685da` no iPhone 16e e no iPad Air de 11 polegadas (M3), ambos com o simulador 26.2 em Apple silicon. Os dois abriram o aplicativo, exibiram a calculadora em azul escuro e permitiram encerrá-lo e desinstalá-lo. O Vision leu Standard, Result, Expression e Decimal nas duas telas, além de History no iPad. Cada captura do aplicativo é independente da captura do Safari no mesmo dispositivo. [Recibo do reensaio](replay-47831802778/replay.json) · [Aplicativo no iPhone](replay-47831802778/iPhone-simulator.png) · [Aplicativo no iPad](replay-47831802778/iPad-simulator.png)

O Safari 26.2 dos dois simuladores carregou o frontend de produção por loopback. Na primeira execução do WebDriver, o clique na tecla 6 deixou o campo vazio e o resultado em 0 em ambos. As capturas comprovam a exibição da página no Safari. [Safari no iPhone](replay-47831802778/safari-iPhone.json) · [Safari no iPad](replay-47831802778/safari-iPad.json) · [WebDriver da Apple](https://developer.apple.com/documentation/webkit/testing-with-webdriver-in-safari)

## Assinatura, permissões e documentos locais

O IPA de dispositivo contém um executável ARM64 para iPhoneOS. O IPA original inspecionado está sem assinatura Mach-O e sem perfil de provisionamento embutido. O executável ARM64 do simulador possui assinatura ad hoc. Instalação em hardware, confiança do sistema, TestFlight e distribuição na App Store dependem de comprovação própria de assinatura e de dispositivo ou loja. [Inspeção dos pacotes originais](signing-structure-46953742937.json) · [Requisitos de distribuição da Apple](https://v2.tauri.app/distribute/app-store/)

Os dois Info.plists originais declaram iPhone e iPad, sem chaves de descrição de uso, exceções de App Transport Security, tipos de documento registrados ou compartilhamento de arquivos habilitado. A política de conteúdo do aplicativo limita conexões à própria origem. A interface permite escolher um JSON de comprovante pelo seletor web e exportá-lo por download local de um Blob. O seletor nativo Arquivos e a ida e volta pelo menu de compartilhamento permanecem sem teste nesses simuladores. Suspensão sob pressão de memória, proteção de dados em hardware e remoção de armazenamento pelo sistema exigem testes próprios. [Configuração do Tauri](../../../apps/desktop/tauri.conf.json) · [Importação e exportação](../../../apps/web/src/calculation-proof-panel.tsx) · [Testes de offline e RTL no navegador](../web-pwa/README.pt-BR.md)
