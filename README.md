# Byte Defense

Jogo tower defense em Python com PyGame, criado como projeto de faculdade e portfólio.

## Ideia

O jogador defende um servidor contra ataques digitais. Os inimigos seguem uma trilha de dados até a base, enquanto o jogador posiciona, melhora e vende torres para impedir a invasao.

A estrategia aparece porque cada inimigo tem uma funcao diferente: Scripts sao rapidos, Malwares resistem mais dano e o boss Kernel Panic causa muito dano se chegar ao servidor.

O jogo alterna entre fase de preparacao e fase de ataque. Durante o ataque, a construcao fica bloqueada, entao o jogador precisa planejar antes de iniciar cada onda.

## Requisitos do projeto

- Python 3.10+
- PyGame
- Inicio, meio e fim
- Movimento em tela
- Colisao entre tiros e inimigos
- Pontuacao, dinheiro, vidas e ondas
- Condicao de vitoria e derrota

## Como executar

```bash
pip install -r requirements.txt
python3 main.py
```

## Controles

- Mouse: selecionar e posicionar torres
- `1`: selecionar Firewall
- `2`: selecionar Debugger
- `3`: selecionar Patch
- `U`: melhorar torre selecionada
- `X`: vender torre selecionada
- `Espaco`: iniciar proxima onda
- `R`: reiniciar depois do fim do jogo
- `Esc`: sair

Durante uma onda, o jogador apenas observa a defesa funcionando. Construir, vender e melhorar torres so e possivel entre ondas.

## Torres

- Firewall: torre equilibrada, boa para comecar.
- Debugger: tiro mais forte, porem mais lento, e reduz a velocidade do inimigo.
- Patch: torre rapida, boa contra varios inimigos fracos.

Cada torre pode chegar ao nivel 3. Melhorar torre aumenta dano, alcance e cadencia.

Existe limite de 6 torres no mapa. Isso evita spam e obriga o jogador a escolher entre novas torres e melhorias.

## Inimigos

- Bug: inimigo basico.
- Script: inimigo rapido, exige torres bem posicionadas.
- Malware: inimigo resistente, causa 2 de dano ao servidor.
- Kernel Panic: boss da ultima onda, resistente e perigoso.

## Roteiro para o video de 1 minuto

1. Mostrar o menu inicial e explicar o objetivo: defender o servidor.
2. Iniciar a primeira onda com `Espaco`.
3. Construir duas ou tres torres e explicar custo, alcance, tiros e efeito de lentidao.
4. Selecionar uma torre, usar `U` para melhorar e explicar a decisao estrategica.
5. Mostrar Scripts rapidos, Malwares resistentes, vidas, creditos, pontuacao e ondas.
6. Encerrar explicando que a vitoria acontece ao sobreviver as 5 ondas, e a derrota quando a energia do servidor acaba.
