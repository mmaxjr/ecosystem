# ASCII Ecosystem

Um simulador de vida artificial que roda direto no seu terminal. Criaturas
representadas por caracteres ASCII vagam por uma grade, caçam comida, gastam
energia, **crescem ao longo da vida**, se reproduzem (com mutação) quando
prosperam e morrem de fome quando não conseguem. É seleção natural
acontecendo em tempo real, na sua tela.

Sem dependências externas — só Python 3 (biblioteca padrão) e códigos ANSI
para cor no terminal.

## O que ele faz

- Cada criatura tem **genes**: velocidade (`speed`), raio de visão
  (`vision`) e uma cor (código ANSI 256).
- A cada tick, as criaturas procuram a comida mais próxima dentro do seu
  campo de visão e se movem em direção a ela; sem comida à vista, andam
  aleatoriamente.
- Comer aumenta a energia; existir (metabolismo) a consome — criaturas mais
  rápidas e com mais visão gastam mais energia por tick.
- Ao acumular energia suficiente, uma criatura se reproduz: o filhote herda
  os genes dos pais com uma mutação aleatória pequena.
- Criaturas sem energia morrem e saem da simulação.
- O terminal mostra estatísticas ao vivo: população (dividida por fase de
  vida), comida disponível, velocidade/visão médias da população (ou seja,
  você literalmente vê a espécie evoluir) e contagem de nascimentos/mortes.

Não há "objetivo" — é um sandbox para observar como pressões simples
(escassez de comida, custo de metabolismo, mutação aleatória) moldam a
população ao longo do tempo. Rode com sementes diferentes e compare como
as populações convergem para perfis genéticos diferentes.

### Ciclo de vida

Cada criatura passa por três fases, determinadas pela sua idade (em ticks):

| Fase       | Símbolo             | Idade         | Características                                                        |
|------------|----------------------|---------------|--------------------------------------------------------------------------|
| Juvenil    | `v`                   | 0–14          | Nasce pequena e desnutrida; velocidade e visão reduzidas (40%→100% conforme cresce); metabolismo mais barato; **não pode se reproduzir**. |
| Adulta     | `@` (saciada) / `o`   | 15–70         | Força total: usa 100% dos genes de velocidade e visão; pode se reproduzir. |
| Idosa      | `*` (saciada) / `x`   | 70+           | Senescência: velocidade e visão caem gradualmente, metabolismo fica um pouco mais caro (frailty), mas ainda pode se reproduzir. |

Ou seja, os genes (velocidade, visão, cor) definem o *potencial máximo* de
um indivíduo, mas o quanto desse potencial ele consegue usar depende de
onde está no ciclo de vida — exatamente como crescimento e envelhecimento
funcionam na vida real, só que bem simplificado.

## Como rodar

Requer apenas Python 3.8+ (nenhuma instalação de pacote necessária).

```bash
python ecosystem.py
```

No Windows, use um terminal com suporte a ANSI (Windows Terminal, ou o
PowerShell/CMD modernos — o script já habilita isso automaticamente).

Pare a simulação a qualquer momento com `Ctrl+C`.

### Opções

```bash
python ecosystem.py --width 80 --height 30 --pop 30 --food-rate 0.1 --fps 15 --seed 42
```

| Flag          | Padrão | Descrição                                             |
|---------------|--------|--------------------------------------------------------|
| `--width`     | 60     | Largura da grade                                       |
| `--height`    | 24     | Altura da grade                                         |
| `--pop`       | 20     | População inicial de criaturas                          |
| `--food-rate` | 0.08   | Fração das células mantidas com comida                  |
| `--fps`       | 12.0   | Quadros por segundo (velocidade da simulação)            |
| `--seed`      | none   | Semente aleatória, para reproduzir a mesma simulação      |

## Ideias para expandir

- Predadores que caçam outras criaturas em vez de comida.
- Obstáculos/terreno na grade.
- Exportar estatísticas por tick para CSV e plotar a evolução dos genes.
- Trocar a cor herdada por um "genoma" visual mais rico (padrões, símbolos).
