# VIctory AMD

[English](README.md) | [Русский](README.ru.md) | **Português (Brasil)**

Um fork da camada de compatibilidade VIctory, do Xbox Series, voltado para AMD Radeon: tempo de quadro estável e launcher de um clique.

Este repositório e suas releases não contêm conteúdo do jogo. Os arquivos são seus.

## Requisitos

| | Mínimo | Recomendado |
|---|---|---|
| GPU | AMD RDNA2 (RX 6000) com mesh shaders | RDNA3 (RX 7000) ou RDNA4 (RX 9000) |
| VRAM | 8 GB | 16 GB ou mais |
| RAM | 16 GB, arquivo de paginação em SSD | 32 GB |
| SO | Windows 10 (64 bits) | Windows 11 |
| Driver | AMD Adrenalin atual | AMD Adrenalin atual |
| Linux | Experimental: veja [LINUX_GUIDE.pt-BR.md](LINUX_GUIDE.pt-BR.md) | |

GPUs NVIDIA e Intel não são suportadas.

## Início rápido

1. Baixe o zip mais recente em [Releases](../../releases) e extraia em uma pasta num SSD.
2. Execute `VIctory Launcher.cmd`.
3. Clique em `...` ao lado de **Game folder** e escolha a pasta da sua própria cópia do jogo: a que tem `seu_executavel.exe` e `MicrosoftGame.config`.
4. Clique em **Warm Shaders** uma vez, espere terminar e clique em **PLAY**.

O launcher detecta a geração da GPU, a VRAM, a RAM e os threads da CPU e escolhe as configurações. Elas ficam em `victory.ini`, ao lado do launcher.

## Linux (experimental)

O `victory-linux` (em [`release/`](release)) inicia o jogo pelo GE-Proton com os perfis do launcher do Windows, por uma janela ou pelo terminal. No único PC testado (CachyOS, RX 6750 XT), ele roda no mundo 3D a cerca de 15 fps. O launcher contorna os travamentos aleatórios e o mundo 3D preto: uma sessão de 44 minutos passou. Rostos, texturas e luzes ainda aparecem errados às vezes. Instalação, PC de teste, resultados e problemas conhecidos estão em [LINUX_GUIDE.pt-BR.md](LINUX_GUIDE.pt-BR.md).

## Opções do launcher

| Opção | Valores | Observações |
|---|---|---|
| Quality | Auto, High, Medium, Low | Auto: High com 16 GB ou mais de VRAM, Medium com 12 GB, Low abaixo disso |
| Resolution | Auto, 1080p, 1440p, 4K | Auto: o tamanho do próprio perfil (Series S 1080p com FSR a partir de 720p, Series X 4K). Outro tamanho: o jogo renderiza nele e ajusta o HUD (mod gratuito VI-Ultrawide, baixado uma vez); nesse caso é usado o upscaler do próprio jogo |
| Console profile | Auto, Series X, Series S | Auto: Series X precisa de 32 GB de RAM e 16 GB de VRAM; caso contrário, Series S |
| Frame rate | Locked 30, Locked 30 + Frame Gen, Uncapped (unstable) | O Frame Gen usa o AMD FidelityFX |
| Ray tracing | Off, Software | Software custa desempenho |
| Window | Borderless, Windowed | |
| F3 overlay at start | Off, On | F3 liga e desliga no jogo em qualquer caso |
| Mouse and keyboard | On, Off | |
| Ultrawide | Off, On | On: em monitor mais largo que 16:9, o mod gratuito VI-Ultrawide é baixado uma vez (com hash conferido) para resolução, campo de visão e HUD corretos |
| Advanced switches | Pares `VICTORY_...=valor` ou `MIMALLOC_...=valor` | Separados por `;` (os valores podem ter espaços); só para testes |

| Botão | O que faz |
|---|---|
| PLAY | Inicia o jogo com as configurações acima |
| Warm Shaders | Monta o cache de shaders com antecedência (uma vez, e depois de atualizações) |
| Fix Shaders | Põe o cache de shaders de lado para que seja refeito; rode Warm Shaders em seguida |
| Import Save | Importa um save de um zip |
| Logs | Abre a pasta `logs` (um log e um arquivo de configurações por execução) |
| Updates | Verifica se há versão nova nas releases deste repositório |

## Controles

Teclado e mouse funcionam quando **Mouse and keyboard**, no launcher, está em On (o padrão). Clique na janela do jogo para ligar o olhar com o mouse.

| Tecla | Ação | Controle |
|---|---|---|
| W A S D | Mover | Analógico esquerdo |
| Mouse | Olhar (F2 ou `~` liga e desliga o olhar com o mouse; Esc solta o cursor) | Analógico direito |
| Botão esquerdo do mouse | Atirar / atacar | RT |
| Botão direito do mouse | Mirar | LT |
| Botão do meio, C, Caps Lock | Olhar para trás / especial | R3 |
| Roda do mouse | Seleção de armas (mova o mouse para escolher) | LB segurado |
| Tab | Seleção de armas | LB |
| Shift | Correr | A |
| Espaço | Pular / escalar / transpor | X |
| R | Recarregar / golpe corpo a corpo | B |
| F | Entrar e sair de veículo | Y |
| Q | Proteger-se / freio de mão | RB |
| Ctrl | Agachar / furtividade / buzina | L3 |
| E, Seta direita | Interagir / falar | Direcional direito |
| M, Seta para cima | Celular | Direcional para cima |
| Z, Seta para baixo | Minimapa / seleção de personagem | Direcional para baixo |
| G, Seta esquerda | Arremessar / contexto | Direcional esquerdo |
| V | Trocar de câmera | View |
| Esc, P | Pausa / mapa | Menu |
| Enter / Backspace | Confirmar / voltar nos menus | A / B |
| I J K L | Olhar (teclas) | Analógico direito |
| F3 | Overlay de FPS e estatísticas | |
| F11 ou Alt+Enter | Liga e desliga a tela cheia sem bordas | |

**Num veículo** (depois de F): W / S aceleram e freiam ou dão ré, segure o botão direito do mouse para mirar, o esquerdo atira, Q é o freio de mão. F de novo para sair.

Um controle também funciona (do tipo Xbox; os de PlayStation, pela emulação de controle de Xbox do DS4Windows).

## Opções avançadas

A caixa **Advanced switches** do launcher recebe pares `CHAVE=valor` separados por `;` (exemplo: `VICTORY_MOUSE_SENS=3;VICTORY_HELPER_PRIORITY=0`). Eles valem mais que o que o launcher define. Alguns úteis:

| Opção | O que faz |
|---|---|
| `VICTORY_MOUSE_SENS=2` | Velocidade do olhar com o mouse (2 é o padrão) |
| `VICTORY_CAR_AIM=RB`, `VICTORY_CAR_FIRE=RT` | Botões que o mouse usa para mirar e atirar num veículo (LB, RB, LT, RT, A, B, X, Y) |
| `VICTORY_HELPER_PRIORITY=0` | Prioridade menor para os threads auxiliares do emulador (pode ajudar com engasgos no áudio em CPUs de 6 a 8 núcleos) |
| `VICTORY_CARD_WINDOW_IDLE_MS=30000` | Por quanto tempo ficam guardadas as cópias sem uso, na GPU, da memória do jogo (menor: menos VRAM) |
| `VICTORY_TEXTURE_KEEP_PERCENT=70` | Guarda menos texturas na VRAM (40-95) |
| `VICTORY_TEXTURE_MAX=512` | Limite do tamanho das texturas (512 ou 1024) |
| `VICTORY_FIDELITYFX_FRAMEGEN=0` / `1` / `4` | Geração de quadros desligada / FSR 3 / FSR 4 |
| `VICTORY_FSR_VERSION=3` | FSR 3 no lugar do FSR 4 |

## Solução de problemas

- **Tela preta ou queda ao iniciar:** atualize o driver AMD e instale o Visual C++ 2015-2022 x64. Veja o `logs\run-*.log` mais recente.
- **Engasgos em áreas novas:** rode **Warm Shaders** de novo. Se a imagem quebrou depois de uma atualização, use **Fix Shaders** e depois **Warm Shaders**.
- **Falta de memória / o jogo fecha:** use o perfil Series S e Quality Low, e confira se o arquivo de paginação está em SSD e gerenciado pelo sistema.
- **Texturas demoram ou aparecem erradas:** baixe Quality um nível; feche outros programas que usam a GPU.
- **Linux, a imagem fica preta por instantes numa RX 6000:** ponha **Upscaler** em FSR 3 (no Linux, o Auto já faz isso).
- **Linux, faltam rostos ou outras texturas:** acrescente `VICTORY_PORT_ALL=0` em **Advanced switches**. Este e os outros problemas conhecidos estão em [LINUX_GUIDE.pt-BR.md](LINUX_GUIDE.pt-BR.md#problemas-conhecidos).
- **Controle de PlayStation não responde:** só controles do tipo Xbox (XInput) são lidos. Use o DS4Windows com emulação de controle de Xbox.
- **Para relatar um erro:** anexe o `run-*.log` e o `settings-*.txt` da mesma execução (botão Logs).

## Créditos

Feito sobre o [Marvisak/VIctory](https://github.com/Marvisak/VIctory) e os forks da comunidade [RAZDA4A-XEN](https://github.com/crossducking/RAZDA4A-XEN), hazza, LibsMQG/hle-d3d12-amd, VIctory-RX7600 e OP-lite. Veja [THIRD-PARTY.md](THIRD-PARTY.md).

## Licença

GPL-3.0, veja [LICENSE](LICENSE). Os binários de terceiros incluídos mantêm as próprias licenças (veja [THIRD-PARTY.md](THIRD-PARTY.md)). Sem afiliação com a Microsoft ou a AMD, nem aprovação delas.
