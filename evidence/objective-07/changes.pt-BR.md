# Alterações após a 0.6.2

[English](changes.md)

- A aprovação de 95/100 e o histórico revisado entraram na main em `add9525c77ffd41af72f1217616bfa6441e9e840`.
- A branch de revisão acrescentou pacotes nativos, testes de instalação por alvo, inventário de componentes e atualização autenticada com recuperação.
- O CLI passou a exportar e reproduzir registros. O catálogo de capacidades é gerado a partir dos contratos existentes. O SDK inclui pacote WASM, tipos, exemplos e APIs Rust.
- A demonstração em subdiretório usa manifesto instalável e cache por versão. A ativação respeita os clientes abertos e os arquivos necessários; os motores são carregados conforme o uso.
- O projeto preservou os 25 módulos, sete idiomas, perfis adaptativos, padrão azul-marinho escuro e os contratos matemáticos aprovados.
- Permanecem registradas as pendências de RAM física, retenção prolongada, crescimento de provas e intermediários, IA opcional, credenciais comerciais e verificação acústica.

O teste de instalação do arquivo npm em outro projeto revelou que o Vite transformava URLs e deixava os motores de fora. O adaptador do SDK confere e emite os arquivos de runtime. O teste abre os ambientes de desenvolvimento e produção. Uma janela nativa aberta durante a instalação agora consulta o estado local até poder retomar ou tentar novamente. [Consumo do SDK](sdk/verification.json) · [Interface de atualização](web-pwa/native-ui.json)

A auditoria de 7 de dezembro identificou dois avisos RustSec sobre a dependência serde_json. A candidata adotou a versão 1.0.157 e o CI repetiu a verificação. O instalador de ensaio corrigido passou pela atualização completa no Windows físico. [Auditoria](supply-chain/audit.json) · [Atualização](updater/physical-upgrade.json)
