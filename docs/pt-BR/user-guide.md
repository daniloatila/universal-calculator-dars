# Manual do usuário do DARS

[English](../en/user-guide.md) · [Instalação](distribution.md) · [Suporte](support.md)

## Primeiro cálculo

1. Abra a calculadora **Padrão**. Em **Expressão**, digite `1/3+2/7` e pressione Enter ou escolha **Calcular**.
2. Selecione **Exato**. O resultado é `13/21`. A representação decimal mostra essa fração arredondada.
3. Abra **Registro de cálculo** e confira a expressão digitada, a expressão normalizada, o método e a exatidão. **Baixar JSON** salva uma cópia local. **Abrir JSON local** exibe um registro salvo para consulta. O recálculo é uma ação separada.
4. Experimente `1/0`. Leia o erro, corrija o denominador e calcule novamente. Esc limpa o editor. Use Tab para chegar aos controles e Enter ou Espaço para ativar botões.

Nas configurações, escolha o idioma e a aparência. O tema azul-escuro é o padrão em um perfil novo. Também há opções clara, OLED e do sistema. Em português brasileiro, use `root(-32;5)` porque a vírgula separa os decimais. Em inglês, use `root(-32,5)`. Ambos resultam em `-2`. Digite os números sem separadores de milhares. [Sintaxe, memória e atalhos](standard.md)

## Escolha um módulo

Pressione Ctrl+K ou ⌘K quando a busca de módulos estiver disponível e digite parte do nome ou da descrição. Em uma janela estreita, use também o seletor de módulos.

| Objetivo | Módulos |
| --- | --- |
| Calcular, resolver ou derivar | Padrão, Científica, Álgebra, Cálculo, Álgebra Linear |
| Trabalhar com formas, conjuntos, bits, unidades ou calendários | Geometria, Matemática Discreta, Programador, Conversor, Data e Hora |
| Examinar fluxos de caixa, parcelas e premissas | Financeira, Investimentos, Empréstimos, Tributos, Negócios |
| Investigar medidas e incertezas | Estatística, Probabilidade, Simulação, Otimização, Física e Engenharia, Laboratório de gráficos, Laboratório de dados |
| Combinar ou repetir cálculos | Caderno Matemático, Estúdio de Fórmulas, Estúdio de Automação |

## Seis exemplos práticos

### 1. Compare variâncias amostral e populacional

Em **Estatística**, escolha a descrição da amostra e digite `1 2 3 4 5`. A média e a mediana valem 3. A variância amostral vale 2,5. Ative a opção de população e calcule novamente. A variância passa a 2 porque o denominador muda de 4 para 5. Guarde essa opção com o registro.

### 2. Verifique um intervalo e uma raiz

Em **Probabilidade**, selecione a distribuição normal padrão com média 0 e desvio padrão 1. Informe x igual a 0. A probabilidade acumulada e a de sobrevivência valem 0,5. A densidade é de aproximadamente 0,39894 por unidade de x.

Em **Otimização**, selecione a bisseção e digite `x^2-2` com limites 0 e 2. A raiz aproximada após a convergência é 1,41421356. Confira o estado e o resíduo. No **Laboratório de gráficos**, trace a mesma expressão e observe os dois cruzamentos. O intervalo escolhido isola a raiz positiva. Uma curva desenhada não comprova continuidade.

### 3. Converta uma medida preservando a fração

No **Conversor**, digite `1/3` e selecione metros para milímetros. O valor exato é `1000/3` mm. Ao converter temperaturas, use escalas absolutas para leituras e unidades de diferença para variações. Um aumento de 18 graus Fahrenheit corresponde a um aumento de 10 graus Celsius.

### 4. Compare dois cenários fictícios

Em **Financeira**, selecione juros compostos. Informe capital de 1000, taxa por período de `0,01`, dois períodos e moeda BRL. O montante é 1020,10. Escolha **Guardar para comparar**, altere somente a taxa para `0,02`, calcule novamente e salve a alternativa. No comparador de cenários, escolha o primeiro como referência e o segundo como alternativa. O segundo montante é 1040,40, um aumento de 20,30. Confira a métrica, a moeda, a periodicidade e o arredondamento. Uma métrica incompatível ou uma porcentagem indefinida exige revisão. Os dados são fictícios.

### 5. Importe um CSV pequeno localmente

Salve as três linhas abaixo em UTF-8 com o nome `amounts.csv`.

```csv
id,amount
001,1.25
002,2.50
```

Abra o **Laboratório de dados**, escolha o arquivo e inspecione-o. Escolha vírgula como delimitador, ponto como separador decimal e a primeira linha como cabeçalho. Mantenha `id` como texto e defina `amount` como decimal. Confira os zeros iniciais do identificador e a soma de 3,75. Verifique as contagens antes e depois das transformações. Para abrir em planilhas, prefira o CSV protegido. O CSV literal preserva textos semelhantes a fórmulas. Para reprodução, guarde os bytes originais junto com a receita ou a prova. O resultado armazenado de uma fórmula de planilha pode estar desatualizado.

### 6. Repita um cálculo mantendo as unidades

No **Estúdio de Fórmulas**, selecione a fórmula de velocidade constante incluída no aplicativo. Informe distância de 10 m e tempo de 2 s. Execute e confira 5 m/s. A versão identifica a definição usada na execução gravada. No **Caderno Matemático**, carregue o exemplo financeiro, calcule, altere uma taxa e confira quais células dependentes precisam de recálculo. No **Estúdio de Automação**, abra um exemplo e revise as entradas e saídas antes de **Executar**. A prova exportada pode conter os próprios dados do fluxo. Use exemplos fictícios para compartilhar resultados.

## Uso offline e recuperação

- **Operação** mostra o perfil de desempenho, o diagnóstico local, a central de privacidade e o modo offline. Na web, abra os módulos e idiomas desejados enquanto houver conexão e confirme que reabrem offline antes de viajar. O navegador pode descartar arquivos em cache. O aplicativo empacotado inclui seus próprios recursos de cálculo.
- **Cancelar cálculo** interrompe o trabalho pendente. **Suspender módulo** libera recursos e pode preservar um rascunho na sessão. **Encerrar módulo** descarta o estado mantido. Baixe o que precisa guardar antes de encerrar, recarregar, fechar o aplicativo ou aceitar uma atualização.
- DARS Intelligence é opcional. Antes de calcular, confira a expressão, as operações e as unidades propostas. A explicação do provedor fica separada do resultado Rust. Caso autorize uma solicitação, confira o destino e o conteúdo a enviar. Os exemplos deste manual funcionam sem provedor.
- Se um arquivo falhar, preserve o original e confira formato, codificação, tamanho e versão de origem. Um registro aberto pode descrever um cálculo histórico. Para verificar um registro compatível, use a [reprodução pelo CLI](cli-sdk.md) com o formato de reprodução do próprio CLI. A prova do navegador e esse formato têm estruturas distintas.

[Convenções matemáticas](mathematics.md) · [Perfis e ciclo de vida](operations.md) · [Arquitetura](architecture.md)
