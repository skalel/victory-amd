# Guia do Linux (experimental)

[English](LINUX_GUIDE.md) | [Русский](LINUX_GUIDE.ru.md) | **Português (Brasil)**

O `victory-linux` inicia o VIctory AMD no Linux pelo Proton. É um único arquivo Python e faz no Linux o que o
`VIctory.ps1` faz no Windows: examina o PC, escolhe as configurações, monta o cache de shaders e inicia o jogo, por uma janela
ou pelo terminal.

**Estado: roda no mundo 3D com imagem, a cerca de 15 fps no PC de teste.** O launcher contorna os travamentos aleatórios e o
mundo 3D preto. Uma sessão de 44 minutos passou assim, mas com
[texturas que faltam e oscilam](#texturas-e-luzes). Tudo foi testado em
[um único PC](#o-pc-de-teste): leia os [resultados](#resultados) e os [problemas conhecidos](#problemas-conhecidos) antes de
tentar.

Este repositório e suas releases não contêm conteúdo do jogo. Os arquivos são seus.

## O que é preciso

- Uma AMD RX 6000 ou mais nova, com o driver RADV da Mesa.
- `umu-launcher`. No CachyOS e no Arch: `sudo pacman -S umu-launcher`.
- **GE-Proton**, em `compatibilitytools.d` da Steam. Se não houver nenhum, o umu baixa um. Na experiência de quem testou, os
  outros Protons caem ao compilar os shaders ou ao abrir o mundo 3D.
- Python 3.9 ou mais novo (testado com 3.14) e `lspci` (`pciutils`). Para a janela, GTK 4.10 ou mais novo e PyGObject: no
  CachyOS e no Arch, `sudo pacman -S gtk4 python-gobject`. Os comandos não precisam deles.
- Uma pasta do jogo com um único `.exe`. Se houver mais de um, diga qual:
  `./victory-linux set GameExe=seu_executavel.exe`.
- O `d3dcompiler_47.dll` de 64 bits da Microsoft **do Windows 10**. Muitos jogos da Steam o trazem, e o `setup` procura neles.
  O que o winetricks instala é do Windows 8.1 e não tem `cs_5_1`: com ele, alguns passes do jogo não compilam.

## Primeira execução

1. Extraia o zip da release em uma pasta num SSD e ponha o `victory-linux` (de `release/`) ao lado do `victory.exe`.
2. Rode:

```sh
chmod +x victory-linux
./victory-linux setup                      # cria o prefixo do Proton (uma vez)
./victory-linux set GameDir=/caminho/dos/seus/arquivos
./victory-linux doctor                     # diz o que falta e como resolver
./victory-linux warm                       # monta o cache de shaders (demora na primeira vez)
./victory-linux play
```

Tudo menos o primeiro passo também pode ser feito na janela: `./victory-linux`.

Se o `setup` não achar um compilador que sirva, informe um:
`./victory-linux setup --d3dcompiler /caminho/d3dcompiler_47.dll`.

## A janela

`./victory-linux`, ou `./victory-linux config`, abre a janela. Ela tem as opções do launcher do Windows e grava o mesmo
`victory.ini`. O PLAY inicia o jogo e vira STOP, que encerra o jogo na hora, mesmo travado. O jogo continua quando a janela é
fechada. Output mostra o que o último comando disse (fica em `logs/launcher.log`).

Ela é desenhada pela CPU, para não tirar VRAM do jogo. `GSK_RENDERER` escolhe outro renderizador.

## Comandos

| Comando | O que faz |
|---|---|
| nenhum, `config` | Abre a janela |
| `setup` | Cria o prefixo do Proton, instala o vcrun2022 e o compilador HLSL, e põe no lugar os arquivos que a extração deixou com `\` no nome |
| `doctor` | Confere o PC, os arquivos, o prefixo e o Proton |
| `play` | Completa o cache de shaders e inicia o jogo. `--dry-run` mostra as configurações e para |
| `warm` | Monta o cache de shaders com antecedência |
| `fix-shaders` | Põe o cache de shaders de lado para que seja refeito; rode `warm` em seguida |
| `set CHAVE=VALOR` | Altera o `victory.ini`, o mesmo arquivo do launcher do Windows. Sem nada, mostra o conteúdo |
| `fps` | Taxa de quadros no mundo 3D da última execução (sem menus e carregamento) |

O prefixo é `~/.local/share/victory-linux/prefix`, e o Proton é o GE-Proton mais novo encontrado. `WINEPREFIX` e `PROTONPATH`
escolhem outros. `VKD3D_CONFIG`, `MANGOHUD` e parecidos são repassados.

As pastas podem ficar em qualquer lugar do PC. O Proton roda num contêiner que vê pouco fora da sua home, então o launcher
compartilha com ele a própria pasta e a do jogo. Se uma delas tiver links para arquivos em outro lugar, acrescente esse lugar:
`PRESSURE_VESSEL_FILESYSTEMS_RW=/lugar ./victory-linux`. Uma pasta com `:` no caminho não pode ser compartilhada.

Cada `play` grava `run-*.log`, `settings-*.txt` e `frames-*.csv` em `logs/`. **Write logs**, na janela, ou
`./victory-linux set Logs=Off` desliga isso: nada é gravado e o jogo só diz erros. Numa sessão com os logs ligados, ele
registrou 80 linhas por segundo, e até 2.895 enquanto uma área carregava, cada uma gravada duas vezes; quanto isso custa em
fps não foi medido. O `fps` precisa deles ligados.

## O que muda em relação ao Windows

Os perfis são os do `VIctory.ps1` (v2026.11.30.8). O `release/tests` executa o `Get-Tier` original no PowerShell e compara os
dois. Sobre eles, no Linux:

| Configuração | Por quê |
|---|---|
| `VICTORY_PORT_CONSTANTS=0` | Com o heap gráfico de 32 bits do jogo usado no lugar, o mundo 3D fica [preto](#tela-preta) no PC de teste. O resto da memória dele continua no lugar (`VICTORY_PORT_ALL=1`) |
| `VICTORY_GUARD_ASK=1` | Sem isso o jogo [trava ao acaso](#quedas-aleatórias-travamentos): o runtime torna somente leitura a memória do próprio processo |
| `Upscaler`: Auto é FSR 3 nas RX 6000 | O FSR 4 deixa a [imagem preta](#a-imagem-fica-preta-por-instantes-fsr-4) nelas. Escolhido à mão, ele é mantido |
| `VICTORY_FILE_PHYSICAL=0` | No Wine, uma seção reservada já é um arquivo esparso; um segundo arquivo no disco só acrescenta gravações |
| `d3dcompiler_47=n`, `d3d12,d3d12core=n` | O compilador da Microsoft e o vkd3d-proton, e não os do Wine |
| `MESA_SHADER_CACHE_MAX_SIZE=10G` | A Mesa guarda 1 GB por padrão e descarta o resto: pouco para cerca de 60 mil pipelines |

O que estiver em `Extra` no `victory.ini` vence, por exemplo `./victory-linux set "Extra=VICTORY_SKIP_INTRO=1"`.

Ainda não há: Import Save, Updates nem o mod de resolução e ultrawide. Sem o mod, `Resolution` define só o tamanho
informado à janela; o jogo renderiza no tamanho do próprio perfil (Series S 1080p, Series X 4K).

## O PC de teste

| | |
|---|---|
| CPU | AMD Ryzen 7 5700X, 8 núcleos, 16 threads |
| GPU | AMD Radeon RX 6750 XT, 12 GB (RDNA2, Navi 22). O log do runtime a chama de RX 6700 XT |
| RAM | 24 GB (23,4 GiB utilizáveis) e 23,4 GiB de swap em zram |
| Disco | SSD NVMe, btrfs com `compress=zstd:1` |
| Tela | 1920x1080, 165 Hz |
| Distro | CachyOS (rolling, atualizado em novembro de 2026) |
| Kernel | 7.3.6-3-cachyos, com ntsync |
| Ambiente | Hyprland 0.57.2 (Wayland; o jogo roda no XWayland) |
| Driver | Mesa 26.3.1, RADV |
| Proton | GE-Proton11-15, umu-launcher 1.4.3 |
| `vm.max_map_count` | 1048576 |

## Resultados

2026-11-30, `victory.exe` da release v2026.11.30.4, cache de shaders pronto, sem log do Proton, abertura pulada
(`VICTORY_SKIP_INTRO=1`). O perfil escolhido pelo Auto: qualidade Medium, 1080p Series S, travado em 30, sem geração de quadros.
As execuções 11 a 14 usam os perfis da v2026.11.30.5 no mesmo `victory.exe`; as releases v2026.11.30.5 a v2026.11.30.7 em si não foram executadas aqui. A v2026.11.30.8 foi, na [comparação de upscalers](#a-imagem-fica-preta-por-instantes-fsr-4).

A taxa de quadros conta os quadros com pelo menos 500 draws, o que exclui menus e carregamento. "Aceso" é a parte do meio da
janela que não está preta, medida a cada 20 s no mundo.

| Execução | Perfil | Aceso no mundo | Quadros | Mediana | p10 | Acima de 100 ms | Fim |
|---|---|---|---|---|---|---|---|
| 1 | Windows + `PORT_CBV_PLACE=0`, FSR 3, jogada | não medido (a) | 308 | 22,5 fps | 10,7 | 8,8% | travou aos 62 s |
| 2 | como a 1, `PORT_CONSTANTS=0`, `PORT_ALL=0`, jogada | não medido | 604 | 15,6 fps | 10,1 | 9,6% | travou aos 73 s |
| 3, 4 | como a 2, iniciadas por script | não medido | não gravado | | | | travaram aos 50 s e 136 s |
| 5 | como a 1, script | não medido (a) | 4 | | | | travou aos 32 s |
| 6 | como a 1, script | não medido (a) | 399 | 15,3 fps | 7,9 | 17,8% | travou aos 69 s |
| 7, 8, 9 | como a 1, `GUARD_ASK=1`, script | não medido (a) | 5252, 5119, 5006 | 20,7, 20,5, 20,3 fps | 14,6, 14,3, 14,1 | 2,4%, 2,9%, 2,6% | sem travar em 300 s |
| 10 | como a 7, 100 s | **0%** (7% uma vez) | | | | | |
| **11** | **o do launcher**: `PORT_CONSTANTS=0`, `GUARD_ASK=1`, FSR 4 | 65-100% | 4138 | 15,7 fps | 11,2 | 6,4% | sem travar em 300 s |
| **12** | igual | 43-100%, um 0% (b) | 3398 | 14,4 fps | 9,4 | 12,0% | sem travar em 300 s |
| **13** | igual, FSR 3 | 56-100%, um 0% (b) | 3261 | 14,3 fps | 8,2 | 15,3% | sem travar em 300 s |
| 14 | como a 11, sem `GUARD_ASK=1` | não medido | 19 | | | | travou aos 28 s |
| **15** | o do launcher, `PORT_ALL=0` e mais memória para texturas (c), jogado | não medido | 28925 | 13.8 fps | 9.1 | 15.8% | fechado pelo jogador após 44 min |
| 16 | como a 15, `VICTORY_KEEP_SHOWN=0`, jogado | não medido | 1569 | 12.5 fps | 9.4 | 13.5% | fechado pelo jogador |
| 17 | como a 15, `VICTORY_PORT_DESCRIPTORS=0`, jogado | não medido | 647 | 12.3 fps | 8.4 | 23.2% | fechado pelo jogador |
| 18 | como a 17, `VICTORY_RELAY=0`, jogado | não medido | 748 | 6.3 fps | 5.1 | 100% | fechado pelo jogador |

(a) A execução 10 tem o mesmo perfil da 7 e mostra um mundo preto, então entenda essas taxas como as de quadros pretos. Uma
versão anterior deste guia dava os 20 fps das execuções 7 a 9 como resultado; a imagem do mundo não tinha sido conferida.
(b) Numa tela de carregamento: ali há de 0 a 9 draws por quadro, e o mundo vem depois.

(c) `VICTORY_TEXTURE_MAX=512`, `VICTORY_TEXTURE_ROOM_PERCENT=91`, `VICTORY_TEXTURE_KEEP_PERCENT=84`,
`VICTORY_CARD_ROOM_FOR_TARGETS_MB=1280`.

(`PORT_...` e `GUARD_ASK` são as opções de mesmo nome com o prefixo `VICTORY`.) Os tempos contam desde o início do log, com o
carregamento. Nas execuções 5 a 14 o script apertou Enter na tela inicial e mais nada. Na 3 e na 4 não apertou nada; se alguém
no PC apertou, não foi registrado.

As execuções 11 a 13 passaram por cenas diferentes nos cinco minutos, então não comparam o FSR 4 com o FSR 3. Não há medição
deste PC no Windows. "Aceso" diz que há imagem, não que ela está certa: veja
[texturas e luzes](#texturas-e-luzes).

## Problemas conhecidos

### Tela preta

Com o perfil do Windows sem mudanças, tudo fica preto, inclusive o menu (0% aceso, em várias execuções). Uma opção por vez, no
mundo, por 80 s:

| Mudança | Aceso no mundo |
|---|---|
| `PORT_CBV_PLACE=0` (o menu, porém, fica 99,9% aceso) | 0% |
| `PORT_CBV_PLACE=0`, `PORT_ALL=0` | 0% |
| `PORT_CBV_PLACE=0`, `PORT_CONSTANTS=0` | 95-100% |
| `PORT_CBV_PLACE=0`, `PORT_CONSTANTS=0`, `PORT_ALL=0` | 71-100% |
| `PORT_CONSTANTS=0` | 50-100% |

Com só o heap gráfico de 32 bits no lugar (segunda linha: 1 região, 185 MB), o mundo fica preto; com tudo menos esse heap no
lugar, não fica. Portanto é esse heap, e o launcher não o usa no lugar. Por que a placa não o lê direito através do
vkd3d-proton e do RADV, não se sabe. FSR 3 e FSR 4 não fazem diferença.

### Quedas aleatórias (travamentos)

**7 de 7 execuções no mundo 3D sem `VICTORY_GUARD_ASK=1` travaram** (1 a 6 e 14), cada uma num momento diferente. A imagem
para de vez enquanto o som ambiente continua. O log termina no meio, sem erro, o processo continua vivo e precisa ser
encerrado. Com a opção, que o launcher liga, 6 de 6 execuções de 300 s no mundo não travaram, nem uma sessão de 44 minutos
(execução 15).

O que se viu nas execuções travadas:

- A placa fica ociosa (0% ocupada) e o kernel não registra reset nem travamento da GPU. Sobrava RAM (5 GB na execução 3).
- A memória privada do processo abaixo de 32 MB tinha virado somente leitura, em blocos inteiros de 64 KiB: a pilha da primeira
  thread (`0x20000-0x110000`) e a maior parte do heap do processo (`0x160000-0x260000`). Foi assim em cada uma das 4 execuções
  travadas examinadas (4, 5, 6 e 14) e em nenhuma com a opção.
- Na execução 4, cinco threads estavam no tratador de falhas de escrita do runtime esperando o lock `GUARDS`, duas delas
  interrompidas por uma escrita nesse heap dentro do `RtlReAllocateHeap`. A `victory-submit` e outras quatro `victory-wide`
  esperavam o mesmo lock. Uma `victory-wide` perguntava sobre a faixa `0x0-0xC0000`, e outra sobre `0x0-0x10000`.

De onde vem, pelo código (`guard()` em `crates/victory-gpu/src/watch.rs`): uma faixa cujo primeiro bloco está anotado como
ausente conta como memória do jogo, e o `is_view` não é consultado. O endereço 0 é um desses buracos, e o jogo tem buffers em
endereço nulo. Assim, tudo de `0x0` a `0xC0000`, e além, vira somente leitura. O Wine guarda a primeira pilha e o heap
justamente ali; o Windows os põe em outro lugar. Uma alocação feita com o `GUARDS` tomado falha, e o tratador espera pelo
`GUARDS`. Qual thread segurava o lock não foi visto: esse último passo vem do código.

`VICTORY_GUARD_ASK=1` faz o runtime perguntar sempre. Quanto isso custa em quadros não foi medido. A correção no runtime seria
consultar o `is_view` quando o primeiro bloco está apenas ausente.

### A imagem fica preta por instantes (FSR 4)

**Use FSR 3 nas RX 6000.** Com FSR 4, a imagem 3D fica preta por um quadro do jogo, e depois por segundos; o HUD e o overlay do F3
continuam. O meio da janela foi medido cinco vezes por segundo, na mesma casa, uma sessão de cada, todas com `PORT_ALL=0`:

| Release | Upscaler e opções extras | Imagens vistas | Pretas |
|---|---|---|---|
| v2026.11.30.4 | FSR 4 | 228 | 7 |
| v2026.11.30.4 | FSR 4, `VKD3D_CONFIG=single_queue` | 283 | 2 (e uma com o jogo fechando) |
| v2026.11.30.4 | FSR 4, `single_queue`, `RADV_DEBUG=nodcc,nohiz,zerovram`, `DISABLE_LSFGVK=1` | 311 | 5 |
| v2026.11.30.4 | FSR 4, tudo o que está acima e `RADV_DEBUG=syncshaders` | 207 | 0 (a) |
| v2026.11.30.4 | **FSR 3** | 292 | **0** |
| v2026.11.30.4 | **Off** | 193 | **0** |
| v2026.11.30.8 | FSR 4 | 123 | 10 trechos, 6,7 s de 31 s |
| v2026.11.30.8 | **FSR 3** | 148 | **0** |
| v2026.11.30.8 | **FSR 3**, três sessões, também fora da casa (b) | 788 | **0** |

(a) Terminou antes da parte do percurso de onde vem a maioria dos quadros pretos das duas linhas acima, então não diz nada sobre o `syncshaders`.
(b) Duas delas com `VICTORY_AMBIENT_REFLECT=0` e `VICTORY_AMBIENT=0`: veja [abaixo](#texturas-e-luzes).

Com FSR 4 houve 24 quadros ou trechos pretos em 1152 imagens; com FSR 3 ou Off, nenhum em 1421. As sessões foram curtas (31 a 132 s no
mundo). Um quadro preto tem tantos draws quanto os vizinhos. O `single_queue` custa três quartos dos fps (2,3 fps). As DLLs do FSR da v2026.11.30.4
e da v2026.11.30.8 são iguais byte a byte. Não se sabe se a falha é da DLL, do vkd3d-proton ou do RADV.
Relatos do Windows com FSR 4.1.2 numa RX 6800 XT (#50, #72) não falam disso, o que aponta para o lado do Linux; não é uma
medição. As RX 7000 e 9000 não foram testadas; por isso, nelas o Auto é como no Windows.

### Texturas e luzes

Visto pelo jogador: com `PORT_ALL=1`, rostos dos quais só aparecem os olhos e a boca. Na execução 15 (`PORT_ALL=0`) os rostos
apareceram, com olhos, testas e sobrancelhas que se mexem e uma boca que não se mexe; depois de um tempo, texturas sumiam,
voltavam e apareciam tarde, e luzes mudavam de cor como estrobos. **A causa não é conhecida.**

**Faltam rostos ou outras texturas? Tente `VICTORY_PORT_ALL=0`**: acrescente em **Advanced switches**, na janela (separado por
`;` do que já estiver lá), ou rode `./victory-linux set Extra=VICTORY_PORT_ALL=0`, que substitui o que estiver lá. Os rostos
apareceram nas três sessões com ele em que o jogador falou deles. Faltavam na execução logo antes da 15, cujas configurações não
diferem em mais nada. Então a suspeita é a memória do jogo usada no lugar; o porquê não é conhecido. Isso não cura as texturas
que aparecem tarde, os estrobos nem a boca parada.

Os rostos não faltam por VRAM negada a texturas (uma execução curta sem nenhuma recusa não os tinha), nem pelos shaders
traduzidos que dava para comparar (25.709, traduzidos de novo, são idênticos byte a byte; 1.629 que execuções seguintes criaram
não foram comparados).

Na execução 15 a VRAM ficou cheia na maior parte do tempo (10,7 a 10,9 de 11,5 GB). As recusas de textura vieram em rajadas nos
minutos 2 a 14 e 42 a 44, e não houve nenhuma nos 28 minutos entre elas. Os slots que continuaram mostrando a textura antiga
enquanto a nova não ficava pronta (`VICTORY_KEEP_SHOWN=2`) passaram de cerca de 60.000 a cada dois minutos (minutos 14
a 22) para cerca de 140.000 (minutos 36 a 44).

Num vídeo de 18 segundos da execução 17, a cena fica preta por 4,6 s, em 14 trechos de até 1,1 s, muitas vezes ao lado de estouros de
branco, e uma luz vira vermelha e azul de um quadro do jogo para o outro. Quadros isolados em vermelho ou azul também estão num vídeo da
execução 16. O preto é [do FSR 4](#a-imagem-fica-preta-por-instantes-fsr-4). O vermelho e o azul vêm de vidros e superfícies que reluzem, segundo o
jogador, e também estão lá com FSR 3 e Off: a causa não é conhecida. Foi tentado contra tudo isso, uma execução de cada, com FSR 4, e **nada cura**:

- `VICTORY_KEEP_SHOWN=0` (execução 16): as texturas aparecem tarde a cada giro da câmera, mais que antes.
- `VICTORY_PORT_DESCRIPTORS=0` (execução 17). Com `1`, de 168 a 260 registros de descritores por quadro passam despercebidos e são
  achados depois, se a página deles estiver entre as 16 conferidas de cerca de 280. É uma falha real, e não é esta.
- `VICTORY_RELAY=0` (execução 18), que faz o runtime esperar a placa a cada passo: nenhuma diferença vista, com metade dos fps.
- `VICTORY_AMBIENT_REFLECT=0` e `VICTORY_AMBIENT=0` (v2026.11.30.8, FSR 3): os quadros vermelhos e azuis foram poucos demais para separar as sessões (4, 1 e 0 vermelhos e 2, 4 e 3 azuis, a primeira sem a mudança). Com `VICTORY_AMBIENT=0`, um cômodo ficou quase todo branco.

O pop-in dessas três sessões não é memória recusada às texturas: nenhuma foi. O que dita o ritmo dele não é conhecido.

### Outros

- `no host pipeline library: pipelines are not kept` em todos os logs: a biblioteca de pipelines do runtime não sobe, então só o
  cache do driver guarda os pipelines compilados.
- `textures picked by index: the card has no room for more` aparece logo depois que o mundo carrega, com cerca de 8,4 dos
  11,5 GB do orçamento de VRAM em uso.
- `--proton-log` grava centenas de megabytes por minuto e deixa o jogo lento: nunca meça com ele ligado.

## Como relatar

Com **Write logs** ligado, anexe `run-*.log`, `settings-*.txt` e `frames-*.csv` da mesma execução, a saída de `./victory-linux doctor` e as versões da
distro, do kernel, da Mesa e do Proton. Não anexe conteúdo do jogo nem links para ele.
