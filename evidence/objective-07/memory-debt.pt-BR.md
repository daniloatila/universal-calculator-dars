# Memória da Standard e desempenho no Windows

**Dívida aberta.** A meta original é menos de 100 MB de RAM física incremental em modo básico. Esta medição usa o executável da 0.6.2 aprovada e o da 0.9.0 de revisão no mesmo computador e WebView2 158.0.4370.61. A tabela usa MiB (1.048.576 bytes). O JSON preserva os valores em bytes, amostras por fase e metadados de cada execução. [Protocolo original](../objective-02/revision-02/memory-debt.pt-BR.md) · [Par medido](windows/physical-benchmark.json)

| Mediana em repouso, MiB | 0.6.2 | 0.9.0 |
| --- | ---: | ---: |
| Residente privada da árvore | 115,98 | 115,10 |
| Commit privado da árvore | 256,54 | 255,66 |
| Soma dos working sets | 410,29 | 409,50 |
| Soma das páginas residentes compartilháveis | 294,30 | 294,41 |
| RAM física em uso no sistema, repouso menos controle | -74,08 | 59,19 |

No par medido, a Standard exibiu o primeiro resultado em 820 ms e 764 ms. As medianas da latência de interface foram 33.09 ms e 33.87 ms. A utilização em repouso correspondeu a 0.91% e 1.22% de um núcleo lógico. Os processos da aplicação e seus descendentes encerraram nas duas execuções.

O working set pode contar a mesma página compartilhada em vários processos. O commit privado inclui memória que pode estar fora da RAM. A diferença entre a RAM física em uso antes e depois de abrir a Standard inclui as demais aplicações e o cache do sistema. O ensaio cobre abertura, uso, minimização, restauração e encerramento. Retenção por horas, crescimento de provas e valores intermediários, e carga sustentada de workers continuam pendentes. [Medições](benchmarks.json)

## Repetição independente

Os três pares partiram de perfis novos no mesmo computador. Os dois primeiros pares usaram entradas de produto equivalentes no Windows. O terceiro foi medido após a atualização de segurança de serde_json. As variações entre sessões limitam a interpretação de diferenças pequenas. [D8](windows/run-46948675318/physical-benchmark.json) · [C168](windows/run-46953742937/physical-benchmark.json) · [50deaef](windows/physical-benchmark.json) · [Git](provenance/windows-runtime-revisions.json)

| Sessão | Residente privada da Standard | RAM física em uso no sistema, repouso menos controle |
| --- | ---: | ---: |
| 1 · 0.6.2 | 114,46 MiB | 149,12 MiB |
| 1 · 0.9.0 | 114,21 MiB | 170,99 MiB |
| 2 · 0.6.2 | 115,61 MiB | 216,97 MiB |
| 2 · 0.9.0 | 117,33 MiB | 216,20 MiB |
| 3 · 0.6.2 | 115,98 MiB | -74,08 MiB |
| 3 · 0.9.0 | 115,10 MiB | 59,19 MiB |
