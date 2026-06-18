# Byte Defense

Jogo tower defense em Python com PyGame, criado como projeto de faculdade e portfólio.

## Ideia

O jogador defende um servidor contra bugs digitais. Os inimigos seguem uma trilha de dados até a base, enquanto o jogador posiciona torres para impedir a invasao.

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
- `Espaco`: iniciar proxima onda
- `R`: reiniciar depois do fim do jogo
- `Esc`: sair

## Torres

- Firewall: torre equilibrada, boa para comecar.
- Debugger: tiro mais forte, porem mais lento.
- Patch: torre rapida, boa contra varios inimigos fracos.

## Roteiro para o video de 1 minuto

1. Mostrar o menu inicial e explicar o objetivo: defender o servidor.
2. Iniciar a primeira onda com `Espaco`.
3. Construir duas ou tres torres e explicar custo, alcance e tiros.
4. Mostrar os bugs seguindo a trilha e os projeteis colidindo.
5. Mostrar vidas, creditos, pontuacao e ondas.
6. Encerrar explicando que a vitoria acontece ao sobreviver as 5 ondas, e a derrota quando as vidas acabam.
