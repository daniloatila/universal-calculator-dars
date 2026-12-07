# Como verificar um artefato candidato

[English](README.md) · [Manifesto de artefatos](../artifact-manifest.json) · [CI do código](../integrated-audit/source-ci.json) · [Guia de distribuição](../../../docs/pt-BR/distribution.md)

Identifique a plataforma, o tipo de pacote, o commit e a execução do Actions. A API do GitHub informa ID, tamanho, digest do arquivo de distribuição e prazo de retenção. O recibo de cada plataforma contém o SHA-256 dos arquivos internos. O coletor confere todos os arquivos e lê a arquitetura pelos cabeçalhos PE, ELF ou Mach-O. O recibo de execução identifica em qual ambiente a instalação ou a atualização foi exercitada.

Para um arquivo com atestação do GitHub, execute `gh attestation verify <arquivo> --repo daniloatila/universal-calculator-dars` e confira o commit, a identidade do workflow e o digest do arquivo na declaração verificada. O job dedicado utiliza a identidade OIDC da compilação da branch de revisão. A política de atualização, a assinatura reconhecida pelo sistema e a notarização possuem autoridades próprias. [Política de assinatura](../signing-policy.pt-BR.md)

O campo `attestation_receipt` de cada pacote nativo atual aponta para a declaração verificada quando a execução, o commit, o nome e o SHA-256 correspondem. Os recibos de pacotes históricos estão em uma lista separada. Use `restore-native.py RUN TARGET [TARGET ...]` para conferir o arquivo baixado e cada item e `verify-native.py RUN` para validar as declarações SLSA com a origem, o workflow hospedado e o emissor OIDC esperados. [Verificador](verify-native.py)

O ensaio do atualizador usa chaves de teste efêmeras e identidade de produto própria. Seus instaladores NSIS locais foram gerados em Windows. O executável de revisão hospedado e o frontend compilado em Linux têm hashes próprios. A ferramenta de compilação, caminhos e metadados podem afetar os bytes produzidos. Cada medição identifica o arquivo efetivamente exercitado. [Entradas do ensaio físico](../updater/physical-provenance.json) · [Publicação no GitHub Pages](../web-pwa/public-publish.json)

Os artefatos de desenvolvimento do Actions têm retenção limitada. Os hashes, referências ao código e resultados dos testes ficam disponíveis nesta branch. A demonstração pública aponta para a candidata na página do projeto. O canal permanente de releases assinadas depende de autorização específica.
