# Universal Calculator (DARS) 1.0.0 · Notas da candidata

[English](release-notes.md) · [Testar a demonstração](https://daniloatila.github.io/universal-calculator-dars/candidate/) · [Capturas e primeiros passos](../../../README.pt-BR.md)

**Rascunho para revisão.** Fonte dos pacotes `11c8cfcc8e1c715d3d09fa6a3e32ba7e0c1d2aa8`. A [web](../updater/web-fix/README.pt-BR.md) usa `a2722b8`. Esta candidata não tem tag estável, distribuição em loja ou canal oficial de atualização.

## O que experimentar

- Digite `1/3+1/6` no módulo Padrão e confira o resultado exato. Abra uma prova salva e refaça o cálculo. Compare um investimento de prazo fixo com outro cenário após normalizar as taxas.
- Em Probabilidade, o percentil 90 de uma Bernoulli com probabilidade de sucesso de 0,1 é 0. A inversa usa o primeiro valor que atinge a probabilidade pedida. O risco histórico preserva os limites decimais informados.
- Troque de idioma preservando o significado numérico. Use o teclado para procurar entre 25 módulos. O azul-marinho escuro permanece como padrão. Históricos longos reutilizam linhas que não mudaram.
- Importe um caderno, fórmula ou fluxo com texto corrompido. O aplicativo rejeita UTF-8 inválido. As provas de automação abertas preservam a comparação de resultados e as migrações obrigatórias.
- Use os resultados Rust locais pela CLI e pelos SDKs. O catálogo compartilhado de 191 operações tem [testes separados por cliente](../cli-sdk/README.pt-BR.md).

## Atualização e limites

Salve os documentos e os dados de origem antes de começar. Conserve as provas originais junto das cópias convertidas. Recalcule resultados antigos, especialmente perto dos limites das distribuições. O ensaio de atualização assinada no Windows usou identidade isolada. Os pacotes de revisão são temporários e podem ser recusados pelas proteções do sistema. Veja o [registro por plataforma](../compatibility.pt-BR.md) para distinguir alvos compilados, exercitados e instalados.

A IA é dispensável. A inferência com modelo treinado ainda não foi demonstrada. Consulte os [bloqueios](../release-blockers.json) antes de planejar a versão estável.

A primeira instalação no navegador deixou de anunciar uma atualização de si mesma. O próximo worker relê a escolha de uso offline antes de assumir o controle. Consulte a [validação da atualização web](../updater/web-fix/README.pt-BR.md).
