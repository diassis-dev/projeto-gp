#!/usr/bin/env python3
"""GP - Gerenciador de Processos (GNU/Linux)"""
import argparse, os, pwd, shlex, signal, subprocess, sys, time

CLK_TCK = os.sysconf("SC_CLK_TCK")
ESTADOS = {"R": "Executando", "S": "Dormindo (bloqueado)", "D": "Bloqueado (E/S)",
           "T": "Parado", "t": "Parado (trace)", "Z": "Zumbi", "I": "Ocioso"}

# ---------- Consulta (itens a e b) ----------
def info(pid):
    with open(f"/proc/{pid}/stat") as f:
        dados = f.read()
    nome = dados[dados.index("(") + 1:dados.rindex(")")]
    c = dados[dados.rindex(")") + 2:].split()      # c[0] = campo 3 do stat
    seg = (int(c[11]) + int(c[12])) // CLK_TCK     # utime + stime
    uid = os.stat(f"/proc/{pid}").st_uid
    try:
        user = pwd.getpwuid(uid).pw_name
    except KeyError:
        user = str(uid)
    return {"pid": pid, "nome": nome, "user": user, "nice": int(c[16]),
            "time": time.strftime("%H:%M:%S", time.gmtime(seg)),
            "status": ESTADOS.get(c[0], c[0])}

def listar(usuario):
    achados = []
    for d in os.listdir("/proc"):
        if d.isdigit():
            try:
                i = info(int(d))
                if i["user"] == usuario:
                    achados.append(i)
            except (FileNotFoundError, ProcessLookupError):
                pass                                # processo terminou no meio
    return achados

def mostrar(i):
    print(f"{i['pid']:>7} {i['user']:<10} {i['nice']:>4} {i['time']:>9}  "
          f"{i['status']:<22} {i['nome']}")

# ---------- Controle (item c) ----------
def existe(pid):
    try:
        return info(pid)["status"] != "Zumbi"
    except FileNotFoundError:
        return False

def bloquear(pid):  os.kill(pid, signal.SIGSTOP)
def continuar(pid): os.kill(pid, signal.SIGCONT)

def finalizar(pid):
    os.kill(pid, signal.SIGTERM)
    for _ in range(30):                              # espera até 3 s
        if not existe(pid):
            return "encerrado (SIGTERM)"
        time.sleep(0.1)
    os.kill(pid, signal.SIGKILL)
    return "encerrado à força (SIGKILL)"

def executar(comando, nice=0, cwd=None):
    p = subprocess.Popen(comando, cwd=cwd, start_new_session=True,
                         preexec_fn=lambda: os.nice(nice) if nice else None)
    return p.pid

def reiniciar(pid):
    with open(f"/proc/{pid}/cmdline", "rb") as f:
        cmd = [a.decode() for a in f.read().split(b"\0") if a]
    cwd = os.readlink(f"/proc/{pid}/cwd")
    nice = info(pid)["nice"]
    finalizar(pid)
    return executar(cmd, nice, cwd)

# ---------- Prioridade (item d) ----------
def trocar_nice(pid, valor):
    if not -20 <= valor <= 19:
        raise ValueError("nice deve estar entre -20 e 19")
    os.setpriority(os.PRIO_PROCESS, pid, valor)

# ---------- Menu interativo ----------
def menu():
    def pedir_pid():
        return int(input("PID: ").strip())

    while True:
        print("\n=== GP - Gerenciador de Processos ===")
        print("1) Listar processos de um usuário")
        print("2) Consultar processo")
        print("3) Bloquear")
        print("4) Continuar")
        print("5) Executar novo processo")
        print("6) Reiniciar")
        print("7) Finalizar")
        print("8) Trocar prioridade (nice)")
        print("0) Sair")
        op = input("Opção: ").strip()
        try:
            if op == "0":
                break
            elif op == "1":
                u = input("Usuário [Enter = você]: ").strip() or pwd.getpwuid(os.getuid()).pw_name
                print(f"{'PID':>7} {'USER':<10} {'NICE':>4} {'TIME':>9}  {'STATUS':<22} NOME")
                for i in listar(u): mostrar(i)
            elif op == "2": mostrar(info(pedir_pid()))
            elif op == "3": bloquear(pedir_pid()); print("Processo bloqueado.")
            elif op == "4": continuar(pedir_pid()); print("Processo continuado.")
            elif op == "5":
                n = int(input("Nice inicial [0]: ").strip() or 0)
                cmd = shlex.split(input("Comando: "))
                print("PID:", executar(cmd, n))
            elif op == "6": print("Novo PID:", reiniciar(pedir_pid()))
            elif op == "7": print(finalizar(pedir_pid()))
            elif op == "8":
                pid = pedir_pid()
                trocar_nice(pid, int(input("Novo nice (-20 a 19): ").strip()))
                print("Prioridade alterada.")
            else:
                print("Opção inválida.")
        except ValueError:
            print("Entrada inválida.")
        except (FileNotFoundError, ProcessLookupError):
            print("Erro: processo não encontrado.")
        except PermissionError:
            print("Erro: sem permissão (só o root diminui o nice ou mexe em processos de outros).")

# ---------- Interface de linha de comando ----------
def main():
    p = argparse.ArgumentParser(description="GP - Gerenciador de Processos")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("listar")
    s.add_argument("-u", "--usuario", default=pwd.getpwuid(os.getuid()).pw_name)
    for n in ("info", "bloquear", "continuar", "reiniciar", "finalizar"):
        sub.add_parser(n).add_argument("pid", type=int)
    s = sub.add_parser("nice")
    s.add_argument("pid", type=int); s.add_argument("valor", type=int)
    s = sub.add_parser("executar")
    s.add_argument("-n", "--nice", type=int, default=0)
    s.add_argument("comando", nargs=argparse.REMAINDER)
    sub.add_parser("menu")
    a = p.parse_args()

    try:
        if a.cmd == "listar":
            print(f"{'PID':>7} {'USER':<10} {'NICE':>4} {'TIME':>9}  {'STATUS':<22} NOME")
            for i in listar(a.usuario): mostrar(i)
        elif a.cmd == "menu":      menu()
        elif a.cmd == "info":      mostrar(info(a.pid))
        elif a.cmd == "bloquear":  bloquear(a.pid)
        elif a.cmd == "continuar": continuar(a.pid)
        elif a.cmd == "finalizar": print(finalizar(a.pid))
        elif a.cmd == "reiniciar": print("novo PID:", reiniciar(a.pid))
        elif a.cmd == "nice":      trocar_nice(a.pid, a.valor)
        elif a.cmd == "executar":  print("PID:", executar(a.comando, a.nice))
    except ValueError as e:
        sys.exit(f"Erro: {e}")
    except (FileNotFoundError, ProcessLookupError):
        sys.exit("Erro: processo não encontrado.")
    except PermissionError:
        sys.exit("Erro: sem permissão (só o root diminui o nice ou mexe em processos de outros).")

if __name__ == "__main__":
    main()
