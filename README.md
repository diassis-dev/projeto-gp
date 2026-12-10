# GP – Gerenciador de Processos para GNU/Linux

Ferramenta de linha de comando, escrita em Python, para listar, consultar, controlar e alterar a prioridade de processos no Linux. Projeto da disciplina de **Sistemas Operacionais** (Bacharelado em Sistemas de Informação, IFCE campus Crato, prof. Guilherme Esmeraldo).

## O que o GP faz

- Lista os processos de um usuário.
- Consulta um processo: **PID**, **USER**, **NICE**, **TIME** e **STATUS**.
- Altera o estado de um processo: bloquear, continuar, executar, reiniciar e finalizar.
- Troca a prioridade (nice) de um processo em execução ou define o nice antes de executá-lo.

## Requisitos

- Linux (testado no **Debian dentro do WSL2**; Ubuntu e outras distribuições funcionam igual).
- **Python 3.9 ou superior** (testado com 3.13.5).
- Git, para baixar o código.
- Nenhuma biblioteca externa: o GP usa só a biblioteca padrão do Python.

> No Windows, use o WSL **versão 2**. No WSL1 o `/proc` é emulado e alguns campos podem vir incompletos. Confira com `wsl -l -v` no PowerShell e, se preciso, converta com `wsl --set-version Debian 2`.

## Instalação

```bash
# 1. Instale o que for necessário (Debian/Ubuntu)
sudo apt update
sudo apt install -y python3 git

# 2. Baixe o código
git clone git@github.com:diassis-dev/projeto-gp.git
cd projeto-gp

# 3. Dê permissão de execução
chmod +x gp.py
```

Se preferir HTTPS no lugar de SSH: `git clone https://github.com/diassis-dev/projeto-gp.git` (o GitHub pede um *token* de acesso no lugar da senha, caso o repositório seja privado).

Para conferir a instalação:

```bash
python3 --version     # deve mostrar 3.9 ou superior
./gp.py listar        # deve listar os seus processos
```

Também é possível executar sem o `chmod`, com `python3 gp.py <comando>`.

## Como usar

O GP tem dois modos: **comandos diretos** e **menu interativo**.

### Comandos

| Comando | O que faz | Exemplo |
|---|---|---|
| `listar [-u USUARIO]` | Lista os processos do usuário (padrão: você) | `./gp.py listar -u francisco` |
| `info PID` | Mostra PID, USER, NICE, TIME e STATUS | `./gp.py info 2609` |
| `bloquear PID` | Suspende o processo (`SIGSTOP`) | `./gp.py bloquear 2609` |
| `continuar PID` | Retoma um processo bloqueado (`SIGCONT`) | `./gp.py continuar 2609` |
| `executar [-n NICE] COMANDO...` | Inicia um processo, opcionalmente com nice inicial | `./gp.py executar -n 5 sleep 300` |
| `reiniciar PID` | Encerra e inicia de novo, com o mesmo comando, diretório e nice | `./gp.py reiniciar 2609` |
| `finalizar PID` | Encerra com `SIGTERM` e, se não sair em 3 s, com `SIGKILL` | `./gp.py finalizar 2609` |
| `nice PID VALOR` | Altera a prioridade (VALOR de -20 a 19) | `./gp.py nice 2609 10` |
| `menu` | Abre o menu interativo | `./gp.py menu` |

Ajuda geral: `./gp.py -h`. Ajuda de um comando: `./gp.py executar -h`.

### Menu interativo

```bash
./gp.py menu
```

```
=== GP - Gerenciador de Processos ===
1) Listar processos de um usuário
2) Consultar processo
3) Bloquear
4) Continuar
5) Executar novo processo
6) Reiniciar
7) Finalizar
8) Trocar prioridade (nice)
0) Sair
```

Digite o número da opção e responda ao que o programa pedir (PID, nice, comando). Erros, como PID inexistente ou falta de permissão, aparecem como mensagem e o menu continua aberto.

### Como ler a saída

```
    PID USER       NICE      TIME  STATUS                 NOME
   2609 francisco     5  00:00:00  Dormindo (bloqueado)   sleep
```

| STATUS | Significado |
|---|---|
| Executando | Rodando na CPU ou pronto para rodar |
| Dormindo (bloqueado) | Esperando um evento (por exemplo, entrada do teclado ou um temporizador) |
| Bloqueado (E/S) | Esperando uma operação de entrada/saída; não responde a sinais |
| Parado | Suspenso por sinal (use `continuar` para retomar) |
| Zumbi | Já terminou e espera o processo pai recolher o status |

## Roteiro de teste rápido

Execute um comando por vez e use o **PID que o GP imprimir** no lugar de `PID`:

```bash
./gp.py executar -n 5 sleep 300     # anote o PID impresso
./gp.py info PID                    # NICE 5, "Dormindo (bloqueado)"
./gp.py bloquear PID
./gp.py info PID                    # "Parado"
./gp.py continuar PID
./gp.py nice PID 10                 # aumentar o nice: permitido
./gp.py nice PID 0                  # diminuir o nice: erro de permissão (precisa de root)
./gp.py nice PID 99                 # erro: nice deve estar entre -20 e 19
./gp.py reiniciar PID               # imprime um novo PID (anote)
./gp.py finalizar NOVO_PID
./gp.py listar                      # o sleep não aparece mais
```

Para conferir o GP com as ferramentas do sistema: `ps -o pid,ni,stat,time -p PID`.

## Permissões

- Qualquer usuário pode bloquear, continuar, finalizar e **aumentar o nice** dos **próprios** processos.
- **Diminuir o nice** (aumentar a prioridade) e agir em processos de **outros usuários** exige root: `sudo ./gp.py nice PID -5`.
- Sem permissão, o GP mostra `Erro: sem permissão (...)`.

## Cuidados

- **Não finalize nem bloqueie o PID do seu próprio terminal** (o `bash` em que você está) nem o do próprio GP. O GP executa o que foi pedido: o terminal fecha.
- Use um PID real da listagem. Escrever a palavra `PID` no lugar do número dá o erro `invalid int value`.
- `reiniciar` recria o processo a partir do comando, diretório e nice. Variáveis de ambiente e redirecionamentos de entrada/saída não são preservados.

## Problemas comuns

| Mensagem | Causa e solução |
|---|---|
| `invalid int value: 'PID'` | Você digitou a palavra `PID`. Use o número do processo |
| `Erro: processo não encontrado.` | O PID não existe ou o processo já terminou. Rode `./gp.py listar` |
| `Erro: sem permissão` | A operação exige root ou o processo é de outro usuário. Use `sudo` |
| `Erro: nice deve estar entre -20 e 19` | Valor fora da faixa válida |
| `Permission denied` ao executar `./gp.py` | Falta `chmod +x gp.py` |
| `env: 'python3\r': No such file or directory` | O arquivo foi salvo com final de linha do Windows. Converta com `sudo apt install dos2unix && dos2unix gp.py` |
| `command not found: python3` | Instale com `sudo apt install python3` |
| Erro 403 no `git push` | A conta do GitHub não tem permissão de escrita. O dono precisa adicioná-la em *Settings → Collaborators* |

## Trabalhando em equipe com Git

```bash
git pull                        # antes de começar a editar
# ... edite o código ...
git add gp.py README.md
git commit -m "descrição curta da mudança"
git push
```

## Estrutura do projeto

```
projeto-gp/
├── gp.py        # código-fonte do gerenciador
├── README.md    # este arquivo
└── .gitignore
```

## Como o GP funciona (resumo)

| Operação | Mecanismo no Linux |
|---|---|
| Listar e consultar | Leitura de `/proc/<pid>/stat` (estado, `utime`, `stime`, nice) e do dono do diretório `/proc/<pid>` |
| Bloquear / continuar | Sinais `SIGSTOP` / `SIGCONT` |
| Finalizar | `SIGTERM` e, se necessário, `SIGKILL` |
| Executar | `subprocess.Popen` (fork + exec) em nova sessão, com `os.nice` no processo filho |
| Reiniciar | Lê `/proc/<pid>/cmdline` e `/proc/<pid>/cwd`, finaliza e executa de novo |
| Trocar prioridade | `os.setpriority`, com validação da faixa de -20 a 19 |

O relatório técnico (`Relatorio_Tecnico_GP.docx`) traz o detalhamento de cada função, as decisões de projeto e os testes realizados.

## Autores

- Francisco Diásssis Pereira da Silva
- Eduardo Saraiva da Silva Junior
- Antonio Marinho Neto
- Joao Victor Araujo Jaguaribe
