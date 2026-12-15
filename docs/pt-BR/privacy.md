# Onde o DARS processa seus dados

[English](../../PRIVACY.md) · [Comunicar um problema](security-policy.md) · [Escopo da auditoria](../../evidence/objective-08/privacy.pt-BR.md)

Em um perfil novo, o DARS usa o tema azul-marinho escuro, modo offline e Inteligência desativada. A calculadora dispensa conta. Os 25 módulos usam motores Rust locais. Não há modelo de IA embutido, SDK de análise de uso ou pixel de publicidade.

| Atividade | Destino | O que permanece |
| --- | --- | --- |
| Calcular, traçar gráficos, importar ou comparar | Aplicação e workers locais | Estado da sessão. Abrir um arquivo não o compartilha automaticamente. O original permanece no local escolhido. |
| Escolher idioma, tema ou perfil de desempenho | Preferências locais do aplicativo ou navegador | As escolhas persistem até serem alteradas ou até a limpeza dos dados do aplicativo ou site. |
| Salvar, baixar, copiar ou imprimir | Arquivo escolhido, área de transferência ou serviço de impressão | Documentos, provas e exportações podem conter entradas e premissas. Arquivos, histórico da área de transferência, backups e pastas sincronizadas seguem as configurações do aparelho. |
| Abrir a versão web | Servidor estático, inclusive GitHub Pages na demonstração | Requisições comuns expõem metadados da conexão ao servidor. O navegador pode guardar os recursos e consultar novas versões do service worker. A limpeza dos dados do site pode remover recursos offline. |
| Permitir atualizações nativas | Metadados de versões no GitHub e hosts autorizados dos pacotes | O cliente faz requisições GET com versão, canal e destino quando necessário. Mantém localmente estado público assinado, instaladores e registros de recuperação. Não envia documentos, chaves ou cálculos. As raízes oficiais estão vazias nesta candidata. |
| Consultar modelos locais compatíveis | Endereço numérico de loopback e porta revisados | A consulta única de inventário não contém prompt. Uma credencial exige escolha separada. O servidor local segue sua própria política de registros. |
| Pedir proposta ou explicação | Provedor, modelo, finalidade e corpo da requisição revisados | Cada envio exige autorização individual. Provedores externos exigem modo online e controlam o próprio processamento e os registros. A resposta passa por revisão. Só o Rust calcula o resultado. |
| Armazenar chave de API | Sessão nativa ou Gerenciador de Credenciais do Windows por escolha explícita | Credenciais persistentes podem sobreviver à sessão. Remova-as pelas configurações nativas. A interface web não tem operação de leitura das chaves. |
| Reconhecer texto ou usar voz | Reconhecimento local de imagens e serviços de voz compatíveis no dispositivo | O microfone requer permissão explícita. Vozes e reconhecimento variam. Um idioma disponível para download pode ainda não estar instalado. |

Os adaptadores nativos usam rotas fixas para OpenAI, Anthropic e Gemini ou loopback numérico para Ollama, LM Studio e servidores compatíveis. Se o provedor estiver indisponível, a candidata não o substitui automaticamente. Consulte as [rotas dos provedores](../../apps/desktop/src/intelligence.rs) e a [política de rede do atualizador](../../evidence/objective-08/updater/network-policy.json).

Para encerrar uma sessão compartilhada, salve só os arquivos necessários, feche o aplicativo, remova as credenciais salvas e limpe preferências locais, área de transferência e downloads pertinentes. Não apague o estado autenticado para contornar atualizações. A escolha offline controla o tráfego do aplicativo. Serviços independentes do navegador, servidor e sistema operacional seguem suas próprias políticas.
