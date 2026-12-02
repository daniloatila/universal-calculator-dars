# Segurança da distribuição

[English](security.md) · [Modelo de ameaças](threat-model.pt-BR.md) · [Recuperação](key-recovery.pt-BR.md)

No Windows NSIS, a política de bloqueio e o descritor do instalador são autenticados pela cadeia de chaves do canal. O atualizador confere tamanho, hash e assinatura. Antes de iniciar o instalador confere novamente os bytes e mantém o arquivo protegido contra substituição. Um registro local permite recuperar o estado após reinicialização. Trabalho em andamento, exportação e recuperação permanecem acessíveis. [Contrato](update-contract.pt-BR.md) · [Ensaios](updater/)

As chaves públicas de produção dependem de provisionamento próprio. Chaves de ensaio ficam restritas aos testes. A candidata pública não exige atualização do canal estável. Assinatura de código, notarização e atestação de build têm finalidades e raízes de confiança distintas. [Política de assinatura](signing-policy.pt-BR.md)

O CI verifica os arquivos de lock, os hashes das entradas e os artefatos. O inventário inclui licenças, dependências e versões. A auditoria conserva os avisos transitivos. [Cadeia de fornecimento](supply-chain/README.pt-BR.md) · [SBOM](sbom/components.cdx.json)

A publicação futura de política estável exige validação dos bytes finais de cada plataforma, do ciclo de instalação, da identidade de código correspondente e da disponibilidade nas URLs definitivas. A assinatura vem após auditoria e autorização.
