# Ensaio de atualização no Windows

[English](README.md) · [34 cenários](tests.json) · [Resultado físico](physical-upgrade.json) · [Identidade de compilação](physical-provenance.json)

O ensaio usou uma identidade do DARS separada, perfil WebView isolado e dois instaladores NSIS por usuário. A aplicação instalada e os metadados PE informaram primeiro 0.8.99 e depois 0.9.0. O ensaio nativo percorreu a política, a transferência, o registro em disco e a criação do processo por meio de raiz de teste efêmera. A candidata não contém essa raiz. Outra instância do gerenciador leu o bloqueio offline. Após simular interrupção entre a gravação da intenção de instalar e a execução, o ensaio danificou apenas sua própria cópia de estágio. Outra instância recusou essa cópia offline, obteve os bytes autênticos novamente e iniciou o instalador verificado sem rede. A atualização, a desinstalação e a instalação subsequente preservaram os seis documentos locais, incluindo uma prova anterior à correção dimensional, e a preferência OLED. Uma credencial sintética protegida pelo Windows também sobreviveu à atualização e foi removida após a conferência.

O aplicativo calculou 0,1 + 0,2 com resultado exato 3/10 nas três aberturas. Foram observadas zero requisições externas do aplicativo durante esses cálculos. Todos os processos observados da aplicação e do WebView encerraram. O recibo inclui onze consultas locais de status pela interface nativa em cada uma das três aberturas. A medida cobre o status sem raiz de produção. O ensaio autenticado recebeu o manifesto e um instalador de aproximadamente 4,1 MiB duas vezes por loopback, incluindo a recuperação. A latência pública do GitHub fica fora dessa medida.

Para reproduzir, gerar o par de pacotes isolados em uma pasta de artefatos vazia e executar o roteiro abaixo. Ele recusa um produto de teste previamente registrado e confina a instalação a uma nova pasta com espaços e caracteres Unicode no projeto. Usa permissões normais de usuário. Chaves privadas de teste existem somente na memória do ensaio.

~~~powershell
python scripts/distribution/package.py windows-test x86_64-pc-windows-msvc artifacts/objective-07/nsis-upgrade-pair
python scripts/distribution/updater-review-windows.py
cargo test --locked -p dars-desktop --lib updater::
~~~

![DARS instalado após a atualização assinada](updated-dars.png)
