# Manual Oficial do NitroWin (v0.0.7)

O **NitroWin** é um otimizador completo e **100% reversível** para **Windows 10 e Windows 11**, com monitoramento inteligente em segundo plano e assistente de IA para jogos.

---

## Guia Rápido: Como usar em 3 passos

1. Abra o **NitroWin** (de preferência clicando com o botão direito → *Executar como administrador* para liberar todos os 16 ajustes).
2. Vá em **Otimizar Windows**, escolha o perfil **Equilibrado (Gamer)** ou **Avançado (Máximo)** e clique em **Aplicar Selecionados**.
3. Na barra lateral esquerda, clique em **Ativar Monitoramento** para o Assistente IA vigiar sua RAM e dar prioridade automática aos jogos.
   - *Quer desfazer tudo a qualquer momento?* Aperte **`F9`** ou clique em **Reverter Tudo (F9)**.

---

## 1. Barra Lateral Esquerda (Menu Principal)

| Botão / Elemento | O que faz |
| :--- | :--- |
| **Visão Geral** | Abre o painel principal com o estado do seu PC em tempo real (CPU, RAM, GPU) e atalhos rápidos. |
| **Otimizar Windows** | Abre a lista completa com as 16 otimizações para Windows 10 e 11. |
| **Jogos & Turbo** | Abre sua biblioteca de jogos (Steam, Epic, GOG, etc.) para otimizar e iniciar jogos com prioridade alta. |
| **Assistente IA & Limpeza** | Controla o monitoramento em 2º plano, o modelo de IA local e a limpeza de arquivos temporários. |
| **Ativar / Desligar Monitoramento** | Liga ou desliga o **Assistente IA em segundo plano**. Quando ligado, detecta jogos abrindo, sobe a prioridade na CPU e libera RAM automaticamente. |
| **Encerrar NitroWin** | Fecha completamente o programa (diferente do botão `X` da janela, que apenas minimiza para a bandeja do relógio). |

---

## 2. Aba: Visão Geral

- **Cards de Hardware (Processador, Memória RAM ao vivo, Placa de Vídeo)**: mostram sua configuração real e o uso de RAM atualizado a cada 3 segundos.
- **Liberar RAM Agora**: descarrega imediatamente a memória RAM ocupada por programas ociosos em segundo plano (sem fechar seus aplicativos nem mexer em processos críticos do Windows).
- **Otimizar Windows 10/11**: atalho direto para a aba de otimizações do sistema.
- **Reescanear Hardware**: atualiza a leitura de CPU, RAM, GPU e status de Administrador.
- **Reverter Tudo (F9)**: desfaz todas as alterações feitas pelo NitroWin e restaura o backup do Windows.

---

## 3. Aba: Otimizar Windows

### Perfis Rápidos (seleção automática)
- **Leve**: marca apenas ajustes visuais e de privacidade leves (transparência, animações, Widgets, Bing no Menu Iniciar, Modo de Jogo). Não mexe em energia nem drivers.
- **Equilibrado (Gamer)** *(Recomendado)*: inclui o perfil Leve + desativa gravação em 2º plano (Xbox Game DVR), apps UWP ocultos e ativa o plano **Alto Desempenho**.
- **Avançado (Máximo)**: marca **todas as 16 otimizações**, incluindo ajustes de baixa latência para jogos competitivos (`Win32PrioritySeparation`, `Power Throttling OFF`, `MMCSS`, `HAGS`, `Network Throttling` e Mira 1:1). *Ajustes com a etiqueta **Requer Admin** precisam abrir o NitroWin como Administrador.*

### Botões de Ação
- **Switches individuais**: você pode ligar ou desligar qualquer uma das 16 otimizações antes de aplicar. Cada item mostra o nível de **Impacto** (`Alto`, `Médio`, `Baixo`) e o que ele faz.
- **Aplicar Selecionados**: cria um backup de segurança automático e aplica apenas os ajustes que estão marcados.
- **Reverter Tudo**: restaura todas as chaves de registro e o plano de energia anterior.

---

## 4. Aba: Jogos & Turbo

- **Detectar Jogos**: procura automaticamente seus jogos reais instalados (Steam, Epic Games, GOG, EA, Ubisoft), ignorando launchers e programas comuns.
- **+ Pasta**: permite adicionar manualmente qualquer jogo que não esteja na Steam/Epic escolhendo a pasta dele.
- **Otimizar e Iniciar Jogo**: limpa a RAM, aplica o perfil escolhido e abre o jogo selecionado já com **Prioridade ALTA na CPU**.
- **Analisar e Otimizar com IA**: abre o **Assistente Guiado por IA** para o jogo selecionado:
  1. A IA analisa seu PC, cria backup, libera RAM e aplica o melhor perfil inicial.
  2. Use **Abrir Jogo para Testar** e **Fechar Jogo** para testar o desempenho.
  3. Escolha como ficou nos botões prontos:
     - **Está ótimo! Manter assim e concluir**
     - **Quero mais FPS** (modo competitivo máximo)
     - **Mais Qualidade / Nitidez** (foco em estabilidade de GPU e visual)
     - **Está travando (Stuttering)** (foco em estabilidade e limpeza de processos)
     - **Reverter tudo para o original**
- **Remover da lista**: remove o jogo apenas da lista do NitroWin (não desinstala o jogo do seu PC).

---

## 5. Aba: Assistente IA & Limpeza

### Monitoramento Ativo em Segundo Plano (Modo Turbo)
- **Switch Ativo**: mesmo controle da barra lateral. Quando ligado, mostra em tempo real o uso de RAM, se há um jogo ativo detectado e quantos MB de RAM já foram liberados na sessão.

### Consultor de IA Local (`llama.cpp`)
- **Gerar Recomendação para Meu PC**: analisa sua CPU, RAM, GPU e jogo selecionado e exibe sugestões práticas na caixa de texto. Funciona mesmo sem baixar o modelo (por regras inteligentes) ou com o modelo local se baixado.
- **Baixar Modelo Local (~490 MB)**: baixa uma única vez o modelo `Qwen2.5-0.5B` para `%LOCALAPPDATA%\NitroWin\ai` para ativar decisões locais por IA.
- **Apagar Modelo**: remove o arquivo do modelo baixado para liberar espaço em disco.

### Limpeza de Arquivos Temporários e Órfãos
- **Procurar Arquivos Temporários**: varre as pastas temporárias do Windows (`C:\Windows\Temp` e `%TEMP%`) procurando lixo acumulado que não pertence a programas instalados.
- **Limpar Arquivos Encontrados**: pede confirmação e exclui os arquivos temporários encontrados.

---

## 6. Rodapé, Bandeja do Sistema e Atalhos

- **Atividade ▴ / ▾** (rodapé): expande ou recolhe o histórico detalhado de tudo que o NitroWin executou.
- **Botão `X` da janela**: minimiza o NitroWin para a bandeja perto do relógio do Windows para continuar monitorando em segundo plano.
- **Ícone do Dragão na bandeja do Windows**:
  - **Clique esquerdo**: abre/restaura a janela do NitroWin.
  - **Clique direito**: abre o menu com **Abrir NitroWin** e **Sair (Fechar NitroWin)**.
- **Teclas de Atalho**:
  - **`F9`** ou **`Ctrl + Shift + Z`**: reverte todas as otimizações imediatamente.
